"""
Main application window - PySide6 GUI
"""
import json
import os
import sys
from pathlib import Path
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QLabel, QTabWidget, QScrollArea, QDialog, QDialogButtonBox, 
                               QMessageBox, QPushButton, QFrame)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QPixmap

class SelectedHeroPreview(QFrame):
    """
    Mini card for the 'Selected Champions' banner.
    Matches the exact design with a red 'X' button and state pill.
    """
    remove_requested = Signal(str)
    
    def __init__(self, name, state, icon_path, parent=None):
        super().__init__(parent)
        self.name = name
        self.state = state
        self._build_ui(icon_path)

    def _build_ui(self, icon_path):
        self.setFixedSize(84, 66) # More compact now without names
        self.setObjectName("selectedHeroPreview")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(0)
        
        # Image Area
        self.img_area = QFrame()
        self.img_area.setFixedSize(72, 54)
        self.img_area.setObjectName("previewImgArea")
        
        self.img_lbl = QLabel(self.img_area)
        self.img_lbl.setFixedSize(72, 54)
        self.img_lbl.setScaledContents(True)
        if icon_path:
            self.img_lbl.setPixmap(QPixmap(icon_path))
        self.img_lbl.setStyleSheet("border-radius: 6px; background: #0f172a;")
        
        # Close Button (Red X) - Top Right
        self.close_btn = QPushButton("✕", self.img_area)
        self.close_btn.setFixedSize(18, 18)
        self.close_btn.move(56, -2)
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: #ef4444;
                color: white;
                border-radius: 9px;
                font-weight: bold;
                font-size: 9pt;
                border: 1px solid #0b0e14;
            }
            QPushButton:hover {
                background-color: #f87171;
            }
        """)
        self.close_btn.clicked.connect(lambda: self.remove_requested.emit(self.name))
        
        # Pill Badge Overlay - Top Left
        self.pill_badge = QLabel("x3" if self.state == 1 else "∞", self.img_area)
        self.pill_badge.setAlignment(Qt.AlignCenter)
        pill_color = "#8b5cf6" if self.state == 1 else "#f97316"
        self.pill_badge.setStyleSheet(f"""
            background-color: {pill_color};
            color: white;
            border-radius: 4px;
            font-weight: bold;
            font-size: 7pt;
            padding: 0px 4px;
            border: 1px solid #334155;
        """)
        self.pill_badge.setFixedSize(24, 16)
        self.pill_badge.move(-2, -2)
        
        main_layout.addWidget(self.img_area, alignment=Qt.AlignCenter)
        

from src.console import ConsoleWidget
from src.wassup_tab import WassupTab
from src.unit_tab import UnitTab
from src.comps_tab import CompsTab
from src.detection_thread import DetectionThread
from src.fast_detector import FastDetector
from src.hotkey import HotkeyListener, format_hotkey_name

def get_base_path():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS).parent
    return Path(__file__).parent.parent

def get_settings_path():
    return get_base_path() / 'settings.json'

def get_resources_path():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS) / 'resources'
    return get_base_path() / 'resources'

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = {'hotkeys': {'hold': 'space', 'toggle': 'f2'}}
        self.selected_champions = {}
        self.current_season = 'season17'
        self.is_running = False
        
        self.load_app_settings()
        self.setup_ui()
        self.setup_connections()
        self.setup_detection()
        
    def load_app_settings(self):
        path = get_settings_path()
        if path.exists():
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.settings.update(data)
            except Exception as e:
                print(f"Error loading settings.json: {e}")

    def save_app_settings(self):
        path = get_settings_path()
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Lỗi khi lưu settings.json: {e}")

    def setup_ui(self):
        self.setWindowTitle("Auto TFT - Made by GumballZ")
        self.setFixedSize(1280, 720) # 16:9 Aspect Ratio
        
        icon_path = get_resources_path() / "Logo" / "gumballz.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
            
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)
        
        # 1. Top Banner Row
        top_row = QHBoxLayout()
        top_row.setSpacing(12)
        
        self.banner = QWidget()
        self.banner.setObjectName("activityBannerInactive")
        self.banner.setFixedSize(280, 120)
        banner_layout = QVBoxLayout(self.banner)
        self.banner_title = QLabel("Đang dừng")
        self.banner_title.setStyleSheet("font-size: 16pt; font-weight: bold; color: white;")
        self.banner_desc = QLabel("Chọn chế độ chạy và dùng hotkey để bắt đầu auto buy.")
        self.banner_desc.setWordWrap(True)
        self.banner_desc.setStyleSheet("color: #94a3b8; font-size: 10pt;")
        banner_layout.addWidget(self.banner_title)
        banner_layout.addWidget(self.banner_desc)
        banner_layout.addStretch()
        
        self.selected_banner = QWidget()
        self.selected_banner.setObjectName("selectedBanner")
        self.selected_banner.setFixedHeight(120)
        selected_layout = QVBoxLayout(self.selected_banner)
        selected_layout.setContentsMargins(16, 12, 16, 12)
        self.selected_lbl = QLabel("Tướng đã chọn (0)")
        self.selected_lbl.setStyleSheet("color: #38bdf8; font-weight: bold;")
        selected_layout.addWidget(self.selected_lbl)
        
        self.selected_view = QScrollArea()
        self.selected_view.setStyleSheet("background: transparent;")
        self.selected_content = QWidget()
        self.selected_content_layout = QHBoxLayout(self.selected_content)
        self.selected_content_layout.setContentsMargins(10, 0, 10, 0)
        self.selected_content_layout.setSpacing(12)
        
        # Add stretch at start and end to center items
        self.selected_content_layout.addStretch()
        self.selected_content_layout.addStretch()
        
        self.selected_view.setWidget(self.selected_content)
        self.selected_view.setWidgetResizable(True)
        selected_layout.addWidget(self.selected_view)
        
        top_row.addWidget(self.banner)
        top_row.addWidget(self.selected_banner, stretch=1)
        main_layout.addLayout(top_row)
        
        # 2. Bottom Row
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(12)
        
        # Left Workspace
        left_workspace = QWidget()
        left_layout = QVBoxLayout(left_workspace)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)
        
        self.wassup_tab = WassupTab()
        self.unit_tab = UnitTab(self.current_season)
        self.comps_tab = CompsTab()
        
        self.tabs.addTab(self.wassup_tab, "🏠 Menu Main")
        self.tabs.addTab(self.unit_tab, "⚔️ Đội Hình")
        self.tabs.addTab(self.comps_tab, "📊 MetaTFT")
        
        left_layout.addWidget(self.tabs)
        bottom_row.addWidget(left_workspace, stretch=3)
        
        # Right Console
        self.console_panel = QWidget()
        self.console_panel.setObjectName("panelContainer")
        self.console_panel.setFixedWidth(280) # Slightly wider for 16:9
        console_layout = QVBoxLayout(self.console_panel)
        console_title = QLabel("Activity Console")
        console_title.setStyleSheet("font-size: 14pt; font-weight: bold; color: white;")
        console_subtitle = QLabel("Theo dõi log và trạng thái auto buy theo thời gian thực.")
        console_subtitle.setStyleSheet("color: #94a3b8; font-size: 9pt;")
        console_subtitle.setWordWrap(True)
        console_layout.addWidget(console_title)
        console_layout.addWidget(console_subtitle)
        
        self.console = ConsoleWidget()
        console_layout.addWidget(self.console, stretch=1)
        bottom_row.addWidget(self.console_panel)
        
        main_layout.addLayout(bottom_row, stretch=1)

        # Apply settings
        hk = self.settings.get('hotkeys', {})
        self.wassup_tab.set_hotkeys(hk.get('hold', 'space'), hk.get('toggle', 'f2'))

    def _set_activity_banner(self, active=False):
        if active:
            self.banner.setObjectName("activityBannerActive")
            self.banner.style().unpolish(self.banner)
            self.banner.style().polish(self.banner)
            self.banner_title.setText("Đang hoạt động")
            self.banner_desc.setText("Reroll & Buy theo tốc độ đã chọn.")
        else:
            self.banner.setObjectName("activityBannerInactive")
            self.banner.style().unpolish(self.banner)
            self.banner.style().polish(self.banner)
            self.banner_title.setText("Đang dừng")
            self.banner_desc.setText("Chọn chế độ chạy và dùng hotkey để bắt đầu auto buy.")

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def update_selected_banner(self):
        self._clear_layout(self.selected_content_layout)
        # Re-add stretches for centering after clear
        self.selected_content_layout.addStretch()
        
        count = len(self.selected_champions)
        self.selected_lbl.setText(f"Tướng đã chọn ({count})")
        
        for name, state in self.selected_champions.items():
            icon_path = self.unit_tab._resolve_champion_image_path(name)
            preview = SelectedHeroPreview(name, state, icon_path)
            preview.remove_requested.connect(self.on_remove_selected_champion)
            
            # Insert before the last stretch
            self.selected_content_layout.insertWidget(self.selected_content_layout.count() - 1, preview)
            
        self.selected_content_layout.addStretch()

    def setup_connections(self):
        self.unit_tab.championStateChanged.connect(self.on_champion_state_changed)
        self.unit_tab.championRemoved.connect(self.on_remove_selected_champion)
        self.unit_tab.selectionCleared.connect(self.on_selection_cleared)
        self.comps_tab.import_requested.connect(self.on_import_comp_requested)
        
        self.wassup_tab.hold_hk_combo.currentIndexChanged.connect(self.on_hotkey_changed)
        self.wassup_tab.toggle_hk_combo.currentIndexChanged.connect(self.on_hotkey_changed)

    def setup_detection(self):
        # 1. Build FastDetector (needs champions_data + template_dir)
        resources_path  = get_resources_path()
        template_dir    = resources_path / 'champions' / self.current_season
        self.detector   = FastDetector(
            champions_data = {},           # will be synced when user selects champs
            template_dir   = str(template_dir),
        )

        # 2. Build DetectionThread wrapping the detector
        self.detection_thread = DetectionThread(self.detector)
        self.detection_thread.gold_changed.connect(self.on_gold_changed)
        self.detection_thread.detection_result.connect(self.on_detection_result)
        self.detection_thread.error_occurred.connect(self.on_detection_error)
        self.detection_thread.champion_clicked.connect(
            lambda name: self.console.log(f'✅ Đã mua: {name}', 'success'))

        # 3. Hotkey Listener (single instance, both hold + toggle)
        hk = self.settings.get('hotkeys', {})
        hold_key   = hk.get('hold',   'space')
        toggle_key = hk.get('toggle', 'f2')

        self.hotkey_listener = HotkeyListener()
        self.hotkey_listener.set_hotkeys(hold_key, toggle_key)
        self.hotkey_listener.toggle_pressed.connect(self.toggle_detection)
        self.hotkey_listener.hold_pressed.connect(self._on_hold_start)
        self.hotkey_listener.hold_released.connect(self._on_hold_end)
        self.hotkey_listener.start_listening()

        self.console.log('Hệ thống AutoTFT đã sẵn sàng.', 'success')

    def _on_hold_start(self):
        """Hold key pressed – activate detection while held."""
        if not self.is_running:
            self._hold_was_started = True
            self.start_detection()

    def _on_hold_end(self):
        """Hold key released – stop if it was hold-activated."""
        if getattr(self, '_hold_was_started', False):
            self._hold_was_started = False
            self.stop_detection()

    def on_champion_state_changed(self, name, state):
        self.selected_champions[name] = state
        state_text = "3x" if state == 1 else "Vô cực"
        self.console.log(f"Đã chọn: {name} ({state_text})", "info")
        self.update_selected_banner()
        self.sync_detector_champions()

    def on_remove_selected_champion(self, name):
        if name in self.selected_champions:
            del self.selected_champions[name]
            self.console.log(f"Đã bỏ: {name}", "warning")
            self.update_selected_banner()
            self.sync_detector_champions()
            # Also update UnitTab if it has the card
            if name in self.unit_tab.checkboxes:
                self.unit_tab.checkboxes[name].set_state(0)

    def on_selection_cleared(self):
        self.selected_champions.clear()
        self.console.log("Đã đặt lại toàn bộ danh sách tướng.", "warning")
        self.update_selected_banner()
        self.sync_detector_champions()

    def on_import_comp_requested(self, champions, state):
        self.selected_champions.clear()
        for name in champions:
            self.selected_champions[name] = state
            
        # Update checkboxes in unit tab
        for name, cb in self.unit_tab.checkboxes.items():
            if name in self.selected_champions:
                cb.set_state(state)
            else:
                cb.set_state(0)
                
        mode_text = "3x" if state == 1 else "Vô cực"
        self.console.log(f"Đã import {len(champions)} tướng từ MetaTFT ({mode_text}).", "success")
        self.update_selected_banner()
        self.sync_detector_champions()
        self.tabs.setCurrentWidget(self.unit_tab)

    def sync_detector_champions(self):
        """Push current selected_champions dict to DetectionThread."""
        if hasattr(self, 'detection_thread'):
            self.detection_thread.set_selected_champions(dict(self.selected_champions))
        # Also update the FastDetector's champions_data for template preloading
        if hasattr(self, 'detector'):
            self.detector.champions_data = {k: {} for k in self.selected_champions}
            self.detector._preload_templates()

    def on_gold_changed(self, gold):
        pass # Optional UI tracking

    def on_detection_result(self, result):
        if result:
            self.console.log(f"Đã mua: {result}", "info")

    def on_detection_error(self, err):
        self.console.log(f"Lỗi nhận diện: {err}", "error")

    def toggle_detection(self):
        if not self.is_running:
            self.start_detection()
        else:
            self.stop_detection()

    def start_detection(self):
        if not self.selected_champions:
            self.console.log('Vui lòng chọn tướng trước khi bắt đầu!', 'warning')
            return

        # Mode: index 0 = Bật/Tắt, index 1 = Giữ (these are activation modes, not function modes)
        # Function mode comes from wassup_tab.function_combo
        func_idx = self.wassup_tab.function_combo.currentIndex() if hasattr(self.wassup_tab, 'function_combo') else 0
        function_mode = 'Buy & Reroll' if func_idx == 1 else 'Only Buy'

        eco_idx    = self.wassup_tab.eco_combo.currentIndex() if hasattr(self.wassup_tab, 'eco_combo') else 0
        buy_sleep  = self.wassup_tab.get_buy_sleep() if hasattr(self.wassup_tab, 'get_buy_sleep') else 0.01
        reroll_cd  = self.wassup_tab.get_reroll_cooldown() if hasattr(self.wassup_tab, 'get_reroll_cooldown') else 0.25
        threshold  = self.wassup_tab.get_threshold() if hasattr(self.wassup_tab, 'get_threshold') else 0.65

        self.detection_thread.set_function_mode(function_mode)
        self.detection_thread.set_economy_mode(eco_idx == 1)
        self.detection_thread.set_buy_sleep(buy_sleep)
        self.detection_thread.set_reroll_cooldown(reroll_cd)
        self.detection_thread.set_threshold(threshold)
        self.detection_thread.set_selected_champions(dict(self.selected_champions))
        self.detection_thread.set_active(True)
        if not self.detection_thread.isRunning():
            self.detection_thread.start()
        self.is_running = True
        self._set_activity_banner(True)
        self.console.log('Bắt đầu Auto Buy.', 'success')

    def stop_detection(self):
        self.detection_thread.stop()
        self.is_running = False
        self._set_activity_banner(False)
        self.console.log("Đã dừng Auto Buy.", "info")

    def on_hotkey_changed(self):
        hold_str   = self.wassup_tab.get_hold_hotkey()   if hasattr(self.wassup_tab, 'get_hold_hotkey')   else 'space'
        toggle_str = self.wassup_tab.get_toggle_hotkey() if hasattr(self.wassup_tab, 'get_toggle_hotkey') else 'f2'

        self.settings['hotkeys'] = {'hold': hold_str, 'toggle': toggle_str}
        self.save_app_settings()
        self.console.log(f'Đã cập nhật hotkey: Hold={hold_str}, Toggle={toggle_str}', 'info')

        if hasattr(self, 'hotkey_listener'):
            self.hotkey_listener.stop_listening()
            self.hotkey_listener.set_hotkeys(hold_str, toggle_str)
            self.hotkey_listener.start_listening()

    def closeEvent(self, event):
        if hasattr(self, 'detection_thread'):
            self.detection_thread.stop()
        if hasattr(self, 'hotkey_listener'):
            self.hotkey_listener.stop_listening()
        super().closeEvent(event)
