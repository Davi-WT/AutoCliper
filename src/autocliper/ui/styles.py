from PySide6.QtGui import QColor, QPalette


def dark_palette() -> QPalette:
    palette = QPalette()
    role = QPalette.ColorRole
    colors = {
        role.Window: "#141922",
        role.WindowText: "#e8eef8",
        role.Base: "#161d28",
        role.AlternateBase: "#202a39",
        role.Text: "#e8eef8",
        role.PlaceholderText: "#9eacc2",
        role.Button: "#253246",
        role.ButtonText: "#e8eef8",
        role.Highlight: "#365eac",
        role.HighlightedText: "#ffffff",
        role.ToolTipBase: "#253246",
        role.ToolTipText: "#e8eef8",
    }
    for color_role, color in colors.items():
        palette.setColor(color_role, QColor(color))
    for color_role in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, color_role, QColor("#94a2b8"))
    return palette


STYLE = """
QMainWindow, QWidget#surface { background: #141922; }
QWidget { color: #e8eef8; font-family: "Segoe UI"; font-size: 14px; }
QLabel#brand { color: #f1f5fd; font-size: 25px; font-weight: 700; }
QLabel#pageTitle { color: #f1f5fd; font-size: 30px; font-weight: 700; }
QLabel#muted, QLabel#status { color: #acbbd1; }
QLabel#status[kind="error"] { color: #ffb1b7; }
QLabel#status[kind="success"] { color: #8edbb5; }
QLabel#fieldLabel, QLabel#videoTitle { font-weight: 600; }
QLabel#videoTitle { font-size: 17px; }
QLabel#step { color: #b5c1d5; background: #202a39; border-radius: 8px; padding: 8px 12px; }
QLabel#step[current="true"] { color: #dbe8ff; background: #284477; font-weight: 700; }
QLabel#thumbnail { color: #b5c1d5; background: #111721; border-radius: 6px; }
QWidget#panel { background: #1b2432; border: 1px solid #334058; border-radius: 12px; }
QFrame#card { background: #202a39; border: 1px solid #35425a; border-radius: 12px; }
QLineEdit, QComboBox, QPushButton {
    background: #161d28; border: 1px solid #566681; border-radius: 8px; padding: 7px 11px;
    min-height: 22px; selection-background-color: #365eac; selection-color: white;
}
QPushButton { background: #253246; font-weight: 600; }
QPushButton:hover { background: #31425c; }
QLineEdit:focus, QComboBox:focus, QPushButton:focus { border: 2px solid #8fb3ff; padding: 6px 10px; }
QPushButton#primary { color: white; background: #365eac; border-color: #6d8bd0; min-width: 112px; }
QPushButton#primary:hover { background: #456fbd; }
QPushButton#primary:focus { border-color: #adc7ff; }
QPushButton#primary:disabled, QPushButton:disabled, QLineEdit:disabled, QComboBox:disabled {
    color: #94a2b8; background: #242e3e; border-color: #414e66;
}
QPushButton#play { min-width: 90px; }
QComboBox, QComboBox:focus { padding-right: 28px; combobox-popup: 0; }
QComboBox QAbstractItemView { background: #202a39; border: 1px solid #566681; }
QComboBox QAbstractItemView::item { min-height: 32px; padding: 0 10px; }
QWidget#idleScreen { background: #101620; border-radius: 7px; }
QSlider::groove:horizontal { background: #42506a; height: 5px; border-radius: 2px; }
QSlider::handle:horizontal { background: #8fb3ff; width: 13px; border-radius: 6px; margin: -4px 0; }
QSlider::handle:horizontal:disabled { background: #687790; }
QProgressBar { border: 1px solid #45536b; border-radius: 4px; background: #202a39; }
QProgressBar::chunk { background: #80a9ff; border-radius: 3px; }
"""
