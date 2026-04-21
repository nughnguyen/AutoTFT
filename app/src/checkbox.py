"""
Champion selection card widgets.

State 0: Unchecked
State 1: Buy 3 times
State 2: Buy unlimited
"""
from pathlib import Path
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class ThreeStateCheckBox(QWidget):
    """Card-style champion selector that preserves the old checkbox interface."""

    state_changed = Signal(str, int)

    def __init__(self, name: str, image_path: str | Path | None = None, parent=None):
        super().__init__(parent)
        self.champion_name = name
        self.image_path = Path(image_path) if image_path else None
        self.state = 0          # 0=off, 1=buy×3, 2=buy unlimited
        self.buy_count = 0
        self._pixmap_cache: QPixmap | None = None
        self._build_ui()
        self._load_pixmap()
        self.update_display()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(60, 60)
        layout.addWidget(self.image_label)

        self.name_label = QLabel(self.champion_name)
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setWordWrap(True)
        layout.addWidget(self.name_label)

        self.state_label = QLabel("OFF")
        self.state_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.state_label)

        self.setMinimumSize(80, 100)
        self.setCursor(Qt.PointingHandCursor)

    def _load_pixmap(self):
        if self.image_path and self.image_path.exists():
            self._pixmap_cache = QPixmap(str(self.image_path))
        else:
            self._pixmap_cache = None

    def _refresh_scaled_pixmap(self):
        if self._pixmap_cache and not self._pixmap_cache.isNull():
            size = self.image_label.size()
            scaled = self._pixmap_cache.scaled(
                size, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.image_label.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refresh_scaled_pixmap()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.on_clicked()
        else:
            super().mousePressEvent(event)

    def on_clicked(self):
        # Cycle: 0 → 1 → 2 → 0
        self.state = (self.state + 1) % 3
        if self.state == 0:
            self.buy_count = 0
        self.update_display()
        self.state_changed.emit(self.champion_name, self.state)

    def update_display(self):
        STATE_STYLES = {
            0: ("OFF",     "color:#6b7d99; border:1px solid #2b3d5d;"),
            1: ("×3",      "color:#facc15; border:2px solid #ca8a04; background:rgba(202,138,4,0.15);"),
            2: ("∞",       "color:#4ade80; border:2px solid #16a34a; background:rgba(22,163,74,0.15);"),
        }
        text, style = STATE_STYLES[self.state]
        self.state_label.setText(text)
        self.state_label.setStyleSheet(
            f"border-radius:8px; padding:2px 6px; font-weight:700; {style}"
        )

        # Dim image when off
        opacity = "1.0" if self.state else "0.35"
        self.image_label.setStyleSheet(f"opacity:{opacity};")
        self._refresh_scaled_pixmap()

    def on_champion_bought(self):
        """Called externally when a buy for this champion was executed."""
        if self.state == 0:
            return
        if self.state == 1:
            self.buy_count += 1
            if self.buy_count >= 3:
                self.state = 0
                self.buy_count = 0
                self.update_display()
                self.state_changed.emit(self.champion_name, self.state)
        # state 2 = unlimited: never reset automatically

    def get_state(self) -> int:
        return self.state

    def set_state(self, state: int):
        if state not in (0, 1, 2):
            return
        if state in (0, 1):
            self.buy_count = 0
        self.state = state
        self.update_display()
