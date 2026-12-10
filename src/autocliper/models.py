import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


YOUTUBE_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")
WINDOWS_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
WINDOWS_DEVICES = re.compile(
    r"(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³])", re.IGNORECASE
)
TIMESTAMP = re.compile(r"([0-9]{1,5}):([0-5][0-9]):([0-5][0-9])(?:[.,]([0-9]{1,3}))?\Z")


@dataclass(frozen=True)
class Video:
    url: str
    title: str
    thumbnail_url: str
    duration_ms: int

    @classmethod
    def from_metadata(cls, url: str, data: dict) -> "Video":
        if data.get("live_status") in {"is_live", "is_upcoming", "post_live"}:
            raise ValueError("Escolha um vídeo publicado com duração disponível.")
        try:
            duration = Decimal(str(data["duration"]))
            duration_ms = int(duration * 1000) if duration.is_finite() else 0
        except (KeyError, InvalidOperation, OverflowError, ValueError):
            duration_ms = 0
        if duration_ms <= 0:
            raise ValueError("O YouTube não informou a duração deste vídeo.")
        title = str(data.get("title") or "Vídeo do YouTube")
        thumbnail = str(data.get("thumbnail") or "")
        return cls(url, title, thumbnail, duration_ms)


@dataclass(frozen=True)
class ClipRange:
    start_ms: int
    end_ms: int

    @property
    def duration_ms(self) -> int:
        return self.end_ms - self.start_ms

    @classmethod
    def from_fields(cls, start: str, end: str, duration_ms: int) -> "ClipRange":
        start_ms, end_ms = parse_time(start), parse_time(end)
        if start_ms >= end_ms:
            raise ValueError("O fim precisa ser depois do início.")
        if end_ms > duration_ms:
            raise ValueError("O fim precisa estar dentro da duração do vídeo.")
        return cls(start_ms, end_ms)


class OutputFormat(Enum):
    MP4 = "mp4"
    MP3 = "mp3"


@dataclass(frozen=True)
class ExportOptions:
    target: Path
    format: OutputFormat

    @classmethod
    def from_fields(cls, folder: str, name: str, format: OutputFormat) -> "ExportOptions":
        if not folder.strip() or not Path(folder).is_dir():
            raise ValueError("Escolha uma pasta de destino existente.")
        name = name.strip()
        if name.lower().endswith((".mp3", ".mp4")):
            name = name[:-4]
        if not name or name.endswith((".", " ")) or WINDOWS_CHARS.search(name):
            raise ValueError("Digite um nome de arquivo válido para o Windows.")
        if WINDOWS_DEVICES.fullmatch(name.partition(".")[0].rstrip()):
            raise ValueError("Escolha outro nome. Esse nome é reservado pelo Windows.")
        if len(name.encode("utf-16-le")) // 2 + 4 > 255:
            raise ValueError("O nome do arquivo é muito longo.")
        return cls(Path(folder) / f"{name}.{format.value}", format)


def youtube_url(value: str) -> str:
    value = value.strip()
    try:
        parts = urlsplit(value if "://" in value else f"https://{value}")
        host = parts.hostname
        port = parts.port
    except ValueError:
        raise ValueError("Insira um link válido de um vídeo do YouTube.") from None

    video_id = ""
    segments = parts.path.strip("/").split("/")
    if parts.scheme in {"http", "https"} and not (parts.username or parts.password or port):
        if host == "youtu.be" and len(segments) == 1:
            video_id = segments[0]
        elif host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
            if parts.path == "/watch":
                video_id = parse_qs(parts.query).get("v", [""])[0]
            elif len(segments) == 2 and segments[0] in {"shorts", "live", "embed"}:
                video_id = segments[1]
    if not YOUTUBE_ID.fullmatch(video_id):
        raise ValueError("Insira um link válido de um vídeo do YouTube.")
    return f"https://www.youtube.com/watch?v={video_id}"


def parse_time(value: str) -> int:
    match = TIMESTAMP.fullmatch(value.strip())
    if not match:
        raise ValueError("Use o formato HH:MM:SS, por exemplo 00:01:30.")
    hours, minutes, seconds = (int(part) for part in match.groups()[:3])
    milliseconds = int((match[4] or "0").ljust(3, "0"))
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + milliseconds


def display_time(milliseconds: int) -> str:
    seconds, fraction = divmod(max(0, milliseconds), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    whole = f"{hours:02}:{minutes:02}:{seconds:02}"
    return f"{whole}.{fraction:03}" if fraction else whole


def suggested_name(title: str) -> str:
    stem = WINDOWS_CHARS.sub(" ", title)
    stem = " ".join(stem.split())[:100].strip(" .")
    if not stem or WINDOWS_DEVICES.fullmatch(stem.partition(".")[0].rstrip()):
        return "Clipe" if not stem else f"Clipe - {stem}"
    return f"{stem} - clipe"
