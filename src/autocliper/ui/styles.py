STYLE = """
QMainWindow, QWidget#surface { background: #f3f6fa; }
QWidget { color: #202c3f; font-family: "Segoe UI"; font-size: 14px; }
QLabel#brand { color: #17263d; font-size: 25px; font-weight: 700; }
QLabel#pageTitle { color: #17263d; font-size: 30px; font-weight: 700; }
QLabel#muted, QLabel#status { color: #506079; }
QLabel#status[kind="error"] { color: #9d2329; }
QLabel#status[kind="success"] { color: #1a6c47; }
QLabel#fieldLabel, QLabel#videoTitle { font-weight: 600; }
QLabel#videoTitle { font-size: 17px; }
QLabel#step { color: #54647c; background: #e9eef5; border-radius: 8px; padding: 8px 12px; }
QLabel#step[current="true"] { color: #154a9b; background: #dce9ff; font-weight: 700; }
QLabel#thumbnail { color: #c4cfde; background: #26374d; border-radius: 6px; }
QFrame#card, QWidget#panel { background: white; border: 1px solid #dce4ef; border-radius: 12px; }
QLineEdit, QComboBox, QPushButton {
    background: white; border: 1px solid #a6b6cb; border-radius: 8px; padding: 7px 11px;
    min-height: 22px; selection-background-color: #245bb4; selection-color: white;
}
QPushButton { font-weight: 600; }
QPushButton:hover { background: #edf4ff; }
QLineEdit:focus, QComboBox:focus, QPushButton:focus { border: 2px solid #2461bc; padding: 6px 10px; }
QPushButton#primary { color: white; background: #2057ae; border-color: #2057ae; min-width: 112px; }
QPushButton#primary:hover { background: #174890; }
QPushButton#primary:focus { border-color: #101e36; }
QPushButton#primary:disabled, QPushButton:disabled, QLineEdit:disabled, QComboBox:disabled {
    color: #576780; background: #edf1f6; border-color: #d3dce8;
}
QPushButton#play { min-width: 90px; }
QComboBox { padding-right: 28px; }
QComboBox::drop-down { subcontrol-origin: border; subcontrol-position: top right; width: 24px; border: none; }
QWidget#idleScreen { background: #18253a; border-radius: 7px; }
QSlider::groove:horizontal { background: #dce4ef; height: 5px; border-radius: 2px; }
QSlider::handle:horizontal { background: #2057ae; width: 13px; border-radius: 6px; margin: -4px 0; }
QSlider::handle:horizontal:disabled { background: #9baac0; }
QProgressBar { border: 1px solid #d0dceb; border-radius: 4px; background: #edf1f6; }
QProgressBar::chunk { background: #2864c1; border-radius: 3px; }
"""
