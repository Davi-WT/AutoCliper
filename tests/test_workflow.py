import os
import subprocess
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication

from autocliper.controller import AutoCliper, Page
from autocliper.models import Video
from autocliper.services.process import binary


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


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


@pytest.mark.parametrize("extension", ["mp4", "mp3"])
def test_exports_and_returns_to_start(app, sample, tmp_path, extension):
    window = AutoCliper()
    try:
        window.video_page.url.setText("https://youtu.be/aqz-KE-bpKQ")
        window.lookup_timer.stop()
        window.video = Video("https://youtu.be/aqz-KE-bpKQ", "Vídeo de teste", "", 4000)
        window.sources[False] = sample
        window.refresh_buttons()
        window.go_next()
        assert window.page == Page.CLIP
        window.clip_page.end.setText("00:00:05")
        assert not window.next_button.isEnabled()
        window.clip_page.start.setText("00:00:01.250")
        window.clip_page.end.setText("00:00:02.750")
        assert window.next_button.isEnabled()

        if extension == "mp4":
            window.preview()
            until(app, lambda: not window.busy)
            assert window.preview_file.is_file()
            until(app, lambda: window.clip_page.player.duration() > 0)
            assert 1400 <= window.clip_page.player.duration() <= 1600

        window.go_next()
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
        window.close()
        window.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
