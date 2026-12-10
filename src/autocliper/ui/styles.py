from PySide6.QtGui import QColor, QPalette


def dark_palette() -> QPalette:
    palette = QPalette()
    role = QPalette.ColorRole
    colors = {
        role.Window: "#0D192B",
        role.WindowText: "#ECF8F4",
        role.Base: "#0D1C2D",
        role.AlternateBase: "#162A3A",
        role.Text: "#ECF8F4",
        role.PlaceholderText: "#90ABAF",
        role.Button: "#183447",
        role.ButtonText: "#ECF8F4",
        role.Highlight: "#0C5149",
        role.HighlightedText: "#ECF8F4",
        role.ToolTipBase: "#162A3A",
        role.ToolTipText: "#ECF8F4",
    }
    for color_role, color in colors.items():
        palette.setColor(color_role, QColor(color))
    for color_role in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, color_role, QColor("#94AAAD"))
    return palette


STYLE = """
QMainWindow, QWidget#surface { background: #0D192B; }
QWidget { color: #ECF8F4; font-family: "Segoe UI"; font-size: 14px; }
QLabel#brand { font-size: 25px; font-weight: 700; }
QLabel#brandMark { background: #0D192B; border: 1px solid #0C5149; border-radius: 10px; }
QLabel#pageTitle { font-size: 32px; font-weight: 700; }
QLabel#muted, QLabel#status { color: #ABC3C5; }
QLabel#status[kind="error"] { color: #FFB7AF; }
QLabel#status[kind="success"] { color: #07F9A2; }
QLabel#fieldLabel, QLabel#videoTitle { font-weight: 600; }
QLabel#videoTitle { font-size: 18px; }
QLabel#trimSummary { color: #39DEAA; font-weight: 600; }
QWidget#stepTrack { background: #112537; border: 1px solid #24454E; border-radius: 11px; }
QLabel#step { color: #ABC3C5; border: 1px solid transparent; border-radius: 7px; padding: 5px 13px; }
QLabel#step[current="true"] {
    color: #07F9A2; background: #0C5149; border-color: #0A8967; font-weight: 700;
}
QLabel#thumbnail { color: #ABC3C5; background: #0D192B; border-radius: 7px; }
QWidget#panel { background: #112235; border: 1px solid #24454E; border-radius: 16px; }
QFrame#card { background: #162A3A; border: 1px solid #265459; border-radius: 12px; }
QLineEdit, QComboBox, QPushButton {
    background: #0D1C2D; border: 1px solid #3D676C; border-radius: 9px; padding: 8px 12px;
    min-height: 22px; selection-background-color: #0C5149; selection-color: #ECF8F4;
}
QLineEdit#clipTime { font-family: "Consolas"; font-size: 17px; }
QPushButton { background: #183447; font-weight: 600; }
QPushButton:hover { background: #1D4351; border-color: #0A8967; }
QPushButton#secondary { background: #112235; min-width: 82px; }
QPushButton#secondary:hover { background: #183447; }
QLineEdit:focus, QComboBox:focus, QPushButton:focus {
    border: 2px solid #09C184; padding: 7px 11px;
}
QPushButton#primary {
    color: #0D192B; background: #07F9A2; border-color: #07F9A2; min-width: 126px;
}
QPushButton#primary:hover { background: #09C184; border-color: #09C184; }
QPushButton#primary:focus { border-color: #ECF8F4; }
QPushButton#primary:disabled, QPushButton:disabled, QLineEdit:disabled, QComboBox:disabled {
    color: #94AAAD; background: #1B3444; border-color: #34515A;
}
QPushButton#play { min-width: 90px; }
QComboBox, QComboBox:focus { padding-right: 28px; combobox-popup: 0; }
QComboBox QAbstractItemView {
    background: #162A3A; border: 1px solid #3D676C;
    selection-background-color: #0C5149; selection-color: #ECF8F4;
}
QComboBox QAbstractItemView::item { min-height: 32px; padding: 0 10px; }
QWidget#idleScreen { background: #0A1421; border-radius: 8px; }
QSlider::groove:horizontal { background: #284B54; height: 5px; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #0A8967; border-radius: 2px; }
QSlider::handle:horizontal { background: #07F9A2; width: 13px; border-radius: 6px; margin: -4px 0; }
QSlider::handle:horizontal:disabled { background: #66868A; }
QProgressBar { border: 1px solid #3D676C; border-radius: 4px; background: #162A3A; }
QProgressBar::chunk { background: #09C184; border-radius: 3px; }
"""
