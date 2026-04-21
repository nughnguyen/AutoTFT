import time
from typing import List, Dict, Tuple
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import logging

class MetaScraper:
    """
    Scraper to fetch Team comps from MetaTFT and parse Hex coordinates.
    """
    def __init__(self, headless: bool = True):
        self.logger = logging.getLogger("MetaScraper")
        self.headless = headless
        self.options = Options()
        if self.headless:
            self.options.add_argument('--headless')
        self.options.add_argument('--disable-gpu')
        self.options.add_argument('--no-sandbox')
        self.options.add_argument('--window-size=1920,1080')
        self.options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)')
        self.options.add_argument('--log-level=3')
        self.options.add_experimental_option('excludeSwitches', ['enable-logging'])

    def fetch_comp(self, url: str) -> List[Dict]:
        """
        Khởi chạy web browser ẩn, lấy dữ liệu HTML và bóc tách cấu trúc đội hình.
        Returns: Danh sách các tướng gồm Tên, Trang bị và Tọa độ hiển thị.
        """
        self.logger.info(f"Đang cào dữ liệu từ {url}")
        
        driver = webdriver.Chrome(options=self.options)
        try:
            driver.get(url)
            # Chờ JS load (MetaTFT thường mất vài giây để render React/Vue)
            time.sleep(3)
            page_source = driver.page_source
        finally:
            driver.quit()

        soup = BeautifulSoup(page_source, 'html.parser')
        comps = []
        
        # NOTE: Các class name (vd: .Unit, .Items) sẽ phụ thuộc vào DOM thực tế của MetaTFT.
        # Ở đây là pseudocode đại diện cho việc bóc tách. Thay thế các DOM selector theo thực tế.
        unit_elements = soup.select('.CompositionUnit') 
        for unit_el in unit_elements:
            try:
                name_el = unit_el.select_one('.UnitName')
                name = name_el.text.strip() if name_el else "Unknown"

                # Giả định hex_coord được lưu trong thuộc tính data-hex hoặc xác định theo lưới DOM
                row_val = int(unit_el.get('data-row', 0))
                col_val = int(unit_el.get('data-col', 0))

                items = [item.text.strip() for item in unit_el.select('.Item')]
                
                comps.append({
                    'name': name,
                    'items': items,
                    'hex': (row_val, col_val)  # row: 1-4, col: 1-7
                })
            except Exception as e:
                self.logger.error(f"Lỗi khi block dữ liệu tướng: {e}")
                
        return comps

    @staticmethod
    def map_hex_to_screen(row: int, col: int, resolution: Tuple[int, int] = (1920, 1080)) -> Tuple[int, int]:
        """
        Chuyển đổi vị trí ô cờ (Hex) trên MetaTFT thành toạ độ Pixel (x, y) trên màn hình in-game (mặc định 1920x1080).
        Hệ toạ độ giả định (Góc trên cùng bên trái của Board Ingame).
        
        Hàng (row) thường chạy từ 1-4 (hoặc 0-3 theo index). Cột (col) chạy từ 1-7.
        Vì góc nhìn Isometric rẽ quạt, các hàng lẻ/chẵn sẽ bị lệch (offset) nhau 1 nửa chiều rộng Hex.
        """
        base_width, base_height = 1920, 1080
        
        # THÔNG SỐ TÙY CHỈNH THEO GAME THỰC TẾ (Cần đo đạc chính xác tọa độ góc Board in-game)
        # Giả sử điểm bắt đầu (Hex hàng 0, cột 0) ở tọa độ: x=500, y=400 (đối với res 1080p)
        BOARD_START_X = 520
        BOARD_START_Y = 460
        
        # Khoảng cách giữa các Hex (Tính bằng pixel trên 1920x1080)
        HEX_WIDTH = 120
        HEX_HEIGHT = 80
        
        # Scale theo độ phân giải màn hình của User
        scale_x = resolution[0] / base_width
        scale_y = resolution[1] / base_height

        # Chuyển row, col sang 0-index
        r_index = row - 1
        c_index = col - 1

        # Logic Isometric tính toán X, Y
        # Hàng chẵn sẽ thụt lùi so với Hàng lẻ do các ô xếp so le nhau (Zigzag)
        is_odd_row = (r_index % 2 != 0)
        
        x = BOARD_START_X + (c_index * HEX_WIDTH)
        # Bù đắp so le (Offset chéo)
        if is_odd_row:
            x += int(HEX_WIDTH / 2)
            
        y = BOARD_START_Y + (r_index * HEX_HEIGHT)

        # Trả về tọa độ màn hình thực tế sau khi tính Tỉ Lệ (Scale)
        return (int(x * scale_x), int(y * scale_y))

# --- Example Usage ---
# scraper = MetaScraper()
# comps = scraper.fetch_comp('https://www.metatft.com/comps')
# for c in comps:
#    x, y = MetaScraper.map_hex_to_screen(c['hex'][0], c['hex'][1])
#    print(f"Bấm để đặt {c['name']} tại: ({x}, {y})")
