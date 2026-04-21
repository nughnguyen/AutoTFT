"""
Detection Thread - Manages the fast detection loop
"""
import time
from PySide6.QtCore import QThread, Signal
from src.fast_detector import FastDetector


class DetectionThread(QThread):
    """Thread for running the fast detection loop without blocking UI"""
    
    detection_result = Signal(list)
    error_occurred   = Signal(str)
    status_changed   = Signal(str)
    champion_clicked = Signal(str)
    gold_changed     = Signal(int)

    def __init__(self, detector: FastDetector, season: str = 'season17'):
        super().__init__()
        self.detector                = detector
        self.selected_champions: dict = {}
        self.threshold: float        = 0.65
        self.is_active: bool         = False
        self.running: bool           = True
        self.buy_and_reroll: bool    = False
        self.economy_mode: bool      = False
        self.function_mode: str      = 'Only Buy'
        self.last_gold: int          = -1
        self.reroll_cooldown_until: float = 0
        self.reroll_cooldown_seconds: float = 0.25
        self.buy_sleep_seconds: float = 0.01
        self._next_reroll_due_perf: float = 0
        self._cycle_started: bool    = False

    # ------------------------------------------------------------------ #
    # Setters                                                              #
    # ------------------------------------------------------------------ #
    def set_active(self, active: bool):
        self.is_active = active

    def set_selected_champions(self, champions: dict):
        """Accept either list[str] or dict[str, int] (name -> state)."""
        if isinstance(champions, dict):
            self.selected_champions = champions
        else:
            # Legacy: convert list to dict with default state 1
            self.selected_champions = {c: 1 for c in champions}

    def set_threshold(self, threshold: float):
        self.threshold = threshold

    def set_reroll_cooldown(self, seconds: float):
        self.reroll_cooldown_seconds = max(0, float(seconds))

    def set_buy_sleep(self, seconds: float):
        self.buy_sleep_seconds = max(0, float(seconds))

    def set_function_mode(self, mode: str):
        print(f'DEBUG: Setting function mode to: {mode}')
        self.function_mode = mode
        self.buy_and_reroll = 'Buy & Reroll' in mode
        print(f'DEBUG: buy_and_reroll flag is now: {self.buy_and_reroll}')
        if not self.buy_and_reroll:
            self._next_reroll_due_perf = 0
            self._cycle_started = False

    def set_economy_mode(self, economy: bool):
        self.economy_mode = economy

    def set_auto_deploy(self, enabled: bool):
        """Enable/disable auto-deploy of purchased champions to board."""
        self.auto_deploy = enabled

    def stop(self):
        self.running = False
        self.wait()

    # ------------------------------------------------------------------ #
    # Internal helpers                                                     #
    # ------------------------------------------------------------------ #
    def _try_reroll(self, now: float, now_perf: float):
        """Execute one reroll and schedule next cooldown."""
        if self.economy_mode:
            gold = self.detector.get_current_gold()
            if gold != self.last_gold:
                self.gold_changed.emit(gold)
                self.last_gold = gold
            if gold <= 56:
                return False   # Not enough gold to reroll safely
        
        self.detector.clicker.reroll()
        self.reroll_cooldown_until   = now      + self.reroll_cooldown_seconds
        self._next_reroll_due_perf   = now_perf + self.reroll_cooldown_seconds
        return True

    # ------------------------------------------------------------------ #
    # Main loop                                                            #
    # ------------------------------------------------------------------ #
    def run(self):
        """Main detection loop."""
        while self.running:
            try:
                if not self.is_active or not self.selected_champions:
                    # Idle – reset reroll state and sleep briefly
                    self._next_reroll_due_perf = 0
                    self._cycle_started = False
                    time.sleep(0.1)
                    if not self.running:
                        return
                    continue

                # ---- BUY phase ----------------------------------------
                buy_count, has_pending = self.detector.scan_and_buy(
                    self.selected_champions,
                    self.threshold,
                    buy_speed=self.buy_sleep_seconds,
                )

                # Emit confirmed purchases
                confirmed = self.detector.pop_confirmed_purchases()
                for champ_key in confirmed:
                    self.champion_clicked.emit(champ_key)

                # ---- REROLL phase (only when mode includes reroll) -----
                if self.buy_and_reroll:
                    now      = time.time()
                    now_perf = time.perf_counter()

                    if not self._cycle_started:
                        # First cycle – initialise the schedule
                        if self._next_reroll_due_perf <= 0:
                            self._next_reroll_due_perf = now_perf + self.reroll_cooldown_seconds

                        remaining = self._next_reroll_due_perf - now_perf
                        if remaining > 0:
                            time.sleep(remaining)
                            now_perf = time.perf_counter()
                            now      = time.time()

                        can_reroll = True
                        if self.economy_mode:
                            gold = self.detector.get_current_gold()
                            if gold != self.last_gold:
                                self.gold_changed.emit(gold)
                                self.last_gold = gold
                            if gold <= 56:
                                can_reroll = False

                        if can_reroll:
                            self.detector.clicker.reroll()
                            self.reroll_cooldown_until   = now      + self.reroll_cooldown_seconds
                            self._next_reroll_due_perf   = now_perf + self.reroll_cooldown_seconds
                            self._cycle_started = True
                        else:
                            self._next_reroll_due_perf = 0

                    else:
                        # Subsequent cycles
                        if self._next_reroll_due_perf <= 0:
                            self._next_reroll_due_perf = now_perf + self.reroll_cooldown_seconds

                        should_reroll = False
                        if not has_pending and buy_count == 0:
                            if confirmed:
                                should_reroll = True
                            elif now >= self.reroll_cooldown_until:
                                should_reroll = True

                        if should_reroll:
                            remaining = self._next_reroll_due_perf - now_perf
                            if remaining > 0:
                                time.sleep(remaining)
                                now_perf = time.perf_counter()
                                now      = time.time()

                            can_reroll = True
                            if self.economy_mode:
                                gold = self.detector.get_current_gold()
                                if gold != self.last_gold:
                                    self.gold_changed.emit(gold)
                                    self.last_gold = gold
                                if gold <= 56:
                                    can_reroll = False

                            if can_reroll:
                                print('DEBUG: Triggering Reroll (D) - All purchases confirmed and cooldown passed.')
                                self.detector.clicker.reroll()
                                self.reroll_cooldown_until   = now      + self.reroll_cooldown_seconds
                                self._next_reroll_due_perf   = now_perf + self.reroll_cooldown_seconds

                time.sleep(self.buy_sleep_seconds)

            except Exception as e:
                self.error_occurred.emit(f'Lỗi detection: {str(e)}')
                time.sleep(1)
