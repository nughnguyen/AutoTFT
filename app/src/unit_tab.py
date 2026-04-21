"""
Tab Unit - Champion selection and filtering
"""
import json
import os
import sys
import unicodedata
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtWidgets import (QComboBox, QGridLayout, QGroupBox, QHBoxLayout,
                               QLabel, QLineEdit, QListView, QPushButton, 
                               QScrollArea, QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)
from .checkbox import ThreeStateCheckBox

def get_base_path():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS).parent
    return Path(__file__).parent.parent

def get_data_path():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS) / 'data'
    return get_base_path() / 'data'
    
def get_resources_path():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS) / 'resources'
    return get_base_path() / 'resources'

from PySide6.QtWidgets import (QGraphicsDropShadowEffect, QFrame, QWidget, QVBoxLayout, 
                               QHBoxLayout, QLabel, QGridLayout)
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QPixmap, QColor

class ChampionCard(QFrame):
    """
    100% exact redesign of the champion card.
    Includes glowing borders, traits overlay, state badge, and name-cost bar.
    """
    clicked = Signal(str, int)  # name, new_state
    
    def __init__(self, name, display_name, cost, traits, icon_path, parent=None):
        super().__init__(parent)
        self.name = name
        self.display_name = display_name
        self.cost = cost
        self.traits = traits or []
        self.state = 0 # 0:off, 1:x3, 2:inf
        
        self.setObjectName("championCard")
        self.setFixedSize(140, 190)
        self.setCursor(Qt.PointingHandCursor)
        self._build_ui(icon_path)
        self.update_appearance()

    def _build_ui(self, icon_path):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(6)
        
        # 1. Main Portrait Area (Container for overlays)
        self.portrait_area = QFrame()
        self.portrait_area.setFixedSize(128, 100)
        self.portrait_area.setObjectName("portraitArea")
        
        # Portrait Image
        self.portrait_lbl = QLabel(self.portrait_area)
        self.portrait_lbl.setFixedSize(128, 100)
        self.portrait_lbl.setScaledContents(True)
        if icon_path:
            self.portrait_lbl.setPixmap(QPixmap(icon_path))
        self.portrait_lbl.setStyleSheet("border-radius: 10px; background-color: #0f172a;")
        
        # --- OVERLAYS ---
        
        # State Badge Overlay (Top-Right)
        self.state_badge = QLabel(self.portrait_area)
        self.state_badge.setFixedSize(28, 28)
        self.state_badge.setAlignment(Qt.AlignCenter)
        self.state_badge.setStyleSheet("background: rgba(0,0,0,0.8); color: white; font-weight: bold; font-size: 10pt; border-radius: 14px; border: 1px solid #475569;")
        self.state_badge.hide()
        self._position_badge()
        
        # Bottom Name Bar Overlay
        self.bottom_bar = QFrame(self.portrait_area)
        self.bottom_bar.setFixedSize(128, 24)
        self.bottom_bar.move(0, 76)
        # Cost color mapping
        cost_colors = {1: "#94a3b8", 2: "#10b981", 3: "#3b82f6", 4: "#a855f7", 5: "#f59e0b"}
        bar_color = cost_colors.get(self.cost, "#1e293b")
        self.bottom_bar.setStyleSheet(f"background: {bar_color}; border-bottom-left-radius: 10px; border-bottom-right-radius: 10px;")
        
        bar_layout = QHBoxLayout(self.bottom_bar)
        bar_layout.setContentsMargins(6, 0, 6, 0)
        
        self.bar_name = QLabel(self.display_name)
        self.bar_name.setStyleSheet("color: white; font-weight: bold; font-size: 8pt;")
        bar_layout.addWidget(self.bar_name)
        
        bar_layout.addStretch()
        
        self.bar_cost = QLabel(f"⬢{self.cost}") # Hexagon-like character for gold icon
        self.bar_cost.setStyleSheet("color: #fbbf24; font-weight: bold; font-size: 8pt;")
        bar_layout.addWidget(self.bar_cost)
        
        main_layout.addWidget(self.portrait_area)
        
        # 2. Labels Below Card
        self.cost_lbl = QLabel()
        self.cost_lbl.setAlignment(Qt.AlignCenter)
        self.cost_lbl.setText(f"{self.cost} vàng")
        main_layout.addWidget(self.cost_lbl)
        
        self.traits_lbl = QLabel(", ".join(self.traits))
        self.traits_lbl.setAlignment(Qt.AlignCenter)
        self.traits_lbl.setStyleSheet("color: #94a3b8; font-size: 8pt; font-weight: 500;")
        self.traits_lbl.setWordWrap(True)
        main_layout.addWidget(self.traits_lbl)
        
        self.name_lbl = QLabel(self.display_name)
        self.name_lbl.setAlignment(Qt.AlignCenter)
        self.name_lbl.setStyleSheet("color: white; font-weight: bold; font-size: 11pt;")
        main_layout.addWidget(self.name_lbl)
        
        # Glow Effect
        self.glow = QGraphicsDropShadowEffect()
        self.glow.setBlurRadius(15)
        self.glow.setOffset(0)
        self.setGraphicsEffect(self.glow)
        self.glow.setEnabled(False)

    def _position_badge(self):
        self.state_badge.move(95, 5)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.state = (self.state + 1) % 3
            self.update_appearance()
            self.clicked.emit(self.name, self.state)
        super().mousePressEvent(event)

    def set_state(self, state):
        self.state = int(state)
        self.update_appearance()

    def update_appearance(self):
        # Glow and label colors based on selection
        glow_colors = {
            1: QColor("#3b82f6"), # Blue for x3
            2: QColor("#f97316")  # Orange for Inf
        }
        text_colors = {
            1: "#3b82f6",
            2: "#f97316"
        }
        
        if self.state == 0:
            self.glow.setEnabled(False)
            self.setStyleSheet("QFrame#championCard { border: 2px solid #1c2b42; border-radius: 14px; background: #0e1623; }")
            self.cost_lbl.setStyleSheet("color: #38bdf8; font-weight: bold; font-size: 10pt;")
            self.portrait_lbl.setGraphicsEffect(None) # Could dim image
            self.state_badge.hide()
        else:
            color = glow_colors[self.state]
            self.glow.setColor(color)
            self.glow.setEnabled(True)
            self.setStyleSheet(f"QFrame#championCard {{ border: 3px solid {text_colors[self.state]}; border-radius: 14px; background: #1a2333; }}")
            self.cost_lbl.setStyleSheet(f"color: {text_colors[self.state]}; font-weight: bold; font-size: 10pt;")
            
            self.state_badge.setText("3" if self.state == 1 else "∞")
            self.state_badge.show()

