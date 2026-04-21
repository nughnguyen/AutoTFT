import logging
from typing import Tuple, Optional
from src.human_input import HumanInput
from src.meta_scraper import MetaScraper # Dùng để gọi lấy tọa độ

class GameController:
    """
    Quản lý bàn cờ 28 ô Hex, hàng chờ (Bench) và logic kéo thả Tướng thông minh.
    """
    def __init__(self, resolution: Tuple[int, int] = (1920, 1080)):
        self.logger = logging.getLogger("GameController")
        self.resolution = resolution
        
        # Board State Tracking (4 hàng, 7 cột)
        # Giá trị None = Trống. Nếu có tướng, lưu String tên Tướng hoặc Dict thuộc tính
        self.board_state = [[None for _ in range(7)] for _ in range(4)]
        
        # Bench State Tracking (Hàng chờ dưới cùng có 9 ô)
        self.bench_state = [None for _ in range(9)]
        
        # Tọa độ Y của hàng chờ thường cố định ở đuôi màn hình.
        # Ở độ phân giải 1080p, hàng chờ nằm ở khoảng Y=800.
        self.bench_y = int(800 * (resolution[1] / 1080.0))
        self.bench_start_x = int(450 * (resolution[0] / 1920.0))
        self.bench_spacing = int(115 * (resolution[0] / 1920.0))

    def _get_bench_coords(self, slot_index: int) -> Tuple[int, int]:
        """
        Lấy tọa độ chính xác của 1 trong 9 ô ở hàng chờ. (Index 0->8)
        """
        x = self.bench_start_x + (slot_index * self.bench_spacing)
        return (x, self.bench_y)

    def get_empty_bench_slot(self) -> Optional[int]:
        """Tìm ô trống gần nhất trên hàng chờ"""
        for i, val in enumerate(self.bench_state):
            if val is None:
                return i
        return None

    def deploy_champion(self, champ_name: str, bench_idx: int, target_hex: Tuple[int, int]) -> bool:
        """
        Logic Kéo thả tướng từ Hàng Chờ lên Bàn Cờ theo Metadata cấu hình.
        Target Hex = (row 1-4, col 1-7).
        """
        row, col = target_hex
        r_idx, c_idx = row - 1, col - 1

        source_coords = self._get_bench_coords(bench_idx)
        target_coords = MetaScraper.map_hex_to_screen(row, col, self.resolution)

        # Xử lý xung đột cơ sở: Ô đích đã có Unit khác
        target_occupant = self.board_state[r_idx][c_idx]

        if target_occupant is not None:
            self.logger.warning(f"Ô ({row}, {col}) đã bị chiếm bởi {target_occupant}. Thực hiện hành động hoán vị (Swap).")
            # Logic Swamp: Khi ta dùng HumanInput gắp 1 tướng mới đè lên tướng cũ, 
            # game sẽ tự động Swap (tướng cũ sẽ văng về hàng chờ chỗ vị trí bench_idx vừa bị bỏ trống).
            # Do đó chúng ta chỉ việc giả lập hành động gắp bỏ vào là xong, chỉ cần cập nhật State.
            
            # Cập nhật state (Tướng cũ về Bench, Tướng mới lên Bàn)
            self.bench_state[bench_idx] = target_occupant
            self.board_state[r_idx][c_idx] = champ_name
        else:
            self.logger.info(f"Đưa {champ_name} lên ô trống ({row}, {col}).")
            self.bench_state[bench_idx] = None
            self.board_state[r_idx][c_idx] = champ_name

        # Thực thi tương tác chuột (Không bị anti-cheat quét)
        HumanInput.drag_and_drop(source_coords, target_coords)
        return True

    def reposition_on_board(self, source_hex: Tuple[int, int], target_hex: Tuple[int, int]) -> None:
        """
        Logic đổi chỗ tướng A và tướng B ngay trên bàn cờ.
        """
        s_r, s_c = source_hex[0] - 1, source_hex[1] - 1
        t_r, t_c = target_hex[0] - 1, target_hex[1] - 1

        occupant_A = self.board_state[s_r][s_c]
        occupant_B = self.board_state[t_r][t_c]
        
        s_coords = MetaScraper.map_hex_to_screen(source_hex[0], source_hex[1], self.resolution)
        t_coords = MetaScraper.map_hex_to_screen(target_hex[0], target_hex[1], self.resolution)

        self.logger.info(f"Thay đổi vị trí trên bàn cờ: {occupant_A} <-> {occupant_B}")
        HumanInput.drag_and_drop(s_coords, t_coords)

        # Cập nhật danh sách lưu trữ
        self.board_state[t_r][t_c] = occupant_A
        self.board_state[s_r][s_c] = occupant_B
