'''
Main entry point for Auto TFT
'''
import sys
import ctypes
import os
from pathlib import Path
from PySide6.QtWidgets import QApplication
from src.window import MainWindow


def set_console_utf8():
    '''Enable UTF-8 for console and allow console visibility management'''
    if sys.platform != 'win32':
        return True
    try:
        os.environ['PYTHONIOENCODING'] = 'utf-8'
        ctypes.windll.kernel32.SetConsoleCP(65001)
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if not hwnd:
            ctypes.windll.kernel32.AllocConsole()
            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        # sys.stdin  = open('CONIN$',  'r', encoding='utf-8', errors='replace')
        # sys.stdout = open('CONOUT$', 'w', encoding='utf-8', errors='replace', buffering=1)
        # sys.stderr = open('CONOUT$', 'w', encoding='utf-8', errors='replace', buffering=1)
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 5)
    except Exception:
        pass
    return True


def hide_console():
    '''Hide the console window'''
    if sys.platform == 'win32':
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)


def close_console():
    '''Detach and close the allocated console so it does not keep running in background.'''
    if sys.platform != 'win32':
        return
    sys.stdout.flush()
    sys.stderr.flush()
    sys.stdin  = open(os.devnull, 'r')
    sys.stdout = open(os.devnull, 'w')
    sys.stderr = open(os.devnull, 'w')
    hide_console()
    ctypes.windll.kernel32.FreeConsole()


def main():
    set_console_utf8()
    app = QApplication(sys.argv)
    
    # Load stylesheet
    qss_path = Path(__file__).parent / 'src' / 'style.qss'
    if qss_path.exists():
        app.setStyleSheet(qss_path.read_text(encoding='utf-8'))
        
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
