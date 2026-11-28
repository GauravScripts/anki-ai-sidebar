"""Shows a real Edge/Chrome app window inside the sidebar (Windows only).

Anki 2.1.49 ships Chromium 77, which cannot sign in to most AI sites. Instead, one
modern browser window per AI site is owned by Anki's main window, clipped to its page
area and kept exactly over the sidebar body. Being a normal top-level window, it gets
real keyboard focus, so typing, passkeys and OAuth popups all work.
"""

import ctypes
import os
import shutil
import subprocess
from ctypes import wintypes
from typing import Dict, List, Optional, Set, Tuple

from PyQt5.QtCore import QEvent, Qt, QTimer
from PyQt5.QtWidgets import QLabel, QWidget

from . import config

IS_WINDOWS = os.name == "nt"

_CANDIDATES = (
    r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
    r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
    r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
)
_CLEAR_MARKER = ".clear-on-start"

GWL_EXSTYLE, GWLP_HWNDPARENT = -20, -8
WS_EX_TOOLWINDOW, WS_EX_APPWINDOW = 0x00000080, 0x00040000
SW_HIDE, SW_SHOWNA = 0, 8
SWP_NOZORDER, SWP_NOACTIVATE, SWP_FRAMECHANGED = 0x4, 0x10, 0x20
WM_CLOSE, WM_APPCOMMAND = 0x0010, 0x0319
APPCOMMAND_BACK, APPCOMMAND_FORWARD, APPCOMMAND_REFRESH, APPCOMMAND_PASTE = 1, 2, 3, 38
INPUT_KEYBOARD, KEYEVENTF_KEYUP = 1, 0x2
VK_CONTROL, VK_V = 0x11, 0x56

if IS_WINDOWS:
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    _WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _INPUTUNION(ctypes.Union):
        _fields_ = [("ki", _KEYBDINPUT), ("mi", _MOUSEINPUT)]

    class _INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]

    _get_long = getattr(user32, "GetWindowLongPtrW", None) or user32.GetWindowLongW
    _set_long = getattr(user32, "SetWindowLongPtrW", None) or user32.SetWindowLongW
    _get_long.argtypes = [wintypes.HWND, ctypes.c_int]
    _get_long.restype = ctypes.c_ssize_t
    _set_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    _set_long.restype = ctypes.c_ssize_t
    user32.EnumWindows.argtypes = [_WNDENUMPROC, wintypes.LPARAM]
    user32.EnumChildWindows.argtypes = [wintypes.HWND, _WNDENUMPROC, wintypes.LPARAM]
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.BOOL]
    user32.GetWindowRgnBox.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(_INPUT), ctypes.c_int]
    gdi32.CreateRectRgn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    gdi32.CreateRectRgn.restype = wintypes.HANDLE


def find_browser(cfg: dict) -> Optional[str]:
    if not IS_WINDOWS:
        return None
    custom = cfg.get("browser_path", "")
    if custom and os.path.isfile(custom):
        return custom
    for candidate in _CANDIDATES:
        path = os.path.expandvars(candidate)
        if os.path.isfile(path):
            return path
    return None


def profile_dir() -> str:
    root = config.data_dir()
    path = os.path.join(root, "edge")
    marker = os.path.join(root, _CLEAR_MARKER)
    if os.path.exists(marker):
        shutil.rmtree(path, ignore_errors=True)
        os.remove(marker)
    os.makedirs(path, exist_ok=True)
    return path


def schedule_clear() -> None:
    """The browser keeps its files locked while running, so wipe them at next start."""
    open(os.path.join(config.data_dir(), _CLEAR_MARKER), "w").close()


def _top_level_browser_windows() -> Set[int]:
    found: Set[int] = set()
    buffer = ctypes.create_unicode_buffer(64)

    def collect(hwnd, _lparam):
        user32.GetClassNameW(hwnd, buffer, 64)
        if buffer.value == "Chrome_WidgetWin_1" and user32.IsWindowVisible(hwnd):
            found.add(hwnd)
        return True

    user32.EnumWindows(_WNDENUMPROC(collect), 0)
    return found


def _page_margins(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
    """Left/top/right/bottom space the browser frame (title bar, borders) takes around the page."""
    pages: List[int] = []
    buffer = ctypes.create_unicode_buffer(64)

    def collect(child, _lparam):
        user32.GetClassNameW(child, buffer, 64)
        if buffer.value == "Chrome_RenderWidgetHostHWND":
            pages.append(child)
            return False
        return True

    user32.EnumChildWindows(hwnd, _WNDENUMPROC(collect), 0)
    if not pages:
        return None
    window, page = wintypes.RECT(), wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(window))
    user32.GetWindowRect(pages[0], ctypes.byref(page))
    return (
        page.left - window.left,
        page.top - window.top,
        window.right - page.right,
        window.bottom - page.bottom,
    )


