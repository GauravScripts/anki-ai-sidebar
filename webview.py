"""Fallback sidebar browser built on Anki's bundled QtWebEngine (old Chromium 77)."""

import os
from typing import Optional

from aqt import mw
from PyQt5 import sip
from PyQt5.QtCore import Qt, QTimer, QUrl
from PyQt5.QtWebEngineWidgets import QWebEnginePage, QWebEngineProfile, QWebEngineView
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QWidget

from . import config

# Some sites reject the default "QtWebEngine" user agent, so identify as plain Chrome.
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/77.0.3865.129 Safari/537.36"
)

_profile: Optional[QWebEngineProfile] = None


def get_profile() -> QWebEngineProfile:
    """Persistent profile shared by the sidebar and its popups (keeps logins)."""
    global _profile
    if _profile is None:
        root = config.data_dir()
        profile = QWebEngineProfile("AskAI")
        profile.setPersistentStoragePath(os.path.join(root, "storage"))
        profile.setCachePath(os.path.join(root, "cache"))
        profile.setPersistentCookiesPolicy(QWebEngineProfile.ForcePersistentCookies)
        profile.setHttpCacheType(QWebEngineProfile.DiskHttpCache)
        profile.setHttpUserAgent(USER_AGENT)
        _profile = profile
    return _profile


def clear_browsing_data() -> None:
    profile = get_profile()
    profile.cookieStore().deleteAllCookies()
    profile.clearHttpCache()


def release_profile() -> None:
    global _profile
    if _profile is not None:
        sip.delete(_profile)
        _profile = None


class AskPage(QWebEnginePage):
    def createWindow(self, _type):
        # Login flows (e.g. "Sign in with Google") open popups that need an opener.
        return _PopupWindow(self.profile(), mw).page()


class _PopupWindow(QDialog):
    def __init__(self, profile: QWebEngineProfile, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.resize(520, 680)
        self._view = QWebEngineView(self)
        self._page = AskPage(profile, self)
        self._view.setPage(self._page)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._view)
        self._page.windowCloseRequested.connect(self.close)
        self._page.titleChanged.connect(self.setWindowTitle)
        self.show()

    def page(self) -> AskPage:
        return self._page


class WebView(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._view = QWebEngineView(self)
        self._page = AskPage(get_profile(), self)
        self._view.setPage(self._page)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._view)
        self._url = ""

    def show_provider(self, _name: str, url: str) -> None:
        self._url = url
        self._view.setUrl(QUrl(url))

    def focus(self) -> None:
        self._view.setFocus()

    def back(self) -> None:
        self._view.back()

    def forward(self) -> None:
        self._view.forward()

    def reload(self) -> None:
        self._view.reload()

    def home(self) -> None:
        self._view.setUrl(QUrl(self._url))

    def paste(self) -> None:
        self._view.setFocus()
        QTimer.singleShot(50, lambda: self._page.triggerAction(QWebEnginePage.Paste))

    def shutdown(self) -> None:
        # The page must be released before the profile it belongs to.
        sip.delete(self._view)
        sip.delete(self._page)
