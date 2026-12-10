import json
from pathlib import Path

from autocliper.models import Video
from autocliper.services.process import Job, Result, binary


VIDEO_FORMAT = "bv*[height<=1080]+ba/b[height<=1080]/bv*[height<=1080]/bv*+ba/b/bv"


def command() -> tuple[Path, list[str]]:
    return binary("yt-dlp"), [
        "--ignore-config", "--no-playlist", "--encoding", "utf-8",
        "--socket-timeout", "12", "--retries", "2",
        "--ffmpeg-location", str(binary("ffmpeg").parent),
        "--js-runtimes", f"deno:{binary('deno')}",
    ]


def lookup(parent, url: str) -> Job:
    program, args = command()
    return Job(parent, program, [*args, "--dump-single-json", "--", url], timeout_ms=45_000)


def read_video(url: str, result: Result) -> Video:
    if not result.ok:
        raise ValueError(download_error(result, "Não foi possível consultar o vídeo."))
    try:
        data = json.loads(result.output)
    except json.JSONDecodeError:
        raise ValueError("O YouTube retornou informações ilegíveis para este vídeo.") from None
    return Video.from_metadata(url, data)


def download(parent, url: str, cache: Path, *, audio_only: bool) -> Job:
    program, args = command()
    return Job(parent, program, [
        *args, "--no-simulate", "--no-colors", "--no-mtime", "--newline",
        "--progress", "--progress-delta", "0.4",
        "--progress-template", "download:PROGRESS:%(progress._percent_str)s",
        "--print", "after_move:FILE:%(filepath)s",
        "-f", "ba/b" if audio_only else VIDEO_FORMAT,
        "-P", str(cache), "-o", "source.%(ext)s", "--", url,
    ], collect_output=False)


def download_error(result: Result, fallback: str) -> str:
    error = result.error.casefold()
    if result.error.startswith("A operação"):
        return result.error
    if "not a bot" in error or "sign in" in error or "login required" in error:
        return "O YouTube exige login para acessar este vídeo. Tente outro link."
    if "private video" in error or "video is unavailable" in error or "not available" in error:
        return "Este vídeo está indisponível. Confira o link ou tente outro vídeo."
    if "timed out" in error or "failed to resolve" in error or "connection" in error:
        return "Falha de conexão com o YouTube. Confira a internet e tente novamente."
    if "no space" in error or "disk full" in error:
        return "Não há espaço em disco para baixar a mídia."
    return fallback
