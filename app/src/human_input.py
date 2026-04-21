import time
import random
import math
import pydirectinput
from typing import Tuple, List

# Cấu hình Pydirectinput (Bắt buộc cho các Game sử dụng DirectX/Riot Vanguard)
pydirectinput.FAILSAFE = True
pydirectinput.PAUSE = 0.05

class HumanInput:
    """
    Simulates human-like mouse movements to avoid Anti-Cheat detection.
    Uses Bezier curves and dynamic speed mapping.
    """

    @staticmethod
    def _cubic_bezier(p0: Tuple[int, int], p1: Tuple[int, int], p2: Tuple[int, int], p3: Tuple[int, int], t: float) -> Tuple[int, int]:
        """
        Toán học nội suy đường cong Bezier bậc 3.
        t: Điểm trên đường cong chạy từ 0 đến 1.
        """
        x = int((1-t)**3 * p0[0] + 3*(1-t)**2 * t * p1[0] + 3*(1-t) * t**2 * p2[0] + t**3 * p3[0])
        y = int((1-t)**3 * p0[1] + 3*(1-t)**2 * t * p1[1] + 3*(1-t) * t**2 * p2[1] + t**3 * p3[1])
        return (x, y)

    @classmethod
    def generate_bezier_points(cls, start: Tuple[int, int], end: Tuple[int, int], steps: int = 50) -> List[Tuple[int, int]]:
        """
        Tạo danh sách các điểm trên đường cong từ Start đến End.
        Độ trượt 2 điểm p1, p2 (control points) được random để tránh quy luật lập lại.
        """
        # Sinh ra 2 điểm bù trừ (Offset) ngẫu nhiên để bóp méo đường thẳng
        x_offset1 = random.randint(-150, 150)
        y_offset1 = random.randint(-150, 150)
        p1 = (start[0] + (end[0] - start[0]) // 3 + x_offset1, start[1] + (end[1] - start[1]) // 3 + y_offset1)

        x_offset2 = random.randint(-150, 150)
        y_offset2 = random.randint(-150, 150)
        p2 = (start[0] + 2*(end[0] - start[0]) // 3 + x_offset2, start[1] + 2*(end[1] - start[1]) // 3 + y_offset2)

        curve_points = []
        for i in range(steps + 1):
            t = i / steps
            curve_points.append(cls._cubic_bezier(start, p1, p2, end, t))
        
        return curve_points

    @classmethod
    def human_move(cls, target_x: int, target_y: int, max_steps: int = 35) -> None:
        """
        Di chuyển chuột đến điểm đích mô phỏng cử động tay người.
        """
        start_pos = pydirectinput.position()
        if not start_pos:
            return
            
        points = cls.generate_bezier_points(start_pos, (target_x, target_y), steps=max_steps)
        
        # Di chuyển theo đường cong với tốc độ biến thiên
        for pt in points:
            pydirectinput.moveTo(pt[0], pt[1])
            # Delay ngẫu nhiên cực nhỏ cho giống độ delay cơ cơ tay người
            time.sleep(random.uniform(0.001, 0.005))
            
        # Delay khi dừng lại định hình chuột (như mắt người khựng lại Focus)
        cls.random_delay(0.05, 0.15)

    @classmethod
    def click(cls, target_x: int = None, target_y: int = None) -> None:
        """
        Click chuột an toàn (Có thể move tới target trước khi click).
        """
        if target_x is not None and target_y is not None:
            cls.human_move(target_x, target_y)
            
        # Bắt buộc down xong rồi up kèm delay ngắn để game nhận diện (TickRate)
        pydirectinput.mouseDown()
        cls.random_delay(0.03, 0.08)
        pydirectinput.mouseUp()
        cls.random_delay(0.1, 0.3)

    @classmethod
    def drag_and_drop(cls, start_pos: Tuple[int, int], end_pos: Tuple[int, int]) -> None:
        """
        Giữ chuột gắp tướng và thả ở vị trí mới.
        """
        # Di chuyển đến tướng cần gắp
        cls.human_move(start_pos[0], start_pos[1])
        cls.random_delay(0.1, 0.2)
        
        # Giữ chuột trái
        pydirectinput.mouseDown()
        cls.random_delay(0.1, 0.2)
        
        # Kéo tới điểm đích
        cls.human_move(end_pos[0], end_pos[1], max_steps=40)
        cls.random_delay(0.1, 0.2)
        
        # Thả tay
        pydirectinput.mouseUp()
        
        # Vuốt chuột tránh che khuất tầm nhìn (Tùy chọn di chuột xuống góc)
        cls.random_delay(0.1, 0.2)

    @staticmethod
    def random_delay(min_s: float, max_s: float) -> None:
        time.sleep(random.uniform(min_s, max_s))
