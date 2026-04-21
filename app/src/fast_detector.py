# Source Generated with Decompyle++
# File: fast_detector.pyc (Python 3.12)

'''
Fast Detector - Ultra-fast champion detection and clicking
Optimized for < 100ms total round time
'''
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any
import mss
import ctypes
from ctypes import wintypes
import time
from concurrent.futures import ThreadPoolExecutor
import pytesseract
import re
from pynput.keyboard import Key, Controller
import os
import sys
import unicodedata
from PIL import ImageGrab

class Win32Clicker:
    '''Siêu tốc độ - Sử dụng Win32 API trực tiếp qua ctypes (Tương đương C++)'''
    
    def __init__(self):
        self.user32 = ctypes.windll.user32

    
    def click_at(self, x: int, y: int):
        import win32api
        orig_pos = win32api.GetCursorPos()
        win32api.SetCursorPos((int(x), int(y)))
        for _ in range(3):
            (cx, cy) = win32api.GetCursorPos()
            if cx == int(x) and cy == int(y):
                break
            time.sleep(0.001)
            win32api.SetCursorPos((int(x), int(y)))
        time.sleep(0.002)              # bytecode: 0.002
        self.user32.mouse_event(2, 0, 0, 0, 0)   # MOUSEEVENTF_LEFTDOWN
        time.sleep(0.001)
        self.user32.mouse_event(4, 0, 0, 0, 0)   # MOUSEEVENTF_LEFTUP
        time.sleep(0.003)
        win32api.SetCursorPos(orig_pos)
        print(f"DEBUG: Instant Click at ({x}, {y})")

    def reroll(self):
        # From bytecode: keybd_event(0, scancode=0x20, KEYEVENTF_SCANCODE=8, 0)
        # Scancode 0x20 = 'D' key scancode  (NOT vkCode 0x44)
        self.user32.keybd_event(0, 32, 8, 0)    # D keydown via scancode
        time.sleep(0.05)
        self.user32.keybd_event(0, 32, 10, 0)   # D keyup via scancode (8|2=10)
        print("DEBUG: ScanCode Reroll (D)")

    def deploy_at(self, x, y):
        import win32api
        orig_pos = win32api.GetCursorPos()
        win32api.SetCursorPos((int(x), int(y)))
        time.sleep(0.02)
        self.user32.keybd_event(0x57, 0, 0, 0) # 'W' key down
        time.sleep(0.05)
        self.user32.keybd_event(0x57, 0, 2, 0) # 'W' key up
        time.sleep(0.02)
        win32api.SetCursorPos(orig_pos)
        print(f"DEBUG: Deployed unit at ({x}, {y}) using 'W'")

    
    def right_click_at(self = None, x = None, y = None):
        import win32api
        orig_pos = win32api.GetCursorPos()
        win32api.SetCursorPos((x, y))
        self.user32.mouse_event(8, 0, 0, 0, 0)
        time.sleep(0.01)
        self.user32.mouse_event(16, 0, 0, 0, 0)
        win32api.SetCursorPos(orig_pos)



