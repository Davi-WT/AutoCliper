import json
import math
from pathlib import Path

from autocliper.models import ClipRange, OutputFormat
from autocliper.services.process import Job, Result, binary


def encode(parent, source: Path, target: Path, clip: ClipRange, format: OutputFormat,
           *, preview: bool = False) -> Job:
    args = [
        "-hide_banner", "-loglevel", "error", "-nostdin", "-nostats",
        "-progress", "pipe:1", "-y", "-ss", f"{clip.start_ms / 1000:.3f}",
        "-i", str(source), "-t", f"{clip.duration_ms / 1000:.3f}",
        "-map_metadata", "-1", "-map_chapters", "-1",
    ]
    if format == OutputFormat.MP3:
        args.extend(["-map", "0:a:0", "-c:a", "libmp3lame", "-q:a", "2"])
    else:
        video_filter = (r"scale=-2:trunc(min(ih\,480)/2)*2" if preview
                        else "pad=ceil(iw/2)*2:ceil(ih/2)*2")
        args.extend([
            "-map", "0:v:0", "-map", "0:a:0?", "-vf", video_filter,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset",
            "ultrafast" if preview else "fast", "-crf", "23" if preview else "19",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        ])
    return Job(parent, binary("ffmpeg"), [*args, str(target)], collect_output=False)


def probe(parent, target: Path) -> Job:
    return Job(parent, binary("ffprobe"), [
        "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name",
        "-of", "json", str(target),
    ], timeout_ms=15_000)


def verify(result: Result, clip: ClipRange, format: OutputFormat, *, at_end: bool):
    if not result.ok:
        raise ValueError("Não foi possível verificar o arquivo gerado.")
    try:
        data = json.loads(result.output)
        duration = float(data["format"]["duration"])
        tracks = {(track["codec_type"], track["codec_name"]) for track in data["streams"]}
    except (KeyError, TypeError, ValueError):
        raise ValueError("O arquivo gerado está incompleto ou ilegível.") from None
    expected = clip.duration_ms / 1000
    # A duração exposta pelo YouTube pode ser arredondada para segundos inteiros.
    shortfall = min(1.1 if at_end else 0.15, expected / 2)
    if not math.isfinite(duration) or duration < expected - shortfall or duration > expected + 0.15:
        raise ValueError("A duração do arquivo gerado ficou fora do intervalo selecionado.")
    if format == OutputFormat.MP3:
        if ("audio", "mp3") not in tracks or any(kind == "video" for kind, _ in tracks):
            raise ValueError("O arquivo gerado não contém o áudio MP3 esperado.")
    elif ("video", "h264") not in tracks:
        raise ValueError("O arquivo gerado não contém o vídeo MP4 esperado.")
