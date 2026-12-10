from pathlib import Path

root = Path(SPECPATH)
assets = root / "src" / "autocliper" / "assets"
tool_names = ("yt-dlp.exe", "deno.exe", "ffmpeg.exe", "ffprobe.exe")
tool_files = [root / "tools-bin" / name for name in tool_names]
missing = [path.name for path in tool_files if not path.is_file()]
if missing:
    raise SystemExit(f"Coloque os executáveis em tools-bin antes de compilar: {', '.join(missing)}")

analysis = Analysis(
    [str(root / "src" / "autocliper" / "main.py")],
    pathex=[str(root / "src")],
    datas=[(str(path), "tools-bin") for path in tool_files]
    + [(str(assets / "autocliper.png"), "autocliper/assets")],
)
archive = PYZ(analysis.pure)
app = EXE(
    archive, analysis.scripts, [], exclude_binaries=True, name="AutoCliper", console=False,
    icon=str(assets / "autocliper.ico"),
)
distribution = COLLECT(app, analysis.binaries, analysis.datas, name="AutoCliper")