class FastDetector:
    '''Slot-based ultra-fast detector'''
    BASE_RESOLUTION = (1920, 1080)
    MIN_RESOLUTION = (1024, 576)
    SHOP_SLOTS_ROI = {
        (1920, 1080): [
            (481, 929, 680, 1070),
            (680, 929, 879, 1070),
            (879, 929, 1078, 1070),
            (1078, 929, 1277, 1070),
            (1277, 929, 1476, 1070)] }
    GOLD_ROI = {
        (1920, 1080): (950, 885, 1010, 910) }

    BENCH_ROI_CENTERS = {
        (1920, 1080): [
            (430, 780), (530, 780), (630, 780), (730, 780), (830, 780),
            (930, 780), (1030, 780), (1130, 780), (1230, 780)
        ]
    }
    
    def __init__(self, champions_data=None, template_dir=None):
        self.champions_data = champions_data
        self.template_dir = template_dir
        self.template_search_dirs = []
        self.templates_cache = { }
        self.clicker = Win32Clicker()
        self.screen_res = (self.clicker.user32.GetSystemMetrics(0), self.clicker.user32.GetSystemMetrics(1))
        self.capture_origin = (0, 0)
        self.game_window_rect = None
        self.res = self.screen_res
        self._refresh_capture_context(force = True)
        self.done_template = None
        self.done_threshold = 0.75
        self._configure_tesseract()
        self._preload_templates()
        self._load_done_template()
        self.pending_purchases = { }
        self._confirmed_purchases = []

    
    def _get_resources_path(self):
        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            return Path(getattr(sys, '_MEIPASS')) / 'resources'
        return Path(__file__).resolve().parent.parent / 'resources'

    
    def _get_template_search_dirs(self):
        candidates = []
        if self.template_dir:
            candidates.append(Path(self.template_dir))
        season_dir_name = ''
        season_dir_name = Path(self.template_dir).name
        resources_path = self._get_resources_path()
        if season_dir_name:
            candidates.append(resources_path / 'champions' / season_dir_name)
            candidates.append(resources_path / 'Logo' / season_dir_name)
        deduped = []
        seen = set()
        for path in candidates:
            normalized = str(path.resolve()) if path.exists() else str(path)
            if normalized in seen:
                continue
            seen.add(normalized)
            deduped.append(path)
        return deduped

    
    def _resolve_template_path(self, filename):
        for base_dir in self.template_search_dirs:
            candidate = base_dir / filename
            if candidate.exists():
                return candidate
        return None

    
    def _get_window_client_rect(self, hwnd):
        import win32gui
        (left, top, right, bottom) = win32gui.GetClientRect(hwnd)
        (origin_left, origin_top) = win32gui.ClientToScreen(hwnd, (left, top))
        (end_right, end_bottom) = win32gui.ClientToScreen(hwnd, (right, bottom))
        if end_right > origin_left and end_bottom > origin_top:
            return (origin_left, origin_top, end_right, end_bottom)

    
    def _find_game_window_rect(self):
        """Enumerate all windows and find the League/TFT game window."""
        try:
            import win32gui
            keywords = ('league of legends', 'teamfight tactics')
            candidates = []
            foreground = win32gui.GetForegroundWindow()

            def _maybe_add(hwnd):
                if not win32gui.IsWindowVisible(hwnd):
                    return
                title = (win32gui.GetWindowText(hwnd) or '').strip()
                lowered = title.lower()
                if not any(keyword in lowered for keyword in keywords):
                    return
                rect = self._get_window_client_rect(hwnd)
                if not rect:
                    return
                left, top, right, bottom = rect
                width  = right - left
                height = bottom - top
                if width < 1200 or height < 700:
                    return
                priority = 0 if hwnd == foreground else 1
                area     = width * height
                candidates.append((priority, -area, rect, title))

            _maybe_add(foreground)
            win32gui.EnumWindows(lambda hwnd, _: _maybe_add(hwnd), None)

            if not candidates:
                return None
            candidates.sort()
            return candidates[0][2]
        except Exception:
            return None

    
    def _refresh_capture_context(self, force: bool = False) -> bool:
        previous_res    = getattr(self, 'res', None)
        previous_origin = getattr(self, 'capture_origin', (0, 0))

        rect = self._find_game_window_rect()
        if rect:
            left, top, right, bottom = rect
            new_origin = (int(left), int(top))
            new_res    = (max(1, int(right - left)), max(1, int(bottom - top)))
        else:
            new_origin = (0, 0)
            new_res    = self.screen_res

        # bytecode: changed = force OR (new_res != prev_res) OR (new_origin != prev_origin)
        changed = force or (new_res != previous_res) or (new_origin != previous_origin)

        self.game_window_rect = rect
        self.capture_origin   = new_origin
        self.res              = new_res

        if changed:
            print(f'DEBUG: Capture context updated - origin={self.capture_origin}, res={self.res}, game_window={self.game_window_rect}')
        return changed

    
    def _load_done_template(self):
        try:
            path = self._get_resources_path() / 'Logo' / 'done.png'
            if not path.exists():
                self.done_template = None
                return
            img = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if img is None:
                self.done_template = None
                return
            ui_scale, _, _ = self._ui_scale_and_offsets()
            if self.res != self.BASE_RESOLUTION:
                img = cv2.resize(img, None, fx=ui_scale, fy=ui_scale)
            self.done_template = img
        except Exception:
            self.done_template = None

    
    def _configure_tesseract(self):
        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            base = Path(getattr(sys, '_MEIPASS'))
        else:
            base = Path(__file__).resolve().parent.parent
        tesseract_dir = base / 'resources' / 'tesseract'
        tesseract_exe = tesseract_dir / 'tesseract.exe'
        tessdata_dir = tesseract_dir / 'tessdata'
        if tesseract_exe.exists():
            pytesseract.pytesseract.tesseract_cmd = str(tesseract_exe)
            if tessdata_dir.exists():
                os.environ['TESSDATA_PREFIX'] = str(tessdata_dir)
            return None
        candidates = [
            Path(os.environ.get('ProgramFiles', 'C:\\Program Files')) / 'Tesseract-OCR' / 'tesseract.exe',
            Path(os.environ.get('ProgramFiles(x86)', 'C:\\Program Files (x86)')) / 'Tesseract-OCR' / 'tesseract.exe',
            Path('C:\\Program Files\\Tesseract-OCR\\tesseract.exe'),
            Path('C:\\Program Files (x86)\\Tesseract-OCR\\tesseract.exe')]
        for exe_path in candidates:
            if not exe_path.exists():
                continue
            pytesseract.pytesseract.tesseract_cmd = str(exe_path)
            data_dir = exe_path.parent / 'tessdata'
            if data_dir.exists():
                os.environ['TESSDATA_PREFIX'] = str(data_dir)
            candidates
            return None
        return None

    
    def is_current_resolution_supported(self):
        (w, h) = self.res
        if w >= self.MIN_RESOLUTION[0]:
            w >= self.MIN_RESOLUTION[0]
        return h >= self.MIN_RESOLUTION[1]

    
    def pop_confirmed_purchases(self):
        confirmed = self._confirmed_purchases
        self._confirmed_purchases = []
        return confirmed

    
    def _load_single_template(self, name):
        ui_scale, _, _ = self._ui_scale_and_offsets()
        filename = f"{name}.png"
        path = self._resolve_template_path(filename)
        if not path:
            clean_name = name.lower().replace("'", "").replace(" ", "")
            path = self._resolve_template_path(f"{clean_name}.png")
            
        if path:
            img = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if img is not None:
                if ui_scale != 1.0:
                    h, w = img.shape[:2]
                    img = cv2.resize(img, (int(w * ui_scale), int(h * ui_scale)), interpolation=cv2.INTER_AREA)
                self.templates_cache[name] = img
                return img
        return None
    def _preload_templates(self):
        """From bytecode: iterates champions_data.items() not just keys."""
        scale_x  = self.res[0] / self.BASE_RESOLUTION[0]
        scale_y  = self.res[1] / self.BASE_RESOLUTION[1]
        ui_scale = min(scale_x, scale_y)

        self.template_search_dirs = self._get_template_search_dirs()
        self.templates_cache      = {}

        if not self.champions_data:
            return

        loaded_count  = 0
        missing_count = 0

        # bytecode shows: for key, data in self.champions_data.items()
        items = self.champions_data.items() if isinstance(self.champions_data, dict) else [(n, {}) for n in self.champions_data]
        for key, data in items:
            # Each champion dict has a 'filename' field in the original
            filename = data.get('filename') if isinstance(data, dict) else None
            if not filename:
                filename = f'{key}.png'
            path = self._resolve_template_path(filename)
            if path is None:
                clean_name = key.lower().replace("'", "").replace(" ", "")
                path = self._resolve_template_path(f'{clean_name}.png')
            if path is None:
                missing_count += 1
                continue
            img = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if img is None:
                continue
            if self.res != self.BASE_RESOLUTION:
                img = cv2.resize(img, None, fx=ui_scale, fy=ui_scale)
            self.templates_cache[key] = img
            loaded_count += 1

        print(f'DEBUG: Template preload complete - loaded={loaded_count}, missing={missing_count}, search_dirs={[str(p) for p in self.template_search_dirs]}')

    
    def _ui_scale_and_offsets(self):
        scale_x = self.res[0] / self.BASE_RESOLUTION[0]
        scale_y = self.res[1] / self.BASE_RESOLUTION[1]
        ui_scale = min(scale_x, scale_y)
        offset_x = self.capture_origin[0] + (self.res[0] - self.BASE_RESOLUTION[0] * ui_scale) / 2
        offset_y = self.capture_origin[1] + (self.res[1] - self.BASE_RESOLUTION[1] * ui_scale) / 2
        return (ui_scale, offset_x, offset_y)

    
    def _scale_rect(self, rect):
        (ui_scale, offset_x, offset_y) = self._ui_scale_and_offsets()
        (l, t, r, b) = rect
        return (int(round(l * ui_scale + offset_x)), int(round(t * ui_scale + offset_y)), int(round(r * ui_scale + offset_x)), int(round(b * ui_scale + offset_y)))

    
    def _looks_black_capture(self, image) -> bool:
        """True when the captured image is nearly all black (game minimised etc.)."""
        if image is None or image.size == 0:
            return True
        mean_val = float(np.mean(image))
        std_val  = float(np.std(image))
        # bytecode: mean < 4 AND std < 4
        return mean_val < 4 and std_val < 4

    
    def _grab_region_bgr(self, monitor):
        try:
            with mss.mss() as sct:
                screenshot = sct.grab(monitor)
                return cv2.cvtColor(np.array(screenshot), cv2.COLOR_BGRA2BGR)
        except Exception as e:
            print(f"ERROR: Grab failed: {e}")
            return None

    
    def _match_template_score(self, slot_img, template):
        if slot_img is None or template is None:
            return 0.0
        
        # Ensure template is not larger than slot_img
        th, tw = template.shape[:2]
        sh, sw = slot_img.shape[:2]
        if th > sh or tw > sw:
            # Resize template down if it's too big (shouldn't happen with proper scaling)
            template = cv2.resize(template, (min(tw, sw), min(th, sh)), interpolation=cv2.INTER_AREA)
            
        res = cv2.matchTemplate(slot_img, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, _ = cv2.minMaxLoc(res)
        return max_val

    def _normalize_name_text(self, text: str) -> str:
        if not text:
            return ''
        normalized = unicodedata.normalize('NFD', str(text))
        normalized = ''.join(ch for ch in normalized if unicodedata.category(ch) != 'Mn')
        normalized = normalized.lower().replace("'", '').replace('\u2019', '')
        return ''.join(ch if ch.isalnum() else ' ' for ch in normalized).strip()

    def _ocr_name_matches(self, normalized_ocr: str, normalized_name: str) -> bool:
        if not normalized_ocr or not normalized_name:
            return False
        if normalized_ocr == normalized_name:
            return True
        # Partial substring match
        return normalized_name in normalized_ocr or normalized_ocr in normalized_name

    def _is_ambiguous_match(self, best_score: float, second_score: float, min_margin: float) -> bool:
        if best_score < 0 or second_score < 0:
            return False
        return best_score - second_score < min_margin

    def _ocr_slot_name(self, slot_img) -> str:
        try:
            h, w = slot_img.shape[:2]
            name_crop = slot_img[
                int(h * 0.6): max(int(h * 0.9), int(h * 0.6) + 1),
                :max(int(w * 0.78), 1)
            ]
            if name_crop.size == 0:
                return ''
            enlarged = cv2.resize(name_crop, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            gray     = cv2.cvtColor(enlarged, cv2.COLOR_BGR2GRAY)
            thresh   = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
            config   = "--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz '&-"
            text     = pytesseract.image_to_string(thresh, config=config)
            return str(text).strip()
        except Exception:
            return ''


    
    def _get_shop_slots(self):
        slots = self.SHOP_SLOTS_ROI.get(self.res)
        if slots:
            return slots
        
        # Fallback and scale from BASE_RESOLUTION
        base_slots = self.SHOP_SLOTS_ROI.get(self.BASE_RESOLUTION)
        if not base_slots:
            return None
            
        scaled_slots = []
        for rect in base_slots:
            scaled_slots.append(self._scale_rect(rect))
        return scaled_slots

    
    def _get_gold_roi(self):
        roi = self.GOLD_ROI.get(self.res)
        if roi:
            return roi
        base_roi = self.GOLD_ROI.get(self.BASE_RESOLUTION)
        if not base_roi:
            return None
        return self._scale_rect(base_roi)

    
    def capture_shop_screenshot(self):
        if self._refresh_capture_context():
            self._preload_templates()
            self._load_done_template()
        slots = self._get_shop_slots()
        if not slots:
            print(f'''DEBUG: No ROI for resolution {self.res}''')
            return (None, None)
        top = slots[0][1]
        left = slots[0][0]
        bottom = slots[-1][3]
        right = slots[-1][2]
        monitor = {
            'top': top,
            'left': left,
            'width': right - left,
            'height': bottom - top }
        screenshot = self._grab_region_bgr(monitor)
        return (screenshot, slots)

    
    def _extract_slot_image(self, screenshot, slot_rect, origin_left, origin_top):
        (s_left, s_top, s_right, s_bottom) = slot_rect
        rel_left = max(0, s_left - origin_left)
        rel_top = max(0, s_top - origin_top)
        rel_right = min(screenshot.shape[1], s_right - origin_left)
        rel_bottom = min(screenshot.shape[0], s_bottom - origin_top)
        return screenshot[rel_top:rel_bottom, rel_left:rel_right]

    
    def debug_save_detection_image(self, screenshot, slots, diagnostic_info=None):
        """Save a debug image with ROI boxes drawn for verification"""
        debug_dir = Path(__file__).resolve().parent.parent / "debug"
        debug_dir.mkdir(exist_ok=True)
        
        canvas = screenshot.copy()
        origin_left = slots[0][0]
        origin_top = slots[0][1]
        
        for i, rect in enumerate(slots):
            # Convert global rect to local screenshot coords
            s_left = rect[0] - origin_left
            s_top = rect[1] - origin_top
            s_right = rect[2] - origin_left
            s_bottom = rect[3] - origin_top
            
            # Draw box
            cv2.rectangle(canvas, (s_left, s_top), (s_right, s_bottom), (0, 255, 0), 2)
            cv2.putText(canvas, f"Slot {i}", (s_left, s_top - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            
            if diagnostic_info and i < len(diagnostic_info):
                info = diagnostic_info[i]
                cv2.putText(canvas, f"{info['name']}: {info['score']:.2f}", (s_left, s_bottom + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)

        filename = debug_dir / f"detection_{int(time.time())}.png"
        cv2.imwrite(str(filename), canvas)
        print(f"DEBUG: Saved diagnostic image to {filename}")
        return filename

    
    def get_current_gold(self) -> int:
        '''Read current gold using OCR (Scale 3, OTSU Threshold)'''
        if self._refresh_capture_context():
            self._preload_templates()
            self._load_done_template()
        roi = self._get_gold_roi()
        if not roi:
            return 999
        left, top, right, bottom = roi
        monitor = {'top': top, 'left': left, 'width': right - left, 'height': bottom - top}
        img = self._grab_region_bgr(monitor)
        if img is None:
            return 999
        try:
            enlarged = cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            gray     = cv2.cvtColor(enlarged, cv2.COLOR_BGR2GRAY)
            thresh   = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
            config   = '--psm 7 -c tessedit_char_whitelist=0123456789'
            text     = pytesseract.image_to_string(thresh, config=config).strip()
            return int(text) if text.isdigit() else 999
        except Exception:
            return 999

    
    def is_slot_desaturated(self, slot_img):
        '''Check if a shop slot is desaturated (grayscale) due to insufficient gold'''
        (h, w) = slot_img.shape[:2]
        artwork_crop = slot_img[int(h * 0.2):int(h * 0.6), int(w * 0.2):int(w * 0.8)]
        hsv = cv2.cvtColor(artwork_crop, cv2.COLOR_BGR2HSV)
        s_channel = hsv[:, :, 1]
        p95_s = np.percentile(s_channel, 95)
        is_gray = p95_s < 45
        print(f'''DEBUG: Slot Saturation P95: {p95_s:.2f}, IsGray: {is_gray}''')
        return is_gray

    
    def _is_slot_grayed_out(self = None, slot_img = None):
        return self.is_slot_desaturated(slot_img)

    
    def deploy_champions(self):
        """Hover over bench slots and press 'W' to move units to board"""
        centers = self.BENCH_ROI_CENTERS.get(self.res)
        if not centers:
            # Scale from base
            (ui_scale, offset_x, offset_y) = self._ui_scale_and_offsets()
            base_centers = self.BENCH_ROI_CENTERS.get(self.BASE_RESOLUTION)
            centers = [(int(x * ui_scale + offset_x), int(y * ui_scale + offset_y)) for x, y in base_centers]
        
        for x, y in centers:
            self.deploy_at(x, y)
            time.sleep(0.05)

    def scan_and_buy(
        self,
        selected_champions: dict,
        threshold: float = 0.65,
        buy_speed: float  = 0.01,
    ):
        """Scan all 5 shop slots and buy matching champions.

        Returns (buy_count, has_pending) where:
          buy_count   = number of successful clicks this cycle
          has_pending = True when champions are still wanted but not all bought
        """
        if not selected_champions:
            return 0, False

        if self._refresh_capture_context():
            self._preload_templates()
            self._load_done_template()

        screenshot, slots = self.capture_shop_screenshot()
        if screenshot is None or slots is None:
            return 0, False

        origin_left = slots[0][0]
        origin_top  = slots[0][1]

        buy_count   = 0
        has_pending = False   # True when there are still wanted champions not bought

        for i, slot_rect in enumerate(slots):
            slot_img = self._extract_slot_image(screenshot, slot_rect, origin_left, origin_top)
            if slot_img is None or slot_img.size == 0:
                continue

            # Skip grayed-out (can't afford) slots
            if self._is_slot_grayed_out(slot_img):
                continue

            best_match = None
            best_score = -1.0

            for champ_key in selected_champions:
                template = self.templates_cache.get(champ_key)
                if template is None:
                    template = self._load_single_template(champ_key)
                if template is None:
                    continue

                score = self._match_template_score(slot_img, template)
                if score > best_score:
                    best_score = score
                    best_match = champ_key

            if best_match and best_score >= threshold:
                center_x = (slot_rect[0] + slot_rect[2]) // 2
                center_y = (slot_rect[1] + slot_rect[3]) // 2
                print(f"DEBUG: Buying '{best_match}' in Slot {i} (Score: {best_score:.2f})")
                self.clicker.click_at(center_x, center_y)
                self._confirmed_purchases.append(best_match)
                buy_count += 1
                time.sleep(buy_speed)
            elif best_match and best_score >= threshold * 0.85:
                # Close but below threshold – mark as pending so reroll is deferred
                has_pending = True

        return buy_count, has_pending

    # Legacy wrapper kept for backward compatibility
    def detect_and_click(self, champions=None, threshold=0.75, function_mode='both',
                         buy_sleep=0.05, reroll_cooldown=0.3, economy=False, auto_deploy=True):
        """Legacy interface – delegates to scan_and_buy."""
        champs_dict = champions if isinstance(champions, dict) else {c: 1 for c in (champions or [])}
        buy_count, _ = self.scan_and_buy(champs_dict, threshold, buy_speed=buy_sleep)
        return self.pop_confirmed_purchases()


