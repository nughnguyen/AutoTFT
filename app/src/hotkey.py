"""
Hotkey Listener - Handle global hotkeys for detection control using pynput
"""
from PySide6.QtCore import QObject, Signal

try:
    from pynput import keyboard, mouse
    PYNPUT_AVAILABLE = True
except ImportError:
    keyboard = None
    mouse    = None
    PYNPUT_AVAILABLE = False

# ------------------------------------------------------------------ #
# Special-key → pynput Key object mapping                            #
# ------------------------------------------------------------------ #
SPECIAL_KEY_MAP: dict = {
    'space':     keyboard.Key.space     if keyboard else None,
    'tab':       keyboard.Key.tab       if keyboard else None,
    'shift':     keyboard.Key.shift     if keyboard else None,
    'ctrl':      keyboard.Key.ctrl      if keyboard else None,
    'alt':       keyboard.Key.alt       if keyboard else None,
    'esc':       keyboard.Key.esc       if keyboard else None,
    'enter':     keyboard.Key.enter     if keyboard else None,
    'backspace': keyboard.Key.backspace if keyboard else None,
}
# Add F1–F12
for i in range(1, 13):
    SPECIAL_KEY_MAP[f'f{i}'] = (
        getattr(keyboard.Key, f'f{i}', None) if keyboard else None
    )

# ------------------------------------------------------------------ #
# Mouse-button → pynput Button mapping                               #
# ------------------------------------------------------------------ #
MOUSE_BUTTON_MAP: dict = {
    'mouse_left':   mouse.Button.left             if mouse else None,
    'mouse_right':  mouse.Button.right            if mouse else None,
    'mouse_middle': mouse.Button.middle           if mouse else None,
    'mouse_x1':     getattr(mouse.Button, 'x1', None) if mouse else None,
    'mouse_x2':     getattr(mouse.Button, 'x2', None) if mouse else None,
}

# ------------------------------------------------------------------ #
# Combo options shown in the UI                                       #
# ------------------------------------------------------------------ #
HOTKEY_OPTIONS = [
    ('Space', 'space'), ('F1', 'f1'), ('F2', 'f2'), ('F3', 'f3'),
    ('F4', 'f4'), ('F5', 'f5'), ('F6', 'f6'), ('F7', 'f7'),
    ('F8', 'f8'), ('F9', 'f9'), ('F10', 'f10'), ('F11', 'f11'),
    ('F12', 'f12'), ('Tab', 'tab'), ('Shift', 'shift'), ('Ctrl', 'ctrl'),
    ('Alt', 'alt'), ('Esc', 'esc'), ('Enter', 'enter'), ('Backspace', 'backspace'),
]
# Add A-Z
HOTKEY_OPTIONS.extend((char.upper(), char) for char in 'abcdefghijklmnopqrstuvwxyz')
# Add 0-9
HOTKEY_OPTIONS.extend((digit, digit) for digit in '0123456789')
# Add mouse buttons
HOTKEY_OPTIONS.extend([
    ('Mouse Left',   'mouse_left'),
    ('Mouse Right',  'mouse_right'),
    ('Mouse Middle', 'mouse_middle'),
    ('Mouse X1',     'mouse_x1'),
    ('Mouse X2',     'mouse_x2'),
])


def get_available_hotkeys():
    """Return supported hotkey display labels and normalized values."""
    return HOTKEY_OPTIONS


def format_hotkey_name(hotkey_value: str) -> str:
    """Convert normalized hotkey value into a user-facing label."""
    normalized = (hotkey_value or '').strip().lower()
    for label, value in HOTKEY_OPTIONS:
        if value == normalized:
            return label
    # Single character → return uppercase
    if len(normalized) == 1:
        return normalized.upper()
    return normalized


