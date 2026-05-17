import sys
import os
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QSpinBox, QSlider, QPushButton, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor, QPixmap, QPainter

# DPI setup
QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)

def create_soft_shadow(blur=20, offset_y=6, alpha=50):
    shadow = QGraphicsDropShadowEffect()
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, offset_y)
    shadow.setColor(QColor(0, 0, 0, alpha))
    return shadow

class BackgroundWidget(QWidget):
    def __init__(self, image_path):
        super().__init__()
        self.pixmap = QPixmap(image_path)
        if self.pixmap.isNull():
            print(f"⚠️ Warning: Failed to load background: {image_path}")
        self.setAttribute(Qt.WA_TransparentForMouseEvents)  # Let clicks pass through if needed

    def paintEvent(self, event):
        if self.pixmap.isNull():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        # Scale to cover while preserving aspect ratio
        scaled = self.pixmap.scaled(
            self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
        )
        x = (self.width() - scaled.width()) // 2
        y = (self.height() - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)

class FloatingNumbersUI(QWidget):
    def __init__(self, bg_image_path):
        super().__init__()
        self.setWindowState(Qt.WindowFullScreen)
        self.setWindowFlags(Qt.FramelessWindowHint)  # True fullscreen

        # Background
        self.bg = BackgroundWidget(bg_image_path)
        self.bg.setParent(self)

        # Main centered container
        self.container = QWidget()
        self.container.setFixedWidth(420)  # Consistent column width
        self.container.setStyleSheet("background: transparent;")  # Fully transparent!

        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(24)  # Equal spacing between all elements
        layout.setAlignment(Qt.AlignCenter)

        # --- Title (floating card style) ---
        title = QLabel("Numbers Configuration")
        title.setFont(QFont("Segoe UI", 24, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #2d2d2d; background: rgba(255, 255, 255, 180); padding: 16px; border-radius: 18px;")
        title.setGraphicsEffect(create_soft_shadow(blur=25, offset_y=8, alpha=60))
        layout.addWidget(title)

        # --- Input Factory ---
        def create_control(widget, label_text=""):
            # Style the widget with glass gradient
            widget.setFixedHeight(50)
            widget.setStyleSheet(f"""
                background: rgba(255, 255, 255, 160);
                border: 1px solid rgba(255, 255, 255, 80);
                border-radius: 16px;
                padding: 0 16px;
                color: #2d2d2d;
                font-size: 14px;
            """)
            # Add gradient overlay via stylesheet extension
            if isinstance(widget, (QComboBox, QSpinBox)):
                widget.setStyleSheet(widget.styleSheet() + """
                    QComboBox {
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                    stop:0 rgba(255, 216, 197, 180), stop:1 rgba(224, 194, 255, 180));
                    }
                    QSpinBox {
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                    stop:0 rgba(255, 216, 197, 180), stop:1 rgba(224, 194, 255, 180));
                    }
                """)
            widget.setGraphicsEffect(create_soft_shadow(blur=18, offset_y=5, alpha=40))
            return widget

        # --- Mode Dropdown ---
        mode_combo = create_control(QComboBox())
        mode_combo.addItems(["Addition", "Subtraction", "Multiplication", "Mixed"])
        layout.addWidget(mode_combo)

        # --- Number Range (two spin boxes + "to") ---
        range_widget = QWidget()
        range_widget.setFixedHeight(50)
        range_widget.setStyleSheet("background: transparent;")
        range_layout = QHBoxLayout(range_widget)
        range_layout.setContentsMargins(16, 0, 16, 0)
        range_layout.setSpacing(12)

        spin1 = QSpinBox()
        spin1.setRange(1, 100)
        spin1.setValue(10)
        spin2 = QSpinBox()
        spin2.setRange(1, 100)
        spin2.setValue(20)

        for s in (spin1, spin2):
            s.setFixedHeight(50)
            s.setStyleSheet("""
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(255, 216, 197, 180), stop:1 rgba(224, 194, 255, 180));
                border: 1px solid rgba(255, 255, 255, 80);
                border-radius: 16px;
                padding: 0 12px;
                color: #2d2d2d;
            """)
            s.setGraphicsEffect(create_soft_shadow(blur=18, offset_y=5, alpha=40))

        range_layout.addWidget(spin1)
        range_layout.addWidget(QLabel("to"))
        range_layout.addWidget(spin2)
        layout.addWidget(range_widget)

        # --- Sliders ---
        def create_slider(label_text, default=1000):
            # Label
            lbl = QLabel(f"{label_text}: {default}ms")
            lbl.setFont(QFont("Segoe UI", 11))
            lbl.setStyleSheet("color: #555; background: rgba(255, 255, 255, 170); padding: 8px; border-radius: 12px;")
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setGraphicsEffect(create_soft_shadow(blur=12, offset_y=3, alpha=30))
            layout.addWidget(lbl)

            # Slider
            slider = QSlider(Qt.Horizontal)
            slider.setRange(200, 3000)
            slider.setValue(default)
            slider.setFixedHeight(30)

            def update(v):
                lbl.setText(f"{label_text}: {v}ms")
            slider.valueChanged.connect(update)

            slider.setStyleSheet("""
                QSlider::groove:horizontal {
                    height: 6px;
                    background: rgba(200, 200, 200, 100);
                    border-radius: 3px;
                }
                QSlider::handle:horizontal {
                    background: white;
                    border: 3px solid #8A5CF5;
                    width: 22px;
                    height: 22px;
                    margin: -9px 0;
                    border-radius: 14px;
                }
                QSlider::sub-page:horizontal {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 rgba(255, 179, 128, 160), stop:1 rgba(138, 92, 245, 160));
                    border-radius: 3px;
                }
            """)
            slider.setGraphicsEffect(create_soft_shadow(blur=15, offset_y=4, alpha=35))
            layout.addWidget(slider)

        create_slider("Speed")
        create_slider("Intermediate")

        # --- Start Session Button (hero) ---
        start_btn = QPushButton("Start Session")
        start_btn.setFixedHeight(68)
        start_btn.setFont(QFont("Segoe UI", 18, QFont.Bold))
        start_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(255, 154, 118, 220), stop:1 rgba(138, 92, 245, 220));
                color: white;
                border: none;
                border-radius: 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 rgba(255, 138, 101, 230), stop:1 rgba(122, 76, 229, 230));
            }
        """)
        start_btn.setGraphicsEffect(create_soft_shadow(blur=30, offset_y=10, alpha=70))
        layout.addWidget(start_btn)

        # Add container to main layout (centered)
        main_layout = QVBoxLayout(self)
        main_layout.addWidget(self.container)
        main_layout.setAlignment(Qt.AlignCenter)

        # Allow escape to close
        self.keyPressEvent = lambda e: (QApplication.quit() if e.key() == Qt.Key_Escape else None)

    def resizeEvent(self, event):
        self.bg.resize(self.size())
        super().resizeEvent(event)

# ─────────────── RUN ───────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)

    BG_PATH = "focus_background.png"  # ← 🔁 CHANGE THIS TO YOUR IMAGE PATH

    if not os.path.isfile(BG_PATH):
        print(f"❌ Background image not found: {BG_PATH}")
        print("Please update BG_PATH with the correct file path.")
        sys.exit(1)

    window = FloatingNumbersUI(BG_PATH)
    window.show()
    sys.exit(app.exec())