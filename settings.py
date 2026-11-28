from aqt import mw
from aqt.utils import showInfo, showWarning, tooltip
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from PyQt5.QtGui import QKeySequence

from . import config, panel


class SettingsDialog(QDialog):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle("Ask AI Settings")
        self.resize(560, 420)
        cfg = config.load()

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Name", "URL"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 140)
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        for item in config.providers(cfg):
            self._add_row(item["name"], item["url"])

        add = QPushButton("Add")
        add.clicked.connect(lambda: self._add_row("", "https://", edit=True))
        remove = QPushButton("Remove")
        remove.clicked.connect(self._remove_row)
        buttons = QHBoxLayout()
        buttons.addWidget(add)
        buttons.addWidget(remove)
        buttons.addStretch(1)

        self.shortcut = QKeySequenceEdit(QKeySequence(cfg.get("shortcut", "")))
        self.prompt = QLineEdit(cfg.get("card_prompt", ""))
        self.engine = QComboBox()
        self.engine.addItem("Edge / Chrome window (recommended, supports login)", "browser")
        self.engine.addItem("Anki built-in engine (old, most AI sites reject it)", "builtin")
        self.engine.setCurrentIndex(max(self.engine.findData(cfg.get("engine", "browser")), 0))
        form = QFormLayout()
        form.addRow("Browser", self.engine)
        form.addRow("Toggle shortcut", self.shortcut)
        form.addRow("Prompt for \"Send card\"", self.prompt)

        clear = QPushButton("Clear login data (sign out)")
        clear.clicked.connect(self._clear_data)

        box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        box.accepted.connect(self._save)
        box.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("AI sites (the sidebar opens the one chosen in its drop-down):"))
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        layout.addLayout(form)
        layout.addWidget(clear)
        layout.addWidget(box)

    def _add_row(self, name: str, url: str, edit: bool = False) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(name))
        self.table.setItem(row, 1, QTableWidgetItem(url))
        if edit:
            self.table.setCurrentCell(row, 0)
            self.table.editItem(self.table.item(row, 0))

    def _remove_row(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)

    def _clear_data(self) -> None:
        tooltip(panel.clear_browsing_data(), parent=self)

    def _providers(self) -> list:
        items = []
        for row in range(self.table.rowCount()):
            name = self.table.item(row, 0).text().strip()
            url = self.table.item(row, 1).text().strip()
            if not name and url in ("", "https://"):
                continue
            if "://" not in url:
                url = "https://" + url
            items.append({"name": name, "url": url})
        return items

    def _save(self) -> None:
        items = self._providers()
        names = [item["name"] for item in items]
        if not items or "" in names or len(set(names)) != len(names):
            showWarning("Add at least one AI site; every entry needs a unique name and a URL.", parent=self)
            return
        cfg = config.load()
        cfg["providers"] = items
        if cfg.get("current") not in names:
            cfg["current"] = names[0]
        cfg["shortcut"] = self.shortcut.keySequence().toString()
        cfg["card_prompt"] = self.prompt.text().strip()
        restart_needed = cfg.get("engine", "browser") != self.engine.currentData()
        cfg["engine"] = self.engine.currentData()
        config.save(cfg)
        if restart_needed:
            showInfo("The browser change takes effect after you restart Anki.", parent=self)
        self.accept()


def open_settings() -> None:
    if SettingsDialog(mw).exec_():
        panel.apply_config()
