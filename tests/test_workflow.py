import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from autocliper.controller import AutoCliper, Page
from autocliper.models import ClipRange, OutputFormat, Video
from autocliper.services import media
from autocliper.services.process import Job, binary
from autocliper.ui.export_page import ExportPage
from autocliper.ui.styles import STYLE, dark_palette
from autocliper.ui.time_field import TimeField


@pytest.fixture(scope="module")
def app():
    application = QApplication.instance() or QApplication([])
    application.setStyle("Fusion")
    application.setPalette(dark_palette())
    application.setStyleSheet(STYLE)
    return application


@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    try:
        ffmpeg = binary("ffmpeg")
        binary("ffprobe")
    except ValueError as error:
        pytest.skip(str(error))
    path = tmp_path_factory.mktemp("test média") / "origem.mp4"
    subprocess.run([
        str(ffmpeg), "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
        "testsrc2=size=320x180:rate=24", "-f", "lavfi", "-i", "sine=frequency=440",
        "-t", "4", "-c:v", "libx264", "-c:a", "aac", str(path),
    ], check=True, capture_output=True, timeout=30)
    return path


def until(app, predicate, seconds=15):
    deadline = time.monotonic() + seconds
    while not predicate() and time.monotonic() < deadline:
        app.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        time.sleep(0.015)
    assert predicate(), "A interface não atingiu o estado esperado dentro do tempo limite."


def open_clip_page(window, sample, duration_ms=4000):
    window.video_page.url.setText("https://youtu.be/aqz-KE-bpKQ")
    window.lookup_timer.stop()
    window.video = Video("https://youtu.be/aqz-KE-bpKQ", "Vídeo de teste", "", duration_ms)
    window.sources[False] = sample
    window.refresh_buttons()
    window.go_next()
    assert window.page == Page.CLIP


def dispose_window(window):
    window.close()
    window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def test_time_field_inserts_separators(app):
    field = TimeField()
    QTest.keyClicks(field, "00")
    assert field.text() == "00:"
    QTest.keyClicks(field, "12")
    assert field.text() == "00:12:"
    QTest.keyClick(field, Qt.Key.Key_Backspace)
    assert field.text() == "00:1"
    QTest.keyClicks(field, "530.125")
    assert field.text() == "00:15:30.125"
    assert field.hasAcceptableInput()
    field.selectAll()
    field.insert("000130")
    assert field.text() == "00:01:30"


def test_export_format_list_shows_both_complete_rows(app):
    page = ExportPage()
    try:
        page.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        page.resize(800, 460)
        page.show()
        combo = page.format
        view = combo.view()
        view.window().setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        combo.showPopup()
        app.processEvents()
        viewport = view.viewport().rect()
        assert view.isVisible()
        assert all(
            viewport.contains(view.visualRect(combo.model().index(row, 0)))
            for row in range(combo.count())
        )
        QTest.keyClick(view, Qt.Key.Key_Down)
        QTest.keyClick(view, Qt.Key.Key_Return)
        assert combo.currentData() == OutputFormat.MP3
    finally:
        page.format.hidePopup()
        dispose_window(page)


def test_start_clears_on_click_and_end_clamps_to_duration(app, sample):
    window = AutoCliper()
    try:
        window.show()
        open_clip_page(window, sample, duration_ms=3750)
        start, end = window.clip_page.start, window.clip_page.end
        assert start.text() == "00:00:00"
        QTest.mouseClick(start, Qt.MouseButton.LeftButton)
        assert not start.text()
        QTest.keyClicks(end, "000005")
        assert end.text() == "00:00:03.750"
        assert not window.next_button.isEnabled()
        QTest.keyClicks(start, "000000")
        QTest.mouseClick(start, Qt.MouseButton.LeftButton)
        assert start.text() == "00:00:00"
        assert window.selected_clip() == ClipRange(0, 3750)
    finally:
        dispose_window(window)


@pytest.mark.parametrize("extension", ["mp4", "mp3"])
def test_exports_and_returns_to_start(app, sample, tmp_path, extension):
    window = AutoCliper()
    try:
        open_clip_page(window, sample)
        assert not window.clip_page.end.text()
        assert not window.preview_timer.isActive()
        window.clip_page.end.setText("00:00:05")
        assert window.clip_page.end.text() == "00:00:04"
        assert not window.next_button.isEnabled()
        window.clip_page.start.setText("00:00:01.250")
        window.clip_page.end.setText("00:00:02.750")
        window.go_next()
        assert window.page == Page.CLIP

        until(app, window.next_button.isEnabled)
        assert window.preview_file.is_file()
        assert 1400 <= window.clip_page.player.duration() <= 1600

        window.go_next()
        assert window.page == Page.EXPORT
        window.export_page.folder.setText(str(tmp_path))
        window.export_page.name.setText("Saída de teste")
        window.export_page.format.setCurrentIndex(extension == "mp3")
        output = tmp_path / f"Saída de teste.{extension}"
        output.write_bytes(b"original")
        window.go_next()
        assert output.read_bytes() == b"original"
        assert window.page == Page.EXPORT
        assert "Já existe" in window.status.text()

        window.export_page.name.setText("Novo clipe")
        window.go_next()
        until(app, lambda: not window.busy)
        assert window.page == Page.VIDEO, window.status.text()
        assert (tmp_path / f"Novo clipe.{extension}").stat().st_size > 0
        assert not window.video_page.url.text()
        assert not window.next_button.isEnabled()
        assert window.session is None
        assert not list(tmp_path.glob(".autocliper-*"))
    finally:
        dispose_window(window)


def test_editing_replaces_an_in_progress_preview(app, sample, monkeypatch):
    original_encode = media.encode
    rendered = []

    def slow_first_encode(parent, source, target, clip, output_format, *, preview=False):
        rendered.append(clip)
        if len(rendered) == 1:
            return Job(parent, Path(sys.executable), ["-c", "import time; time.sleep(15)"])
        return original_encode(parent, source, target, clip, output_format, preview=preview)

    monkeypatch.setattr(media, "encode", slow_first_encode)
    window = AutoCliper()
    try:
        open_clip_page(window, sample)
        window.clip_page.end.setText("00:00:03")
        until(app, lambda: window.rendering_preview)
        assert window.clip_page.end.isEnabled()
        assert not window.next_button.isEnabled()
        window.clip_page.end.setText("00:00:02")
        until(app, window.next_button.isEnabled)
        assert window.preview_clip == ClipRange(0, 2000)
        assert rendered == [ClipRange(0, 3000), ClipRange(0, 2000)]
        window.clip_page.end.clear()
        assert not window.next_button.isEnabled()
    finally:
        dispose_window(window)
