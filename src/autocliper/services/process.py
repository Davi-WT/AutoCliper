import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, Signal


def binary(name: str) -> Path:
    filename = f"{name}.exe" if os.name == "nt" else name
    if getattr(sys, "frozen", False):
        root = Path(sys._MEIPASS)
    else:
        root = Path(__file__).resolve().parents[3]
    bundled = root / "tools-bin" / filename
    installed = shutil.which(filename)
    if bundled.is_file():
        return bundled
    if installed:
        return Path(installed).resolve()
    raise ValueError(f"Dependência ausente: {filename}. Use a pasta completa do AutoCliper.")


@dataclass(frozen=True)
class Result:
    ok: bool
    output: str
    error: str


class Job(QObject):
    completed = Signal(object)
    output_line = Signal(str)

    def __init__(self, parent: QObject, program: Path, arguments: list[str],
                 *, timeout_ms: int = 0, collect_output: bool = True):
        super().__init__(parent)
        self.collect_output = collect_output
        self.stdout = bytearray()
        self.stderr = bytearray()
        self.pending = b""
        self.done = False
        self.timed_out = False
        self.process = QProcess(self)
        self.process.setProgram(str(program))
        self.process.setArguments(arguments)
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert("PYTHONIOENCODING", "utf-8")
        self.process.setProcessEnvironment(environment)
        self.process.readyReadStandardOutput.connect(self.read_stdout)
        self.process.readyReadStandardError.connect(self.read_stderr)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.setInterval(timeout_ms)
        self.timeout.timeout.connect(self.expire)

    def start(self):
        if self.timeout.interval():
            self.timeout.start()
        self.process.start()

    def read_stdout(self, *, flush: bool = False):
        data = bytes(self.process.readAllStandardOutput())
        if self.collect_output:
            self.stdout.extend(data)
        lines = (self.pending + data).split(b"\n")
        self.pending = lines.pop()
        if flush and self.pending:
            lines.append(self.pending)
            self.pending = b""
        for line in lines:
            self.output_line.emit(line.decode("utf-8", errors="replace").strip())

    def read_stderr(self):
        self.stderr.extend(bytes(self.process.readAllStandardError()))
        del self.stderr[:-16384]

    def finished(self, exit_code: int, status: QProcess.ExitStatus):
        self.read_stdout(flush=True)
        self.read_stderr()
        normal = status == QProcess.ExitStatus.NormalExit
        error = self.stderr.decode("utf-8", errors="replace")
        if self.timed_out:
            error = "A operação demorou demais. Tente novamente."
        self.complete(normal and exit_code == 0 and not self.timed_out, error)

    def process_error(self, error: QProcess.ProcessError):
        if error == QProcess.ProcessError.FailedToStart:
            self.complete(False, self.process.errorString())

    def complete(self, ok: bool, error: str):
        if self.done:
            return
        self.done = True
        self.timeout.stop()
        self.completed.emit(Result(ok, self.stdout.decode("utf-8", errors="replace"), error))
        self.deleteLater()

    def expire(self):
        self.timed_out = True
        self.kill()

    def kill(self):
        pid = self.process.processId()
        if not pid:
            return
        if os.name == "nt":
            taskkill = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "taskkill.exe"
            try:
                subprocess.run(
                    [str(taskkill), "/PID", str(pid), "/T", "/F"],
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                pass
        self.process.kill()