class HotkeyListener(QObject):
    """Global hotkey listener for configurable keyboard and mouse hotkeys using pynput."""

    hold_pressed   = Signal()
    hold_released  = Signal()
    toggle_pressed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.keyboard_listener = None
        self.mouse_listener    = None
        self.is_listening: bool  = False
        self.hold_hotkey: str    = 'space'
        self.toggle_hotkey: str  = 'f2'
        self.hold_active: bool   = False
        self.pressed_inputs: set = set()

    # ------------------------------------------------------------------ #
    # Public API (compatible with old HotkeyListener interface)           #
    # ------------------------------------------------------------------ #
    def set_hotkey(self, toggle: str):
        """Set only the toggle hotkey (legacy interface)."""
        self.set_hotkeys(self.hold_hotkey, toggle)

    def set_hotkeys(self, hold_hotkey: str, toggle_hotkey: str):
        """Update hold/toggle hotkeys at runtime."""
        self.hold_hotkey   = self._normalize_hotkey(hold_hotkey,   'space')
        self.toggle_hotkey = self._normalize_hotkey(toggle_hotkey, 'f2')
        self.hold_active   = False
        self.pressed_inputs.clear()

    def start(self):
        """Start / restart listening (alias for start_listening)."""
        return self.start_listening()

    def start_listening(self) -> bool:
        """Start listening for hotkeys."""
        if not PYNPUT_AVAILABLE:
            print('Warning: pynput not available, hotkeys will not work')
            return False
        if self.is_listening:
            return True
        try:
            self.keyboard_listener = keyboard.Listener(
                on_press=self._on_press, on_release=self._on_release)
            self.mouse_listener = mouse.Listener(on_click=self._on_click)
            self.keyboard_listener.start()
            self.mouse_listener.start()
            self.is_listening = True
            return True
        except Exception as e:
            print(f'Error starting hotkey listener: {e}')
            return False

    def stop(self):
        """Stop listening (alias for stop_listening)."""
        return self.stop_listening()

    def stop_listening(self):
        """Stop listening for hotkeys."""
        if not PYNPUT_AVAILABLE or not self.is_listening:
            return
        try:
            if self.keyboard_listener:
                self.keyboard_listener.stop()
                self.keyboard_listener = None
            if self.mouse_listener:
                self.mouse_listener.stop()
                self.mouse_listener = None
            self.is_listening  = False
            self.hold_active   = False
            self.pressed_inputs.clear()
        except Exception as e:
            print(f'Error stopping hotkey listener: {e}')

    # ------------------------------------------------------------------ #
    # pynput callbacks                                                     #
    # ------------------------------------------------------------------ #
    def _on_press(self, key):
        """Handle keyboard press event."""
        try:
            input_id = self._get_keyboard_input_id(key)
            if not input_id:
                return
            if input_id in self.pressed_inputs:
                return
            self.pressed_inputs.add(input_id)
            self._handle_input_press(input_id)
        except AttributeError:
            return
        except Exception as e:
            print(f'Error in _on_press: {e}')

    def _on_release(self, key):
        """Handle keyboard release event."""
        try:
            input_id = self._get_keyboard_input_id(key)
            if not input_id:
                return
            self.pressed_inputs.discard(input_id)
            self._handle_input_release(input_id)
        except AttributeError:
            return
        except Exception as e:
            print(f'Error in _on_release: {e}')

    def _on_click(self, _x, _y, button, pressed):
        """Handle global mouse click events."""
        try:
            input_id = self._get_mouse_input_id(button)
            if not input_id:
                return
            if pressed:
                if input_id in self.pressed_inputs:
                    return
                self.pressed_inputs.add(input_id)
                self._handle_input_press(input_id)
            else:
                self.pressed_inputs.discard(input_id)
                self._handle_input_release(input_id)
        except Exception as e:
            print(f'Error in _on_click: {e}')

    # ------------------------------------------------------------------ #
    # Internal helpers                                                     #
    # ------------------------------------------------------------------ #
    def _handle_input_press(self, input_id: str):
        if input_id == self.hold_hotkey:
            if not self.hold_active:
                self.hold_active = True
                self.hold_pressed.emit()
        if input_id == self.toggle_hotkey:
            self.toggle_pressed.emit()
            # Also bridge to the old "triggered" signal if connected
            if hasattr(self, 'triggered'):
                self.triggered.emit()

    def _handle_input_release(self, input_id: str):
        if input_id == self.hold_hotkey:
            if self.hold_active:
                self.hold_active = False
                self.hold_released.emit()

    def _get_keyboard_input_id(self, key) -> str | None:
        """Map a pynput key object to a normalized string id."""
        for hotkey_name, hotkey_obj in SPECIAL_KEY_MAP.items():
            if hotkey_obj is not None and key == hotkey_obj:
                return hotkey_name
        if keyboard and isinstance(key, keyboard.KeyCode) and key.char:
            return key.char.lower()
        return None

    def _get_mouse_input_id(self, button) -> str | None:
        """Map a pynput Button object to a normalized string id."""
        for hotkey_name, button_obj in MOUSE_BUTTON_MAP.items():
            if button_obj is not None and button == button_obj:
                return hotkey_name
        return None

    @staticmethod
    def _normalize_hotkey(value: str, default: str) -> str:
        """Normalize a hotkey string to a valid option value."""
        normalized = (value or '').strip().lower()
        valid_values = {option_value for _, option_value in HOTKEY_OPTIONS}
        if normalized in valid_values:
            return normalized
        return default
