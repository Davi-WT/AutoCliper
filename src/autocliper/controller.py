import logging
import re
import tempfile
from enum import IntEnum
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, QSize, QTimer, QUrl, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QHBoxLayout, QMainWindow, QProgressBar, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from autocliper import ICON_PATH
from autocliper.models import ClipRange, ExportOptions, OutputFormat, display_time, parse_time, suggested_name, youtube_url
from autocliper.services import media, youtube
from autocliper.services.process import Job, Result
from autocliper.ui.clip_page import ClipPage
from autocliper.ui.components import label
from autocliper.ui.export_page import ExportPage
from autocliper.ui.video_page import VideoPage


log = logging.getLogger(__name__)
DOWNLOAD_PROGRESS = re.compile(r"PROGRESS:\s*([0-9]+(?:\.[0-9]+)?)%")


class Page(IntEnum):
    VIDEO = 0
    CLIP = 1
    EXPORT = 2


class AutoCliper(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AutoCliper")
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.setMinimumSize(690, 630)
        self.resize(820, 690)
        self.video = None
        self.page = Page.VIDEO
        self.lookup_generation = 0
        self.pending_url = None
        self.lookup_job = None
        self.thumbnail_request = None
        self.media_job = None
        self.session = None
        self.staging = None
        self.sources = {}
        self.preview_clip = None
        self.preview_file = None
        self.previewing = False
        self.rendering_preview = False
        self.busy = False
        self.closing = False

        self.network = QNetworkAccessManager(self)
        self.lookup_timer = QTimer(self)
        self.lookup_timer.setSingleShot(True)
        self.lookup_timer.setInterval(480)
        self.lookup_timer.timeout.connect(self.start_lookup)
        self.preview_timer = QTimer(self)
        self.preview_timer.setSingleShot(True)
        self.preview_timer.setInterval(550)
        self.preview_timer.timeout.connect(self.load_preview)

        self.video_page = VideoPage()
        self.clip_page = ClipPage()
        self.export_page = ExportPage()
        self.video_page.url.textChanged.connect(self.url_changed)
        self.video_page.retry.clicked.connect(lambda: self.url_changed(self.video_page.url.text()))
        self.clip_page.start.textChanged.connect(self.range_changed)
        self.clip_page.end.textChanged.connect(self.range_changed)
        self.clip_page.player.errorOccurred.connect(self.playback_error)
        self.clip_page.player.mediaStatusChanged.connect(self.refresh_buttons)
        self.clip_page.player.durationChanged.connect(self.refresh_buttons)
        self.clip_page.player.hasVideoChanged.connect(self.refresh_buttons)
        self.export_page.folder.textChanged.connect(self.export_changed)
        self.export_page.name.textChanged.connect(self.export_changed)
        self.export_page.format.currentIndexChanged.connect(self.export_changed)

        surface = QWidget()
        surface.setObjectName("surface")
        self.setCentralWidget(surface)
        shell = QVBoxLayout(surface)
        shell.setContentsMargins(28, 20, 28, 22)
        shell.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(10)
        mark = label(style="brandMark")
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setFixedSize(44, 44)
        mark.setPixmap(self.windowIcon().pixmap(QSize(34, 34), self.devicePixelRatioF()))
        header.addWidget(mark)
        header.addWidget(label("AutoCliper", "brand"))
        header.addStretch()

        step_track = QWidget()
        step_track.setObjectName("stepTrack")
        steps = QHBoxLayout(step_track)
        steps.setContentsMargins(4, 4, 4, 4)
        steps.setSpacing(4)
        self.steps = [label(title, "step") for title in ("Vídeo", "Clipe", "Exportar")]
        for step in self.steps:
            step.setAlignment(Qt.AlignmentFlag.AlignCenter)
            steps.addWidget(step)
        header.addWidget(step_track, alignment=Qt.AlignmentFlag.AlignVCenter)
        shell.addLayout(header)

        panel = QWidget()
        panel.setObjectName("panel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(24, 22, 24, 20)
        self.stack = QStackedWidget()
        for page in (self.video_page, self.clip_page, self.export_page):
            self.stack.addWidget(page)
        panel_layout.addWidget(self.stack)
        shell.addWidget(panel, 1)

        self.status = label(style="status", wrap=True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.status.hide()
        shell.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Progresso da operação")
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)
        self.progress.hide()
        shell.addWidget(self.progress)

        navigation = QHBoxLayout()
        self.back_button = QPushButton("Voltar")
        self.back_button.setObjectName("secondary")
        self.back_button.clicked.connect(self.go_back)
        self.next_button = QPushButton("Próximo")
        self.next_button.setObjectName("primary")
        self.next_button.clicked.connect(self.go_next)
        navigation.addWidget(self.back_button)
        navigation.addStretch()
        navigation.addWidget(self.next_button)
        shell.addLayout(navigation)
        self.show_page(Page.VIDEO)

    def message(self, text: str = "", kind: str = ""):
        self.status.setText(text)
        self.status.setProperty("kind", kind)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.status.setVisible(bool(text))

    def show_page(self, page: Page):
        self.page = page
        self.stack.setCurrentIndex(page)
        for index, step in enumerate(self.steps):
            step.setProperty("current", index == page)
            step.style().unpolish(step)
            step.style().polish(step)
        self.back_button.setVisible(page != Page.VIDEO)
        self.next_button.setText("Baixar" if page == Page.EXPORT else "Próximo")
        self.message()
        self.refresh_buttons()
        field = (self.video_page.url, self.clip_page.end, self.export_page.name)[page]
        field.setFocus()
        if page == Page.CLIP:
            self.schedule_preview()
        elif page == Page.EXPORT:
            field.home(False)

    def selected_clip(self) -> ClipRange:
        if self.video is None:
            raise ValueError("Selecione um vídeo primeiro.")
        return ClipRange.from_fields(
            self.clip_page.start.text(), self.clip_page.end.text(), self.video.duration_ms,
        )

    def export_options(self) -> ExportOptions:
        return ExportOptions.from_fields(
            self.export_page.folder.text(), self.export_page.name.text(), self.export_page.format.currentData(),
        )

    def selection_error(self) -> str:
        try:
            if self.page == Page.CLIP:
                self.selected_clip()
            elif self.page == Page.EXPORT:
                self.export_options()
        except ValueError as error:
            return str(error)
        return ""

    @property
    def navigation_locked(self) -> bool:
        return self.busy and not (self.page == Page.CLIP and self.previewing)

    def refresh_buttons(self):
        locked = self.navigation_locked
        allowed = self.video is not None and not locked and not self.selection_error()
        if allowed and self.page == Page.CLIP:
            allowed = (
                self.preview_clip == self.selected_clip()
                and self.preview_file is not None
                and self.clip_page.preview_loaded(self.preview_file)
            )
        self.next_button.setEnabled(allowed)
        self.back_button.setEnabled(not locked)
        self.video_page.url.setEnabled(not locked)
        self.video_page.retry.setEnabled(not locked)
        self.clip_page.start.setEnabled(not locked)
        self.clip_page.end.setEnabled(not locked)
        self.export_page.setEnabled(not locked)

    def go_next(self):
        if not self.next_button.isEnabled():
            return
        if self.page == Page.VIDEO:
            if not self.clip_page.total.text():
                self.clip_page.set_video(self.video)
                self.export_page.reset(suggested_name(self.video.title))
            self.show_page(Page.CLIP)
        elif self.page == Page.CLIP:
            clip = self.selected_clip()
            self.export_page.summary.setText(f"Trecho: {display_time(clip.start_ms)} a {display_time(clip.end_ms)}")
            self.leave_clip(Page.EXPORT)
        else:
            self.export()

    def go_back(self):
        if self.navigation_locked:
            return
        if self.page == Page.EXPORT:
            self.show_page(Page.CLIP)
        elif self.page == Page.CLIP:
            self.leave_clip(Page.VIDEO)

    def leave_clip(self, page: Page):
        self.preview_timer.stop()
        self.clip_page.clear_preview()
        self.show_page(page)
        if self.previewing and self.media_job is not None:
            self.media_job.kill()

    def clear_session(self):
        self.preview_timer.stop()
        self.clip_page.clear_preview()
        self.clip_page.total.clear()
        self.clip_page.start.clear()
        self.clip_page.end.clear()
        self.preview_clip = self.preview_file = None
        self.sources.clear()
        if self.session is not None:
            self.session.cleanup()
            self.session = None

    def url_changed(self, value: str):
        self.lookup_generation += 1
        self.lookup_timer.stop()
        self.pending_url = None
        self.video = None
        self.video_page.retry.hide()
        old_reply, self.thumbnail_request = self.thumbnail_request, None
        if old_reply is not None:
            old_reply.abort()
        self.clear_session()
        self.video_page.clear_video()
        self.refresh_buttons()
        if not value.strip():
            self.message()
            return
        try:
            self.pending_url = youtube_url(value)
        except ValueError as error:
            self.message(str(error), "error")
            return
        self.message("Consultando informações do vídeo…")
        self.lookup_timer.start()

    def start_lookup(self):
        if self.closing or self.lookup_job is not None or self.pending_url is None:
            return
        url, self.pending_url = self.pending_url, None
        generation = self.lookup_generation
        try:
            job = youtube.lookup(self, url)
        except ValueError as error:
            self.message(str(error), "error")
            return
        self.lookup_job = job
        job.completed.connect(lambda result: self.lookup_finished(result, url, generation))
        job.start()

    def lookup_finished(self, result: Result, url: str, generation: int):
        self.lookup_job = None
        if self.closing:
            return
        if generation != self.lookup_generation:
            if not self.lookup_timer.isActive():
                self.start_lookup()
            return
        try:
            self.video = youtube.read_video(url, result)
        except ValueError as error:
            log.warning("Consulta falhou: %s", result.error.strip())
            self.message(str(error), "error")
            self.video_page.retry.show()
            return
        self.video_page.show_video(self.video)
        self.message()
        self.refresh_buttons()
        thumbnail_url = QUrl(self.video.thumbnail_url)
        if thumbnail_url.isValid() and thumbnail_url.scheme() == "https":
            request = QNetworkRequest(thumbnail_url)
            request.setTransferTimeout(12_000)
            reply = self.network.get(request)
            self.thumbnail_request = reply
            reply.finished.connect(lambda: self.thumbnail_finished(reply))
        else:
            self.video_page.thumbnail.setText("Miniatura indisponível")

    def thumbnail_finished(self, reply: QNetworkReply):
        if reply is self.thumbnail_request:
            self.thumbnail_request = None
            image = QPixmap()
            if reply.error() == QNetworkReply.NetworkError.NoError and image.loadFromData(reply.readAll()):
                self.video_page.show_thumbnail(image)
            else:
                self.video_page.thumbnail.setText("Miniatura indisponível")
        reply.deleteLater()

    def range_changed(self):
        if self.page != Page.CLIP:
            return
        self.clamp_clip_end()
        self.clip_page.clear_preview()
        self.preview_timer.stop()
        self.schedule_preview()
        if self.rendering_preview and self.media_job is not None:
            self.rendering_preview = False
            self.media_job.process.kill()
        if self.busy:
            self.refresh_buttons()
        else:
            self.show_clip_validation()

    def clamp_clip_end(self):
        field = self.clip_page.end
        if self.video is None or not field.hasAcceptableInput():
            return
        try:
            end_ms = parse_time(field.text())
        except ValueError:
            return
        if end_ms > self.video.duration_ms:
            with QSignalBlocker(field):
                field.setText(display_time(self.video.duration_ms))

    def show_clip_validation(self):
        if self.clip_page.start.hasAcceptableInput() and self.clip_page.end.hasAcceptableInput():
            self.show_validation()
        else:
            self.message()
            self.refresh_buttons()

    def schedule_preview(self):
        if not self.selection_error():
            self.preview_timer.start()

    def export_changed(self):
        if self.page == Page.EXPORT and not self.busy:
            self.show_validation()

    def show_validation(self):
        error = self.selection_error()
        self.message(error, "error" if error else "")
        self.refresh_buttons()

    def stage(self, text: str):
        self.busy = True
        self.refresh_buttons()
        self.progress.setRange(0, 0)
        self.progress.show()
        self.message(text)

    def progress_value(self, percent: int):
        self.progress.setRange(0, 100)
        self.progress.setValue(max(0, min(100, percent)))

    def ready(self, message: str = "", kind: str = ""):
        if self.staging is not None:
            self.staging.cleanup()
            self.staging = None
        self.busy = False
        self.previewing = False
        self.rendering_preview = False
        self.progress.hide()
        self.message(message, kind)
        self.refresh_buttons()

    def failed(self, text: str, details: str = ""):
        if details:
            log.warning("%s %s", text, details.strip())
        self.ready(text, "error")

    def work_dir(self) -> Path:
        if self.session is None:
            self.session = tempfile.TemporaryDirectory(prefix="autocliper-", ignore_cleanup_errors=True)
        return Path(self.session.name)

    def run_media(self, job: Job, on_finish, on_line=None):
        self.media_job = job
        if on_line is not None:
            job.output_line.connect(on_line)
        job.completed.connect(lambda result: self.media_finished(result, on_finish))
        job.start()

    def media_finished(self, result: Result, callback):
        self.media_job = None
        if self.closing:
            return
        if self.previewing and self.page != Page.CLIP:
            self.ready()
            return
        try:
            callback(result)
        except (OSError, ValueError) as error:
            self.failed(str(error), result.error)

    def with_source(self, audio_only: bool, callback):
        source = self.sources.get(False) or self.sources.get(audio_only)
        if source is not None and source.is_file():
            callback(source)
            return
        folder = self.work_dir() / ("audio" if audio_only else "video")
        folder.mkdir(exist_ok=True)
        self.stage("Baixando a mídia do YouTube…")
        downloaded = None

        def on_line(line: str):
            nonlocal downloaded
            if line.startswith("FILE:"):
                downloaded = Path(line.removeprefix("FILE:"))
            elif match := DOWNLOAD_PROGRESS.fullmatch(line):
                self.progress_value(int(float(match[1])))

        def finished(result: Result):
            if not result.ok or downloaded is None or not downloaded.is_file():
                self.failed(youtube.download_error(result, "Não foi possível baixar a mídia deste vídeo."), result.error)
                return
            self.sources[audio_only] = downloaded
            callback(downloaded)

        self.run_media(youtube.download(self, self.video.url, folder, audio_only=audio_only), finished, on_line)

    def encode_progress(self, line: str, clip: ClipRange):
        if line.startswith("out_time_us="):
            value = line.removeprefix("out_time_us=")
            if value.lstrip("-").isdigit():
                self.progress_value(int(value) // (clip.duration_ms * 10))

    def load_preview(self):
        if self.closing or self.busy or self.page != Page.CLIP or self.selection_error():
            return
        try:
            clip = self.selected_clip()
            if self.preview_clip == clip and self.preview_file is not None and self.preview_file.is_file():
                self.clip_page.play_preview(self.preview_file)
                return
            self.previewing = True
            self.with_source(False, self.prepare_preview)
        except (OSError, ValueError) as error:
            self.failed(str(error))

    def prepare_preview(self, source: Path):
        if self.preview_timer.isActive() or self.selection_error():
            self.ready()
            self.show_clip_validation()
            return
        self.make_preview(source, self.selected_clip())

    def make_preview(self, source: Path, clip: ClipRange):
        self.rendering_preview = True
        self.stage("Preparando a prévia…")
        target = self.work_dir() / f"preview-{clip.start_ms}-{clip.end_ms}.mp4"

        def finished(result: Result):
            if not self.rendering_preview:
                self.ready()
                self.show_clip_validation()
                if not self.preview_timer.isActive():
                    self.schedule_preview()
                return
            if not result.ok:
                self.failed("Não foi possível gerar a prévia desse intervalo.", result.error)
                return
            previous = self.preview_file
            self.preview_file, self.preview_clip = target, clip
            if previous is not None and previous != target:
                try:
                    previous.unlink(missing_ok=True)
                except OSError:
                    log.debug("A prévia anterior será limpa com a sessão.", exc_info=True)
            self.ready()
            self.clip_page.play_preview(target)

        job = media.encode(self, source, target, clip, OutputFormat.MP4, preview=True)
        self.run_media(job, finished, lambda line: self.encode_progress(line, clip))

    def playback_error(self, _error, details: str):
        if not self.closing and not self.clip_page.player.source().isEmpty():
            self.preview_clip = self.preview_file = None
            self.clip_page.clear_preview()
            self.failed("Não foi possível reproduzir a prévia. Edite o intervalo para tentar novamente.", details)

    def export(self):
        try:
            clip, options = self.selected_clip(), self.export_options()
            if options.target.exists():
                raise ValueError("Já existe um arquivo com esse nome. Escolha outro nome ou pasta.")
            self.staging = tempfile.TemporaryDirectory(
                prefix=".autocliper-", dir=options.target.parent, ignore_cleanup_errors=True,
            )
            target = Path(self.staging.name) / f"clipe.{options.format.value}"
            self.with_source(
                options.format == OutputFormat.MP3,
                lambda source: self.make_export(source, target, clip, options),
            )
        except PermissionError:
            self.failed("O Windows não permitiu gravar na pasta escolhida.")
        except (OSError, ValueError) as error:
            self.failed(str(error))

    def make_export(self, source: Path, target: Path, clip: ClipRange, options: ExportOptions):
        self.stage(f"Convertendo para {options.format.name}…")

        def finished(result: Result):
            if not result.ok:
                self.failed("Não foi possível converter a mídia no formato escolhido.", result.error)
                return
            self.stage("Verificando o arquivo…")
            self.run_media(media.probe(self, target), lambda report: self.save_export(report, target, clip, options))

        job = media.encode(self, source, target, clip, options.format)
        self.run_media(job, finished, lambda line: self.encode_progress(line, clip))

    def save_export(self, result: Result, target: Path, clip: ClipRange, options: ExportOptions):
        media.verify(result, clip, options.format, at_end=clip.end_ms == self.video.duration_ms)
        try:
            # No Windows, rename é atômico no mesmo volume e falha se o destino já existir.
            target.rename(options.target)
        except FileExistsError:
            raise ValueError("Já existe um arquivo com esse nome. Escolha outro nome ou pasta.") from None
        except PermissionError:
            raise ValueError("O Windows não permitiu salvar o arquivo na pasta escolhida.") from None
        self.ready()
        self.show_page(Page.VIDEO)
        self.video_page.url.clear()
        self.message(f"Clipe salvo em {options.target}", "success")

    def closeEvent(self, event):
        self.closing = True
        self.lookup_timer.stop()
        for job in (self.media_job, self.lookup_job):
            if job is not None:
                job.kill()
                job.process.waitForFinished(1500)
        self.clear_session()
        if self.staging is not None:
            self.staging.cleanup()
        super().closeEvent(event)
