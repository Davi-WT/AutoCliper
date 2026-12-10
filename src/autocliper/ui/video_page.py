from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from autocliper.models import Video, display_time
from autocliper.ui.components import card, heading, label


class VideoPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        heading(layout, "Selecionar vídeo", "Cole o link do YouTube para carregar o vídeo.")
        layout.addSpacing(10)

        self.url = QLineEdit()
        self.url.setPlaceholderText("https://www.youtube.com/watch?v=…")
        self.url.setClearButtonEnabled(True)
        url_label = label("&Link do YouTube", "fieldLabel")
        url_label.setBuddy(self.url)
        layout.addWidget(url_label)
        layout.addWidget(self.url)
        self.retry = QPushButton("Tentar novamente")
        self.retry.hide()
        layout.addWidget(self.retry, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addSpacing(8)

        self.details = card()
        details_layout = QHBoxLayout(self.details)
        details_layout.setContentsMargins(16, 16, 16, 16)
        details_layout.setSpacing(18)
        self.thumbnail = label("Miniatura", "thumbnail", wrap=True)
        self.thumbnail.setAccessibleName("Miniatura do vídeo")
        self.thumbnail.setFixedSize(192, 108)
        self.thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        details_layout.addWidget(self.thumbnail)
        summary = QVBoxLayout()
        summary.setSpacing(5)
        summary.addStretch()
        self.title = label(style="videoTitle", wrap=True)
        self.duration = label(style="muted")
        summary.addWidget(self.title)
        summary.addWidget(self.duration)
        summary.addStretch()
        details_layout.addLayout(summary, 1)
        layout.addWidget(self.details)
        self.clear_video()
        layout.addStretch()

    def clear_video(self):
        self.details.hide()
        self.thumbnail.setText("Miniatura")
        self.title.clear()
        self.duration.clear()

    def show_video(self, video: Video):
        self.title.setText(video.title)
        self.duration.setText(display_time(video.duration_ms))
        self.details.show()

    def show_thumbnail(self, image: QPixmap):
        self.thumbnail.setPixmap(image.scaled(
            self.thumbnail.size(), Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))
