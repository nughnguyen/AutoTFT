"""
Tab Comps - MetaTFT browser with team-code import.
"""
from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
from src.team_code import TeamCodeDecoder

class ExternalAwarePage(QWebEnginePage):
    """Open popup windows in the default browser."""
    def createWindow(self, _window_type):
        page = QWebEnginePage(self.profile(), self)
        page.urlChanged.connect(self._open_popup_url)
        return page

    def _open_popup_url(self, url):
        QDesktopServices.openUrl(url)

class CompsTab(QWidget):
    import_requested = Signal(list, int) # list of champions, state (1=3x, 2=Unlimited)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.decoder = TeamCodeDecoder()
        self.setup_ui()
        self.load_home()

    def setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(10)
        
        # Tools layout Row 1
        tools_layout = QHBoxLayout()
        self.title_lbl = QLabel("Best TFT Meta Comps & Builds")
        self.title_lbl.setStyleSheet("font-size: 16pt; font-weight: bold; color: white;")
        
        self.back_btn = QPushButton("←")
        self.back_btn.setFixedSize(50, 40)
        self.back_btn.clicked.connect(self.go_back)
        
        self.fwd_btn = QPushButton("→")
        self.fwd_btn.setFixedSize(50, 40)
        self.fwd_btn.clicked.connect(self.go_fwd)
        
        self.reload_btn = QPushButton("Tải lại")
        self.reload_btn.setObjectName("blueBtn")
        self.reload_btn.clicked.connect(self.load_home)
        
        self.browser_btn = QPushButton("Mở ngoài")
        self.browser_btn.setObjectName("primaryBtn")
        self.browser_btn.clicked.connect(self.open_in_browser)
        
        tools_layout.addWidget(self.title_lbl, stretch=1)
        tools_layout.addWidget(self.back_btn)
        tools_layout.addWidget(self.fwd_btn)
        tools_layout.addWidget(self.reload_btn)
        tools_layout.addWidget(self.browser_btn)
        self.layout.addLayout(tools_layout)
        
        # Import panel Row 2
        import_layout = QHBoxLayout()
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("Dán team code từ MetaTFT, ví dụ ...TFTSet17")
        self.code_input.setFixedHeight(40)
        
        self.paste_btn = QPushButton("Dán")
        self.paste_btn.setObjectName("blueBtn")
        self.paste_btn.clicked.connect(self.paste_from_clipboard)
        
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["3x", "Unlimited"])
        self.mode_combo.setFixedSize(90, 40)
        
        self.import_btn = QPushButton("Import")
        self.import_btn.setObjectName("primaryBtn")
        self.import_btn.clicked.connect(self.import_team_code)
        
        import_layout.addWidget(self.code_input, stretch=1)
        import_layout.addWidget(self.paste_btn)
        import_layout.addWidget(self.mode_combo)
        import_layout.addWidget(self.import_btn)
        self.layout.addLayout(import_layout)
        
        self.status_lbl = QLabel("Mở MetaTFT để copy team code, rồi dán vào đây để import chính xác.")
        self.status_lbl.setStyleSheet("color: #cbd5e1; font-weight: bold; background-color: #0b1120; border-radius: 8px; border: 1px solid #1c2b42;")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setContentsMargins(10, 10, 10, 10)
        self.layout.addWidget(self.status_lbl)
        
        # WebEngine
        self.browser = QWebEngineView()
        self.browser.setPage(ExternalAwarePage(self.browser.page().profile(), self.browser))
        
        settings = self.browser.settings()
        settings.setAttribute(QWebEngineSettings.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.JavascriptCanAccessClipboard, True)
        
        self.browser.loadStarted.connect(self.on_load_started)
        self.browser.loadFinished.connect(self.on_load_finished)
        self.browser.urlChanged.connect(self.on_url_changed)
        self.browser.titleChanged.connect(self.on_title_changed)
        self.browser.page().featurePermissionRequested.connect(self.on_feature_permission_requested)
        self.layout.addWidget(self.browser, stretch=1)

    def go_back(self):
        self.browser.back()
        
    def go_fwd(self):
        self.browser.forward()

    def load_home(self):
        self.browser.load(QUrl("https://www.metatft.com/comps"))

    def on_load_started(self):
        self.status_lbl.setText("Đang tải MetaTFT. Hãy copy team code của comp bạn muốn rồi dán vào ô import.")

    def on_load_finished(self, ok):
        if ok:
            self.status_lbl.setText("Đã tải MetaTFT. Copy team code từ comp và dùng Import Team Code để tự chọn tướng.")
        else:
            self.status_lbl.setText("Không tải được MetaTFT trong app. Hãy thử Reload hoặc Open Browser.")

    def on_title_changed(self, title):
        if title:
            self.title_lbl.setText(title)
        else:
            self.title_lbl.setText("MetaTFT Comps")

    def on_url_changed(self, url):
        self.update_nav_buttons()

    def update_nav_buttons(self):
        pass

    def open_in_browser(self):
        QDesktopServices.openUrl(self.browser.url())

    def on_feature_permission_requested(self, url, feature):
        self.browser.page().setFeaturePermission(url, feature, QWebEnginePage.PermissionGrantedByUser)

    def paste_from_clipboard(self):
        clipboard = QGuiApplication.clipboard()
        text = clipboard.text()
        if not text:
            self.status_lbl.setText("Clipboard đang trống. Hãy copy team code trước.")
            return
        self.code_input.setText(text)
        self.status_lbl.setText("Đã dán team code từ clipboard. Bạn có thể bấm Import Team Code ngay.")

    def import_team_code(self):
        code = self.code_input.text()
        if not code:
            self.status_lbl.setText("Hãy dán team code trước khi import.")
            return
        try:
            result = self.decoder.decode(code)
            champions = result.get('champions', [])
            mode_text = self.mode_combo.currentText()
            state = 1 if mode_text == "3x" else 2
            
            self.status_lbl.setText(f"Đã giải mã {len(champions)} tướng từ team code. Import mode: {mode_text}.")
            self.import_requested.emit(champions, state)
        except Exception as e:
            self.status_lbl.setText(f"Preview: team code chưa giải mã được. Lỗi: {str(e)}")
