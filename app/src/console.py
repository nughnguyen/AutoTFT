"""
Console Widget for displaying log messages
"""
from datetime import datetime
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget
from PySide6.QtCore import Qt

class ConsoleWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(2)
        
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(4, 4, 4, 4)
        self.content_layout.setSpacing(4)
        self.content_layout.addStretch()
        
        self.scroll.setWidget(self.content_widget)
        self.layout.addWidget(self.scroll)

    def log(self, message: str, level: str = "info"):
        time_str = datetime.now().strftime("%H:%M:%S")
        color = "#8ea4c7"
        if level == "error":
            color = "#ef4444"
        elif level == "success":
            color = "#22c55e"
        elif level == "warning":
            color = "#f59e0b"
            
        lbl = QLabel(f"<span style='color:#475569'>[{time_str}]</span> <span style='color:{color}'>{message}</span>")
        lbl.setWordWrap(True)
        
        # Insert before stretch
        self.content_layout.insertWidget(self.content_layout.count() - 1, lbl)
        
        # Scroll to bottom
        scrollbar = self.scroll.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