class UnitTab(QWidget):
    championStateChanged = Signal(str, int) # name, state
    championRemoved = Signal(str)
    selectionCleared = Signal()
    
    def __init__(self, current_season="season17", parent=None):
        super().__init__(parent)
        self.current_season = current_season
        self.champions_data = {}
        self.checkboxes = {}
        self.setup_ui()
        self.load_champions_data()
        self._reload_for_season()

    def setup_ui(self):
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(20)
        
        # LEFT PANEL (Filters)
        left_panel = QWidget()
        left_panel.setFixedWidth(280)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # Row 1 combos
        row1 = QHBoxLayout()
        grp_mua = QGroupBox("Chọn Mùa")
        lo1 = QVBoxLayout(grp_mua)
        self.season_combo = QComboBox()
        self.season_combo.addItems(["Season 17", "Season 16", "Season 4.5"])
        self.season_combo.currentIndexChanged.connect(self._on_season_changed)
        lo1.addWidget(self.season_combo)
        
        grp_toc = QGroupBox("Chọn Tộc")
        lo2 = QVBoxLayout(grp_toc)
        self.origins_combo = QComboBox()
        self.origins_combo.addItem("Chưa chọn")
        self.origins_combo.currentIndexChanged.connect(self._filter_champions)
        lo2.addWidget(self.origins_combo)
        
        row1.addWidget(grp_mua)
        row1.addWidget(grp_toc)
        left_layout.addLayout(row1)
        
        # Row 2 combos
        row2 = QHBoxLayout()
        grp_he = QGroupBox("Chọn Hệ")
        lo3 = QVBoxLayout(grp_he)
        self.traits_combo = QComboBox()
        self.traits_combo.addItem("Chưa chọn")
        self.traits_combo.currentIndexChanged.connect(self._filter_champions)
        lo3.addWidget(self.traits_combo)
        
        grp_gia = QGroupBox("Chọn Giá")
        lo4 = QVBoxLayout(grp_gia)
        self.cost_combo = QComboBox()
        self.cost_combo.addItem("Chưa chọn")
        self.cost_combo.addItems([f"{i} vàng" for i in range(1, 6)])
        self.cost_combo.currentIndexChanged.connect(self._filter_champions)
        lo4.addWidget(self.cost_combo)
        
        row2.addWidget(grp_he)
        row2.addWidget(grp_gia)
        left_layout.addLayout(row2)
        
        # Search
        grp_search = QGroupBox("Tìm Kiếm")
        lo_search = QVBoxLayout(grp_search)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tìm kiếm tên tướng, tộc, hệ, giá...")
        self.search_input.textChanged.connect(self._filter_champions)
        lo_search.addWidget(self.search_input)
        left_layout.addWidget(grp_search)
        
        # Reset Button
        self.reset_btn = QPushButton("Đặt Lại")
        self.reset_btn.setObjectName("primaryBtn")
        self.reset_btn.clicked.connect(self.reset_all)
        left_layout.addWidget(self.reset_btn)
        left_layout.addSpacing(20)
        
        # Logo below
        logo_path = get_resources_path() / "Logo" / "gumballzlogo.png"
        if logo_path.exists():
            logo_lbl = QLabel()
            logo_lbl.setPixmap(QPixmap(str(logo_path)).scaled(180, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            logo_lbl.setAlignment(Qt.AlignCenter)
            left_layout.addWidget(logo_lbl)
            
        left_layout.addStretch()
        self.layout.addWidget(left_panel)
        
        # RIGHT PANEL (Cards)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        title_lbl = QLabel("Danh Sách Tướng")
        title_lbl.setStyleSheet("font-size: 16pt; font-weight: bold; color: white;")
        right_layout.addWidget(title_lbl)
        
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(14)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        
        self.scroll.setWidget(self.grid_widget)
        right_layout.addWidget(self.scroll, stretch=1)
        
        self.layout.addWidget(right_panel, stretch=1)

    def _on_season_changed(self):
        text = self.season_combo.currentText()
        if "17" in text: self.current_season = "season17"
        elif "16" in text: self.current_season = "season16"
        elif "4.5" in text: self.current_season = "season4.5"
        
        self.load_champions_data()
        self._reload_for_season()


    def _season_to_data_filename(self, season):
        if season == "season17":
            return "champions_data_season17.json"
        elif season == "Season 16" or season == "season16":
            return "champions_data.json" # Match research
        elif season == "season4.5":
            return "champions_data_season4_5.json"
        return "champions_data.json"

    def _season_image_dirs(self, season):
        if season in ["season16", "season17", "season4.5"]:
            return [f"Logo/{season}", f"champions/{season}", "Logo"]
        return ["Logo", "champions"]

    def _resolve_champion_image_path(self, name, custom_filename=None):
        res_path = get_resources_path()
        dirs = self._season_image_dirs(self.current_season)
        
        # Try custom filename from JSON first
        if custom_filename:
            for d in dirs:
                test_path = res_path / d / custom_filename
                if test_path.exists():
                    return str(test_path)
                    
        # Fallback to existing search logic
        for d in dirs:
            test_path = res_path / d / f"{name}.png"
            if test_path.exists():
                return str(test_path)
            # Try lowercase without spaces/apostrophes
            clean_name = name.lower().replace("'", "").replace(" ", "")
            test_path2 = res_path / d / f"{clean_name}.png"
            if test_path2.exists():
                return str(test_path2)
        return ""

    def load_champions_data(self):
        filename = self._season_to_data_filename(self.current_season)
        path = get_data_path() / filename
        if not path.exists():
            print(f"Warning: {filename} not found")
            return
            
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.champions_data = data.get('champions', [])

    def _reload_for_season(self):
        self._clear_layout()
        self.checkboxes.clear()
        
        # Populate combos
        origins = set()
        traits = set()
        for name, c in self.champions_data.items():
            for o in c.get('origins', []): origins.add(o)
            for t in c.get('classes', []): traits.add(t)
            
        self.origins_combo.clear()
        self.origins_combo.addItem("Chưa chọn")
        self.origins_combo.addItems(sorted(origins))
        
        self.traits_combo.clear()
        self.traits_combo.addItem("Chưa chọn")
        self.traits_combo.addItems(sorted(traits))

        row, col = 0, 0
        cols = 4 # Changed to 4 columns as requested
        for name, c in self.champions_data.items():
            display_name = c.get('display_name', name)
            cost = c.get('cost', 1)
            traits = c.get('origins', []) + c.get('classes', [])
            icon_path = self._resolve_champion_image_path(name, c.get('filename'))
            
            card = ChampionCard(name, display_name, cost, traits, icon_path)
            card.clicked.connect(self._on_card_clicked)
            self.checkboxes[name] = card # Reuse dict name for compatibility
            
            self.grid_layout.addWidget(card, row, col)
            col += 1
            if col >= cols:
                col = 0
                row += 1

    def _clear_layout(self):
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def _on_card_clicked(self, name, state):
        if state == 0:
            self.championRemoved.emit(name)
        else:
            self.championStateChanged.emit(name, state)

    def _filter_champions(self):
        # Basic filtering logic
        search_text = self.search_input.text().lower()
        cost_idx = self.cost_combo.currentIndex()
        origin_text = self.origins_combo.currentText()
        trait_text = self.traits_combo.currentText()
        
        for i in range(self.grid_layout.count()):
            widget = self.grid_layout.itemAt(i).widget()
            if not widget: continue
            
            # Find the card to get the name
            card = widget if isinstance(widget, ChampionCard) else widget.findChild(ChampionCard)
            if not card: continue
            name = card.name
            
            # Find champ data
            cdata = self.champions_data.get(name)
            if not cdata: continue
            
            show = True
            if search_text and search_text not in name.lower() and search_text not in cdata.get('display_name', '').lower():
                show = False
            if cost_idx > 0 and cdata.get('cost') != cost_idx:
                show = False
            if origin_text != "Chưa chọn" and origin_text not in cdata.get('origins', []):
                show = False
            if trait_text != "Chưa chọn" and trait_text not in cdata.get('classes', []):
                show = False
                
            widget.setVisible(show)

    def reset_all(self):
        for cb in self.checkboxes.values():
            cb.set_state(0)
        self.selectionCleared.emit()
