import os
from typing import Any, Dict, List

from aqt import mw

DEFAULT_WIDTH = 460


def load() -> Dict[str, Any]:
    return mw.addonManager.getConfig(__name__) or {}


def save(cfg: Dict[str, Any]) -> None:
    mw.addonManager.writeConfig(__name__, cfg)


def providers(cfg: Dict[str, Any]) -> List[Dict[str, str]]:
    items = [p for p in cfg.get("providers", []) if p.get("name") and p.get("url")]
    return items or [{"name": "ChatGPT", "url": "https://chatgpt.com/"}]


def current_provider(cfg: Dict[str, Any]) -> Dict[str, str]:
    items = providers(cfg)
    for item in items:
        if item["name"] == cfg.get("current"):
            return item
    return items[0]


def data_dir() -> str:
    addon = mw.addonManager.addonFromModule(__name__)
    path = os.path.join(mw.addonManager.addonsFolder(addon), "user_files", "browser")
    os.makedirs(path, exist_ok=True)
    return path
