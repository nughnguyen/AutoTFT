import cv2
import numpy as np
import easyocr
import time
import logging
from typing import Dict, List, Tuple

class VisionManager:
    """
    Advanced Computer Vision module using OpenCV and EasyOCR for text and template matching.
    """
    def __init__(self, languages: List[str] = ['en'], gpu: bool = True):
        self.logger = logging.getLogger("VisionManager")
        self.logger.info("Khởi tạo EasyOCR (Sẽ tốn chút thời gian lần đầu...)")
        # Initialize EasyOCR reader
        self.reader = easyocr.Reader(languages, gpu=gpu)
        self.last_ocr_time = 0
        self.ocr_delay = 1.5  # Chỉ OCR 1.5 giây một lần để tiết kiệm CPU/GPU.

    def preprocess_image_for_ocr(self, img_bgr: np.ndarray) -> np.ndarray:
        """
        Xử lý ảnh để tối ưu OCR (Thresholding, loại bỏ bóng mờ).
        """
        # Chuyển xám (Grayscale)
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        
        # TFT UI thường có chữ trắng viền/bóng đen. Rescale kích thước ảnh lên dể Text rõ nét hơn.
        scale_percent = 200 # Tăng 200% kích thước ảnh cắt
        width = int(gray.shape[1] * scale_percent / 100)
        height = int(gray.shape[0] * scale_percent / 100)
        resized = cv2.resize(gray, (width, height), interpolation=cv2.INTER_CUBIC)

        # Sử dụng Adaptive Threshold thay cho Simple Threshold để lấy nét chữ ở vùng nền sáng/tối khác biệt
        thresh = cv2.adaptiveThreshold(
            resized, 255, 
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY_INV, 11, 2
        )
        
        # Có thể dùng Dilation nhẹ nối nét đứt (Tùy chọn)
        # kernel = np.ones((2,2), np.uint8)
        # thresh = cv2.dilate(thresh, kernel, iterations=1)
        
        return thresh

    def detect_shop_champions(self, screenshot: np.ndarray, templates: Dict[str, np.ndarray], threshold_val: float = 0.8) -> List[Tuple[str, Tuple[int, int]]]:
        """
        Nhận diện 5 ô tướng trong Shop bằng Template Matching.
        Trả về danh sách [(Tên tướng, Tọa độ X-Y trên màn hình)].
        """
        detected = []
        gray_screen = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
        
        # Lưu ý: OpenCV matchTemplate hoạt động tốt nhất nếu resize screenshot/template trùng khớp scale in-game
        for champ_name, template in templates.items():
            gray_template = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
            
            # Khớp mẫu
            res = cv2.matchTemplate(gray_screen, gray_template, cv2.TM_CCOEFF_NORMED)
            loc = np.where(res >= threshold_val)
            
            for pt in zip(*loc[::-1]):
                # Tránh trùng lặp kết quả (nhận diện nhiều điểm sáng liên tiếp trên cùng 1 ảnh)
                # Sẽ kiểm tra xem pt hiện tại có nằm gần các pt đã lưu trong detected không.
                duplicate = False
                for existing_champ, existing_pt in detected:
                    if abs(pt[0] - existing_pt[0]) < 50 and abs(pt[1] - existing_pt[1]) < 50:
                        duplicate = True
                        break
                
                if not duplicate:
                    # Lấy tọa độ trung tâm thay vì góc trên cùng bên trái
                    center_x = pt[0] + int(template.shape[1] / 2)
                    center_y = pt[1] + int(template.shape[0] / 2)
                    detected.append((champ_name, (center_x, center_y)))

        return detected

    def read_game_status(self, screenshot: np.ndarray, regions: Dict[str, Tuple[int, int, int, int]]) -> Dict[str, int]:
        """
        Đọc Vàng, Level, và HP bằng EasyOCR trên khung hình quy định.
        regions: Dạng dictionary chứa ROI (Region of Interest) với value là (X_min, Y_min, width, height)
        """
        current_time = time.time()
        # Throttling chống Spam CPU. Trả về None nếu gọi quá nhanh
        if current_time - self.last_ocr_time < self.ocr_delay:
            return {}

        self.last_ocr_time = current_time
        status = {"gold": 0, "level": 0, "hp": 0}

        for key, (x, y, w, h) in regions.items():
            # Cắt ảnh theo vùng định trước (Lưu ý: Numpy array là [y:y+h, x:x+w])
            roi = screenshot[y:y+h, x:x+w]
            processed_roi = self.preprocess_image_for_ocr(roi)
            
            # EasyOCR cho ra Tuple (Dãy box, chữ text, độ tin cậy)
            results = self.reader.readtext(processed_roi, allowlist='0123456789')
            
            for (bbox, text, prob) in results:
                try:
                    num = int(text)
                    status[key] = num
                    # Chỉ lấy kết quả uy tín nhất trên dòng đầu
                    break
                except ValueError:
                    continue

        return status

    def evaluate_action(self, current_gold: int, current_lvl: int, meta_priority_list: List[str], shop_champs: List[Tuple[str, Tuple[int, int]]]) -> str:
        """
        Logic cốt lõi đánh giá hành động mua.
        """
        # Nếu đang thừa vàng (Eco 50) và Level chưa đạt đỉnh, ưu tiên Up Level hoặc Roll giữ Eco
        # Tùy biến chiến thuật (Fast 8, Slow roll level 7, v.v...) ở đây
        if current_gold > 50 and current_lvl < 9:
            self.logger.info("Đủ 50 Vàng và chưa lên 9 -> Có thể Up Lvl hoặc Roll!")
            return "UP_LEVEL_OR_ROLL"

        # Nếu thấy tướng trong priority list ở Shop, mua luôn
        for champ, pos in shop_champs:
            if champ in meta_priority_list:
                self.logger.info(f"Bắt được {champ} trong shop! MUA NGAY.")
                return f"BUY_{champ}"
                
        return "WAIT"
