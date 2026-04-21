"""
Tab Wassup - Main control panel
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, 
                               QComboBox, QPushButton, QLabel, QGroupBox, 
                               QSlider, QListView, QSpacerItem, QSizePolicy, QScrollArea)
from PySide6.QtCore import Signal, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from src.hotkey import get_available_hotkeys

class WassupTab(QWidget):
    # Signals required:
    # We saw methods: on_buy_speed_changed, on_reroll_speed_changed
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self._populate_hotkey_combo()
        
    def setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(10, 10, 10, 10)
        
        # Split into two columns
        columns_layout = QHBoxLayout()
        
        # LEFT COLUMN
        left_col = QVBoxLayout()
        
        # Chế Độ
        mode_group = QGroupBox("Chế Độ")
        mode_layout = QVBoxLayout(mode_group)
        self.eco_combo = QComboBox()
        self.eco_combo.addItems(["Bật/Tắt", "Luôn Bật"])
        mode_layout.addWidget(self.eco_combo)
        left_col.addWidget(mode_group)
        
        # Kinh Tế
        eco_group = QGroupBox("Kinh Tế")
        eco_layout = QVBoxLayout(eco_group)
        self.kinhte_combo = QComboBox()
        self.kinhte_combo.addItems(["Full Buy", "Keep 50 Gold"])
        eco_layout.addWidget(self.kinhte_combo)
        left_col.addWidget(eco_group)
        
        # Hotkey
        hk_group = QGroupBox("Hotkey")
        hk_layout = QGridLayout(hk_group)
        self.hold_hk_combo = QComboBox()
        self.toggle_hk_combo = QComboBox()
        hk_layout.addWidget(QLabel("Phím Giữ"), 0, 0)
        hk_layout.addWidget(self.hold_hk_combo, 1, 0)
        hk_layout.addWidget(QLabel("Phím Bật/Tắt"), 2, 0)
        hk_layout.addWidget(self.toggle_hk_combo, 3, 0)
        
        hk_desc = QLabel("Hold: Space | Toggle: F2")
        hk_desc.setStyleSheet("color: #94a3b8; font-size: 9pt;")
        hk_layout.addWidget(hk_desc, 4, 0)
        left_col.addWidget(hk_group)
        
        columns_layout.addLayout(left_col)
        
        # RIGHT COLUMN
        right_col = QVBoxLayout()
        
        # Chức Năng
        func_group = QGroupBox("Chức Năng")
        func_layout = QVBoxLayout(func_group)
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Only Buy", "Only Reroll", "Both"])
        
        from PySide6.QtWidgets import QCheckBox
        self.auto_deploy_cb = QCheckBox("Tự động bỏ lên sàn (W)")
        self.auto_deploy_cb.setChecked(True)
        self.auto_deploy_cb.setStyleSheet("color: #38bdf8; font-weight: bold;")
        
        func_layout.addWidget(self.mode_combo)
        func_layout.addWidget(self.auto_deploy_cb)
        right_col.addWidget(func_group)
        
        # Tốc Độ
        speed_group = QGroupBox("Tốc Độ")
        speed_layout = QHBoxLayout(speed_group)
        
        # Reroll Slider Layout
        roll_layout = QVBoxLayout()
        roll_lbl_top = QLabel("Reroll")
        roll_lbl_top.setStyleSheet("font-weight: bold; margin-bottom: 5px;")
        self.roll_slider = QSlider(Qt.Horizontal)
        self.roll_slider.setRange(100, 1000)
        self.roll_slider.setValue(250)
        self.roll_slider.valueChanged.connect(self.on_reroll_speed_changed)
        self.roll_lbl = QLabel("Reroll Speed: 250ms")
        self.roll_lbl.setStyleSheet("color: #38bdf8; font-size: 9pt;")
        self.roll_lbl.setAlignment(Qt.AlignCenter)
        
        roll_layout.addWidget(roll_lbl_top)
        roll_layout.addWidget(self.roll_slider)
        roll_layout.addWidget(self.roll_lbl)
        
        # Buy Slider Layout
        buy_layout = QVBoxLayout()
        buy_lbl_top = QLabel("Mua")
        buy_lbl_top.setStyleSheet("font-weight: bold; margin-bottom: 5px;")
        self.buy_slider = QSlider(Qt.Horizontal)
        self.buy_slider.setRange(10, 500)
        self.buy_slider.setValue(10)
        self.buy_slider.valueChanged.connect(self.on_buy_speed_changed)
        self.buy_lbl = QLabel("Buy Speed: 10ms")
        self.buy_lbl.setStyleSheet("color: #f97316; font-size: 9pt;")
        self.buy_lbl.setAlignment(Qt.AlignCenter)
        
        buy_layout.addWidget(buy_lbl_top)
        buy_layout.addWidget(self.buy_slider)
        buy_layout.addWidget(self.buy_lbl)
        
        # Threshold Slider Layout
        thresh_layout = QVBoxLayout()
        thresh_lbl_top = QLabel("Độ Nhạy (Threshold)")
        thresh_lbl_top.setStyleSheet("font-weight: bold; margin-bottom: 5px;")
        self.thresh_slider = QSlider(Qt.Horizontal)
        self.thresh_slider.setRange(10, 95)
        self.thresh_slider.setValue(45)
        self.thresh_slider.valueChanged.connect(self.on_thresh_changed)
        self.thresh_lbl = QLabel("Threshold: 0.45")
        self.thresh_lbl.setStyleSheet("color: #10b981; font-size: 9pt;")
        self.thresh_lbl.setAlignment(Qt.AlignCenter)
        
        thresh_layout.addWidget(thresh_lbl_top)
        thresh_layout.addWidget(self.thresh_slider)
        thresh_layout.addWidget(self.thresh_lbl)
        
        speed_layout.addLayout(roll_layout)
        speed_layout.addSpacing(20)
        speed_layout.addLayout(buy_layout)
        speed_layout.addSpacing(20)
        speed_layout.addLayout(thresh_layout)
        right_col.addWidget(speed_group)
        
        right_col.addStretch()
        columns_layout.addLayout(right_col)
        
        self.layout.addLayout(columns_layout)
        
        # BOTTOM ROW: Thao Tác
        action_group = QGroupBox("Thao Tác")
        action_layout = QHBoxLayout(action_group)
        self.reset_btn = QPushButton("Đặt Lại")
        self.reset_btn.setObjectName("primaryBtn")
        self.reset_btn.clicked.connect(self.reset_all)
        self.discord_btn = QPushButton("Discord")
        self.discord_btn.setObjectName("blueBtn")
        self.discord_btn.clicked.connect(self.open_discord_channel)
        action_layout.addWidget(self.reset_btn)
        action_layout.addWidget(self.discord_btn)
        self.layout.addWidget(action_group)
        
        self.layout.addStretch()

    def _populate_hotkey_combo(self):
        options = get_available_hotkeys()
        self.hold_hk_combo.clear()
        self.toggle_hk_combo.clear()
        for label, value in options:
            self.hold_hk_combo.addItem(label, value)
            self.toggle_hk_combo.addItem(label, value)

    def on_buy_speed_changed(self, val):
        self.buy_lbl.setText(f"Buy Speed: {val}ms")

    def on_reroll_speed_changed(self, val):
        self.roll_lbl.setText(f"Reroll Speed: {val}ms")

    def on_thresh_changed(self, val):
        self.thresh_lbl.setText(f"Threshold: {val/100.0:.2f}")

    def get_buy_sleep(self):
        return self.buy_slider.value() / 1000.0

    def get_reroll_cooldown(self):
        return self.roll_slider.value() / 1000.0

    def get_threshold(self):
        return self.thresh_slider.value() / 100.0
        
    def get_hold_hotkey(self):
        return self.hold_hk_combo.currentData()

    def get_toggle_hotkey(self):
        return self.toggle_hk_combo.currentData()

    def set_hotkeys(self, hold, toggle):
        self.set_hold_hotkey(hold)
        self.set_toggle_hotkey(toggle)

    def set_hold_hotkey(self, val):
        self._set_combo_value(self.hold_hk_combo, val)

    def set_toggle_hotkey(self, val):
        self._set_combo_value(self.toggle_hk_combo, val)

    def _set_combo_value(self, combo, val):
        idx = combo.findData(val)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def reset_all(self):
        self.hold_hk_combo.setCurrentText("space")
        self.toggle_hk_combo.setCurrentText("f2")
        self.buy_slider.setValue(50)
        self.roll_slider.setValue(300)
    
    def open_discord_channel(self):
        QDesktopServices.openUrl(QUrl("https://dsc.gg/gumballz"))
        
    def set_status(self, text):
        pass # Compatibility no-op
