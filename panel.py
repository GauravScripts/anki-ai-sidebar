from __future__ import annotations

import re
from typing import Optional

from anki.utils import stripHTML
from aqt import gui_hooks, mw
from aqt.utils import tooltip
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QDockWidget,
    QHBoxLayout,
    QShortcut,
    QSizePolicy,
    QToolButton,
    QWidget,
)

from . import browser, config

_dock: Optional["AskDock"] = None
_shortcut: Optional[QShortcut] = None


class _Header(QWidget):
    def __init__(self, dock: "AskDock") -> None:
        super().__init__(dock)
        row = QHBoxLayout(self)
        row.setContentsMargins(6, 4, 6, 4)
        row.setSpacing(2)

        self.providers = QComboBox()
        self.providers.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        row.addWidget(self.providers, 1)

        buttons = (
            ("\u25c0", "Back", dock.go_back),
            ("\u25b6", "Forward", dock.go_forward),
            ("\u27f3", "Reload", dock.reload),
            ("\u2302", "Restart this AI at its home page", dock.go_home),
            ("Send card", "Paste the current card into the chat box", dock.send_card),
            ("\u2699", "Settings", dock.open_settings),
            ("\u2715", "Close", dock.hide),
        )
        for text, tip, slot in buttons:
            button = QToolButton()
            button.setText(text)
            button.setToolTip(tip)
            button.setAutoRaise(True)
            button.clicked.connect(lambda _checked=False, s=slot: s())
            row.addWidget(button)


class AskDock(QDockWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__("Ask AI", parent)
        self.setObjectName("AskAIDock")
        self.setAllowedAreas(Qt.RightDockWidgetArea)
        self.setFeatures(QDockWidget.DockWidgetClosable)
        self.setMinimumWidth(320)
        self._view = None
        self._shown = ("", "")
        self._header = _Header(self)
        self.setTitleBarWidget(self._header)
        self._header.providers.activated.connect(self._on_provider_chosen)
        self.apply_config()

    # Lifecycle
    ######################################################################

    def open(self) -> None:
        if self._view is None:
            self._create_view()
        self.show()
        width = int(config.load().get("width", config.DEFAULT_WIDTH))
        mw.resizeDocks([self], [width], Qt.Horizontal)
        self._view.focus()

    def hideEvent(self, event) -> None:
        # Spontaneous hides happen when the main window is minimised.
        if (
            self._view is not None
            and not event.spontaneous()
            and 200 < self.width() < mw.width() * 0.8
        ):
            cfg = config.load()
            if cfg.get("width") != self.width():
                cfg["width"] = self.width()
                config.save(cfg)
        super().hideEvent(event)

    def shutdown(self) -> None:
        if self._view is not None:
            self._view.shutdown()
            self._view = None

    def _create_view(self) -> None:
        exe = browser.find_browser(config.load()) if use_browser() else None
        if exe:
            self._view = browser.BrowserView(exe, self)
        else:
            from .webview import WebView

            self._view = WebView(self)
        self.setWidget(self._view)
        self._show_current_provider()

    def _show_current_provider(self) -> None:
        provider = config.current_provider(config.load())
        self._shown = (provider["name"], provider["url"])
        self._view.show_provider(*self._shown)

    # Configuration
    ######################################################################

    def apply_config(self) -> None:
        cfg = config.load()
        current = config.current_provider(cfg)
        combo = self._header.providers
        combo.blockSignals(True)
        combo.clear()
        for item in config.providers(cfg):
            combo.addItem(item["name"], item["url"])
        combo.setCurrentIndex(max(combo.findText(current["name"]), 0))
        combo.blockSignals(False)
        if self._view is not None and self._shown != (current["name"], current["url"]):
            self._show_current_provider()

    def _on_provider_chosen(self, index: int) -> None:
        cfg = config.load()
        cfg["current"] = self._header.providers.itemText(index)
        config.save(cfg)
        self._show_current_provider()

    # Header actions
    ######################################################################

    def go_back(self) -> None:
        if self._view is not None:
            self._view.back()

    def go_forward(self) -> None:
        if self._view is not None:
            self._view.forward()

    def reload(self) -> None:
        if self._view is not None:
            self._view.reload()

    def go_home(self) -> None:
        if self._view is not None:
            self._view.home()

    def open_settings(self) -> None:
        from .settings import open_settings

        open_settings()

    def send_card(self) -> None:
        text = _current_card_text()
        if not text or self._view is None:
            tooltip("Open a card in the reviewer first.", parent=self)
            return
        prefix = config.load().get("card_prompt", "").strip()
        QApplication.clipboard().setText(f"{prefix}\n\n{text}" if prefix else text)
        self._view.paste()
        tooltip("Card pasted into the chat box (or press Ctrl+V).", parent=self)


# Card text
######################################################################

_LINE_BREAKS = re.compile(r"<br\s*/?>|</(?:div|p|li|tr)>", re.I)
_AV_TAGS = re.compile(r"\[(?:anki|sound):[^\]]*\]")
_ANSWER_SEPARATOR = re.compile(r"<hr id=answer>", re.I)


def _plain(html: str) -> str:
    text = _AV_TAGS.sub("", _LINE_BREAKS.sub("\n", html))
    return re.sub(r"\n{3,}", "\n\n", stripHTML(text)).strip()


def _current_card_text() -> str:
    reviewer = mw.reviewer
    card = getattr(reviewer, "card", None)
    if mw.state != "review" or card is None:
        return ""
    parts = ["Question:\n" + _plain(card.question())]
    if reviewer.state == "answer":
        answer_html = _ANSWER_SEPARATOR.split(card.answer(), maxsplit=1)[-1]
        parts.append("Answer:\n" + _plain(answer_html))
    return "\n\n".join(parts)


# Module-level wiring
######################################################################


def use_browser() -> bool:
    cfg = config.load()
    return cfg.get("engine", "browser") == "browser" and browser.find_browser(cfg) is not None


def clear_browsing_data() -> str:
    if use_browser():
        browser.schedule_clear()
        return "Login data will be cleared the next time Anki starts."
    from . import webview

    webview.clear_browsing_data()
    return "Cookies and cache cleared."


def toggle() -> None:
    global _dock
    if _dock is None:
        _dock = AskDock(mw)
        mw.addDockWidget(Qt.RightDockWidgetArea, _dock)
        _dock.open()
    elif _dock.isHidden():
        _dock.open()
    else:
        _dock.hide()


def apply_config() -> None:
    _bind_shortcut()
    if _dock is not None:
        _dock.apply_config()
    mw.toolbar.draw()


def _bind_shortcut() -> None:
    global _shortcut
    if _shortcut is None:
        _shortcut = QShortcut(QKeySequence(), mw)
        _shortcut.activated.connect(toggle)
    _shortcut.setKey(QKeySequence(config.load().get("shortcut", "Ctrl+Shift+A")))


def _add_toolbar_link(links: list, toolbar) -> None:
    shortcut = config.load().get("shortcut", "")
    tip = f"Ask AI ({shortcut})" if shortcut else "Ask AI"
    links.append(toolbar.create_link("ask_ai", "Ask AI", toggle, tip=tip, id="ask_ai"))


def _shutdown() -> None:
    if _dock is not None:
        _dock.shutdown()
    if not use_browser():
        from . import webview

        webview.release_profile()


def setup() -> None:
    gui_hooks.top_toolbar_did_init_links.append(_add_toolbar_link)
    _bind_shortcut()
    QApplication.instance().aboutToQuit.connect(_shutdown)
