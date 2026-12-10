from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from autocliper.models import OutputFormat
from autocliper.ui.components import heading, label


class ExportPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        heading(layout, "Salvar clipe", "Escolha onde salvar o arquivo e em qual formato.")
        self.summary = label(style="trimSummary", wrap=True)
        layout.addWidget(self.summary)
        layout.addSpacing(6)

        self.folder = QLineEdit()
        self.folder.setReadOnly(True)
        self.folder.setPlaceholderText("Selecione uma pasta")
        self.browse = QPushButton("Escolher pasta…")
        self.browse.clicked.connect(self.choose_folder)
        folder_label = label("&Pasta de destino", "fieldLabel")
        folder_label.setBuddy(self.browse)
        layout.addWidget(folder_label)
        folder_row = QHBoxLayout()
        folder_row.setSpacing(10)
        folder_row.addWidget(self.folder, 1)
        folder_row.addWidget(self.browse)
        layout.addLayout(folder_row)
        layout.addSpacing(6)

        self.name = QLineEdit()
        self.name.setPlaceholderText("Nome do clipe")
        self.format = QComboBox()
        self.format.addItem("MP4 (vídeo)", OutputFormat.MP4)
        self.format.addItem("MP3 (áudio)", OutputFormat.MP3)
        options_row = QHBoxLayout()
        options_row.setSpacing(12)
        for title, field, stretch in (("&Nome do arquivo", self.name, 3), ("&Formato", self.format, 2)):
            group = QVBoxLayout()
            group.setSpacing(6)
            caption = label(title, "fieldLabel")
            caption.setBuddy(field)
            group.addWidget(caption)
            group.addWidget(field)
            options_row.addLayout(group, stretch)
        layout.addLayout(options_row)
        layout.addStretch()

    def reset(self, name: str = ""):
        downloads = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        self.folder.setText(downloads if downloads and Path(downloads).is_dir() else "")
        self.name.setText(name)
        self.format.setCurrentIndex(0)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Pasta de destino", self.folder.text())
        if folder:
            self.folder.setText(folder)
