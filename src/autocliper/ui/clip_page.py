from pathlib import Path

from PySide6.QtCore import QUrl, Qt
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QSlider, QStackedWidget, QVBoxLayout, QWidget

from autocliper.models import Video, display_time
from autocliper.ui.components import card, heading, label
from autocliper.ui.time_field import TimeField


class ClipPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        heading(layout, "Definir o clipe", "Escolha o intervalo e aguarde a prévia carregar para avançar.")
        self.total = label(style="trimSummary")
        layout.addWidget(self.total)

        timing = QHBoxLayout()
        timing.setSpacing(12)
        self.start = TimeField()
        self.end = TimeField()
        for title, field in (("&Início", self.start), ("&Fim", self.end)):
            field.setObjectName("clipTime")
            group = QVBoxLayout()
            group.setSpacing(6)
            caption = label(title, "fieldLabel")
            caption.setBuddy(field)
            group.addWidget(caption)
            group.addWidget(field)
            timing.addLayout(group, 1)
        layout.addLayout(timing)

        player_card = card()
        player_layout = QVBoxLayout(player_card)
        player_layout.setContentsMargins(10, 10, 10, 10)
        player_layout.setSpacing(6)
        self.screen = QStackedWidget()
        self.screen.setMinimumHeight(170)
        idle_screen = QWidget()
        idle_screen.setObjectName("idleScreen")
        self.video = QVideoWidget()
        self.screen.addWidget(idle_screen)
        self.screen.addWidget(self.video)
        player_layout.addWidget(self.screen, 1)
        controls = QHBoxLayout()
        self.play = QPushButton("Reproduzir")
        self.play.setObjectName("play")
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setAccessibleName("Posição da prévia")
        self.elapsed = label("00:00:00 / 00:00:00", "muted")
        controls.addWidget(self.play)
        controls.addWidget(self.seek, 1)
        controls.addWidget(self.elapsed)
        player_layout.addLayout(controls)
        layout.addWidget(player_card, 1)

        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video)
        self.player.positionChanged.connect(self.refresh_position)
        self.player.durationChanged.connect(self.change_duration)
        self.player.seekableChanged.connect(self.seek.setEnabled)
        self.player.playbackStateChanged.connect(self.change_playback)
        self.play.clicked.connect(self.toggle_play)
        self.seek.sliderMoved.connect(self.player.setPosition)
        self.clear_preview()

    def set_video(self, video: Video):
        self.total.setText(f"Duração do vídeo: {display_time(video.duration_ms)}")
        self.start.prefill("00:00:00")
        self.end.clear()

    def clear_preview(self):
        self.player.stop()
        self.player.setSource(QUrl())
        self.screen.setCurrentIndex(0)
        self.play.setEnabled(False)
        self.seek.setEnabled(False)
        self.change_duration(0)

    def play_preview(self, path: Path):
        self.screen.setCurrentWidget(self.video)
        source = QUrl.fromLocalFile(str(path))
        if self.player.source() != source:
            self.player.setSource(source)
        else:
            self.player.setPosition(0)
        self.play.setEnabled(True)
        self.player.play()

    def preview_loaded(self, path: Path) -> bool:
        status = QMediaPlayer.MediaStatus
        return (
            self.player.source() == QUrl.fromLocalFile(str(path))
            and self.player.hasVideo()
            and self.player.duration() > 0
            and self.player.mediaStatus() in (
                status.LoadedMedia, status.BufferingMedia, status.BufferedMedia, status.EndOfMedia,
            )
        )

    def change_duration(self, duration: int):
        self.seek.setRange(0, duration)
        self.refresh_position(self.player.position() if duration else 0)

    def refresh_position(self, position: int):
        if not self.seek.isSliderDown():
            self.seek.setValue(position)
        self.elapsed.setText(f"{display_time(position)} / {display_time(self.seek.maximum())}")

    def change_playback(self, state: QMediaPlayer.PlaybackState):
        self.play.setText("Pausar" if state == QMediaPlayer.PlaybackState.PlayingState else "Reproduzir")

    def toggle_play(self):
        if self.player.isPlaying():
            self.player.pause()
        else:
            if self.player.mediaStatus() == QMediaPlayer.MediaStatus.EndOfMedia:
                self.player.setPosition(0)
            self.player.play()