def _send_paste() -> None:
    events = []
    for key, flags in ((VK_CONTROL, 0), (VK_V, 0), (VK_V, KEYEVENTF_KEYUP), (VK_CONTROL, KEYEVENTF_KEYUP)):
        events.append(_INPUT(INPUT_KEYBOARD, _INPUTUNION(ki=_KEYBDINPUT(key, 0, flags, 0, 0))))
    array = (_INPUT * len(events))(*events)
    user32.SendInput(len(events), array, ctypes.sizeof(_INPUT))


def _app_command(hwnd: int, command: int) -> None:
    user32.PostMessageW(hwnd, WM_APPCOMMAND, hwnd, command << 16)


class BrowserView(QWidget):
    """Empty placeholder in the sidebar; the browser windows are laid over it."""

    # Fallback title-bar height in pixels if the page area cannot be measured.
    CAPTION = 32
    START_TIMEOUT_TICKS = 100

    def __init__(self, exe: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_NativeWindow)
        self._exe = exe
        self._profile = profile_dir()
        self._windows: Dict[str, int] = {}
        self._margins: Dict[int, Tuple[int, int, int, int]] = {}
        self._urls: Dict[str, str] = {}
        self._active: Optional[str] = None
        self._queue: List[str] = []
        self._launching: Optional[Tuple[str, Set[int], int]] = None
        self._watched: Optional[QWidget] = None
        self._status = QLabel("Starting browser\u2026", self)
        self._status.setAlignment(Qt.AlignCenter)
        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(150)
        self._poll_timer.timeout.connect(self._poll)
        self._settle = QTimer(self)
        self._settle.setSingleShot(True)
        self._settle.setInterval(400)
        self._settle.timeout.connect(self._remeasure)
        self._guard = QTimer(self)
        self._guard.setInterval(500)
        self._guard.timeout.connect(self._enforce_clip)

    # Provider windows
    ######################################################################

    def show_provider(self, name: str, url: str) -> None:
        if self._urls.get(name) != url:
            self._close(name)
        self._urls[name] = url
        self._active = name
        self._refresh()

    def _ensure_active_running(self) -> None:
        for name, hwnd in list(self._windows.items()):
            if not user32.IsWindow(hwnd):
                del self._windows[name]  # closed by the user or crashed
        name = self._active
        busy = self._launching is not None and self._launching[0] == name
        if name and name not in self._windows and name not in self._queue and not busy:
            self._queue.append(name)
        self._launch_next()

    def _launch_next(self) -> None:
        if self._launching is not None or not self._queue:
            return
        name = self._queue.pop(0)
        self._status.setText("Starting browser\u2026")
        before = _top_level_browser_windows()
        subprocess.Popen(
            [
                self._exe,
                f"--app={self._urls[name]}",
                f"--user-data-dir={self._profile}",
                "--window-position=-32000,-32000",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-background-mode",
            ]
        )
        self._launching = (name, before, 0)
        self._poll_timer.start()

    def _poll(self) -> None:
        name, before, ticks = self._launching
        new = _top_level_browser_windows() - before - set(self._windows.values())
        if new:
            self._adopt(name, max(new))
        elif ticks >= self.START_TIMEOUT_TICKS:
            self._status.setText("Could not start the browser.")
        else:
            self._launching = (name, before, ticks + 1)
            return
        self._poll_timer.stop()
        self._launching = None
        self._ensure_active_running()
        self._refresh()

    def _adopt(self, name: str, hwnd: int) -> None:
        user32.ShowWindow(hwnd, SW_HIDE)
        # Owned by Anki: stays above it, minimises with it, and has no taskbar button.
        _set_long(hwnd, GWLP_HWNDPARENT, int(self.window().winId()))
        exstyle = _get_long(hwnd, GWL_EXSTYLE)
        _set_long(hwnd, GWL_EXSTYLE, (exstyle & ~WS_EX_APPWINDOW) | WS_EX_TOOLWINDOW)
        self._windows[name] = hwnd

    def _close(self, name: str) -> None:
        hwnd = self._windows.pop(name, None)
        if hwnd:
            self._margins.pop(hwnd, None)
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

    def _active_hwnd(self) -> Optional[int]:
        hwnd = self._windows.get(self._active)
        return hwnd if hwnd and user32.IsWindow(hwnd) else None

    # Layout
    ######################################################################

    def _refresh(self) -> None:
        self._ensure_active_running()
        visible = self.isVisible()
        for name, hwnd in self._windows.items():
            show = visible and name == self._active
            if show:
                self._place(hwnd)
            user32.ShowWindow(hwnd, SW_SHOWNA if show else SW_HIDE)
        self._status.setVisible(self._active_hwnd() is None)
        if visible:
            self._settle.start()

    def _geometry(self, hwnd: int) -> Tuple[int, int, int, int, int, int, int, int]:
        """Window x/y/width/height and the page margins that make the page area cover this widget."""
        rect = wintypes.RECT()
        user32.GetWindowRect(int(self.winId()), ctypes.byref(rect))
        width, height = rect.right - rect.left, rect.bottom - rect.top
        left, top, right, bottom = self._margins.get(hwnd) or (0, self.CAPTION, 0, 0)
        return rect.left - left, rect.top - top, width + left + right, height + top + bottom, left, top, width, height

    def _place(self, hwnd: int) -> None:
        """Put the window so its page area covers this widget and clip away the frame."""
        x, y, win_width, win_height, left, top, width, height = self._geometry(hwnd)
        user32.SetWindowPos(hwnd, None, x, y, win_width, win_height, SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED)
        user32.SetWindowRgn(hwnd, gdi32.CreateRectRgn(left, top, left + width, top + height), True)

    def _enforce_clip(self) -> None:
        # Chromium may replace our clip region (e.g. on activation); put it back if so.
        hwnd = self._active_hwnd()
        if not hwnd or not self.isVisible():
            return
        *_, left, top, width, height = self._geometry(hwnd)
        box = wintypes.RECT()
        user32.GetWindowRgnBox(hwnd, ctypes.byref(box))
        if (box.left, box.top, box.right, box.bottom) != (left, top, left + width, top + height):
            self._place(hwnd)

    def _remeasure(self) -> None:
        # Frame sizes are only known once the window is laid out; re-place if they differ.
        for hwnd in self._windows.values():
            margins = _page_margins(hwnd)
            if margins and margins != self._margins.get(hwnd):
                self._margins[hwnd] = margins
                if hwnd == self._active_hwnd():
                    self._place(hwnd)

    def _relayout(self) -> None:
        hwnd = self._active_hwnd()
        if hwnd and self.isVisible():
            self._place(hwnd)

    def showEvent(self, event) -> None:
        window = self.window()
        if window is not self._watched:
            if self._watched is not None:
                self._watched.removeEventFilter(self)
            window.installEventFilter(self)
            self._watched = window
        super().showEvent(event)
        self._guard.start()
        QTimer.singleShot(0, self._refresh)

    def hideEvent(self, event) -> None:
        self._guard.stop()
        for hwnd in self._windows.values():
            user32.ShowWindow(hwnd, SW_HIDE)
        super().hideEvent(event)

    def resizeEvent(self, event) -> None:
        self._status.setGeometry(self.rect())
        self._relayout()
        super().resizeEvent(event)

    def moveEvent(self, event) -> None:
        self._relayout()
        super().moveEvent(event)

    def eventFilter(self, obj, event) -> bool:
        # Follow the main window while it is moved or resized.
        if event.type() in (QEvent.Move, QEvent.Resize):
            self._relayout()
        return False

    # Controls
    ######################################################################

    def focus(self) -> None:
        hwnd = self._active_hwnd()
        if hwnd:
            user32.SetForegroundWindow(hwnd)

    def back(self) -> None:
        self._command(APPCOMMAND_BACK)

    def forward(self) -> None:
        self._command(APPCOMMAND_FORWARD)

    def reload(self) -> None:
        self._command(APPCOMMAND_REFRESH)

    def paste(self) -> None:
        hwnd = self._active_hwnd()
        if hwnd:
            user32.SetForegroundWindow(hwnd)
            QTimer.singleShot(150, _send_paste)

    def _command(self, command: int) -> None:
        hwnd = self._active_hwnd()
        if hwnd:
            _app_command(hwnd, command)

    def home(self) -> None:
        name = self._active
        if name is None:
            return
        self._close(name)
        self._refresh()
        QTimer.singleShot(1000, self._refresh)

    def shutdown(self) -> None:
        self._poll_timer.stop()
        self._settle.stop()
        self._guard.stop()
        for name in list(self._windows):
            self._close(name)
