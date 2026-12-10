import pytest

from autocliper.models import ClipRange, ExportOptions, OutputFormat, display_time, suggested_name, youtube_url


@pytest.mark.parametrize("link", [
    "https://youtu.be/aqz-KE-bpKQ?t=12",
    "https://www.youtube.com/watch?v=aqz-KE-bpKQ&list=PL123",
    "youtube.com/shorts/aqz-KE-bpKQ",
])
def test_normalizes_video_link(link):
    assert youtube_url(link) == "https://www.youtube.com/watch?v=aqz-KE-bpKQ"


@pytest.mark.parametrize("link", [
    "https://youtube.com.example/watch?v=aqz-KE-bpKQ",
    "https://youtube.com/playlist?list=PL123",
    "https://www.youtube.com@other.example/watch?v=aqz-KE-bpKQ",
])
def test_rejects_non_video_links(link):
    with pytest.raises(ValueError):
        youtube_url(link)


@pytest.mark.parametrize(("start", "end"), [
    ("00:00:05", "00:00:04"),
    ("00:00:00", "00:00:10.001"),
    ("-1:00:00", "00:00:02"),
    ("00:00:60", "00:00:02"),
])
def test_rejects_invalid_clip_ranges(start, end):
    with pytest.raises(ValueError):
        ClipRange.from_fields(start, end, 10000)


def test_parses_millisecond_ranges():
    clip = ClipRange.from_fields("00:00:00,250", "00:00:03.5", 3500)
    assert clip.duration_ms == 3250
    assert display_time(clip.end_ms) == "00:00:03.500"


@pytest.mark.parametrize("name", ["CON", "COM¹.txt", "bad/name", "name.", "..", " "])
def test_rejects_windows_filenames(tmp_path, name):
    with pytest.raises(ValueError):
        ExportOptions.from_fields(str(tmp_path), name, OutputFormat.MP4)


def test_uses_format_extension_and_preserves_unicode(tmp_path):
    export = ExportOptions.from_fields(str(tmp_path), "Meu clipe de ação.mp4", OutputFormat.MP3)
    assert export.target == tmp_path / "Meu clipe de ação.mp3"
    assert suggested_name('Ação: "parte 1"') == "Ação parte 1 - clipe"
