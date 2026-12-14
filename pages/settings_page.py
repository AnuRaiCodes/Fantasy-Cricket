"""
Settings Page: Theme, User Preferences, Notification Controls, App Info, and Logout.
"""

from typing import Callable

from PyQt5 import QtCore, QtWidgets

from database import DatabaseManager
from theme import THEMES


class SettingsPage(QtWidgets.QWidget):
    """Persists user preferences, theme selection, and notification settings in SQLite."""

    def __init__(
        self,
        db: DatabaseManager,
        on_theme_changed: Callable[[str], None],
        on_settings_saved: Callable[[], None],
        on_logout: Callable[[], None],
    ) -> None:
        super().__init__()
        self.db = db
        self.on_theme_changed = on_theme_changed
        self.on_settings_saved = on_settings_saved
        self.on_logout = on_logout
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        container = QtWidgets.QWidget()
        scroll.setWidget(container)
        lay = QtWidgets.QVBoxLayout(container)
        lay.setContentsMargins(24, 20, 24, 24)
        lay.setSpacing(16)

        title = QtWidgets.QLabel("Application Settings")
        title.setProperty("class", "PageTitle")
        lay.addWidget(title)

        # Appearance & Preferences
        pref_card = QtWidgets.QFrame()
        pref_card.setProperty("class", "Card")
        pl = QtWidgets.QVBoxLayout(pref_card)
        pl.setContentsMargins(18, 16, 18, 16)
        pl.setSpacing(12)

        p_hdr = QtWidgets.QLabel("Theme & User Preferences")
        p_hdr.setProperty("class", "SectionTitle")
        pl.addWidget(p_hdr)

        grid = QtWidgets.QGridLayout()
        grid.setSpacing(10)

        self.combo_theme = QtWidgets.QComboBox()
        for tname in THEMES.keys():
            self.combo_theme.addItem(tname, tname)

        self.combo_format = QtWidgets.QComboBox()
        self.combo_format.addItems(["T20", "ODI", "TEST"])

        self.chk_countdown = QtWidgets.QCheckBox("Enable live 1-second match countdown timer")
        self.chk_countdown.setChecked(True)

        grid.addWidget(QtWidgets.QLabel("Application Theme:"), 0, 0)
        grid.addWidget(self.combo_theme, 0, 1)
        grid.addWidget(QtWidgets.QLabel("Default Match Format:"), 1, 0)
        grid.addWidget(self.combo_format, 1, 1)
        pl.addLayout(grid)
        pl.addWidget(self.chk_countdown)
        lay.addWidget(pref_card)

        # Notification Settings
        notif_card = QtWidgets.QFrame()
        notif_card.setProperty("class", "Card")
        nl = QtWidgets.QVBoxLayout(notif_card)
        nl.setContentsMargins(18, 16, 18, 16)
        nl.setSpacing(10)

        n_hdr = QtWidgets.QLabel("Notification Preferences")
        n_hdr.setProperty("class", "SectionTitle")
        nl.addWidget(n_hdr)

        self.chk_notif_team = QtWidgets.QCheckBox("Notify when teams are created or updated")
        self.chk_notif_contest = QtWidgets.QCheckBox("Notify when contests are joined")
        self.chk_notif_match = QtWidgets.QCheckBox("Notify when match statuses or points update")
        nl.addWidget(self.chk_notif_team)
        nl.addWidget(self.chk_notif_contest)
        nl.addWidget(self.chk_notif_match)
        lay.addWidget(notif_card)

        # Save + Logout Actions
        act_row = QtWidgets.QHBoxLayout()
        self.btn_save = QtWidgets.QPushButton("Save Settings")
        self.btn_save.setProperty("class", "PrimaryBtn")
        self.btn_save.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_settings)
        act_row.addWidget(self.btn_save)
        act_row.addStretch(1)

        self.btn_logout = QtWidgets.QPushButton("Logout")
        self.btn_logout.setProperty("class", "DangerBtn")
        self.btn_logout.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_logout.clicked.connect(self.on_logout)
        act_row.addWidget(self.btn_logout)
        lay.addLayout(act_row)

        # Application Information
        info_card = QtWidgets.QFrame()
        info_card.setProperty("class", "PanelBox")
        il = QtWidgets.QVBoxLayout(info_card)
        il.setContentsMargins(18, 14, 18, 14)
        il.addWidget(
            QtWidgets.QLabel(
                "<b style='color:#10B981;'>Fantasy Cricket Arena — Desktop Edition v2.0</b><br>"
                "<span style='color:#CBD5E1;'>Built with Python 3.14, PyQt5, SQLite, and bcrypt password security.<br>"
                "All contests and leaderboards use virtual credits only (no real-money transactions).</span>"
            )
        )
        lay.addWidget(info_card)
        lay.addStretch(1)

    def refresh_data(self) -> None:
        user = self.db.get_current_user()
        s = self.db.get_user_settings(user["id"])

        idx = self.combo_theme.findData(s.get("theme", "Dark Navy & Emerald"))
        if idx >= 0:
            self.combo_theme.setCurrentIndex(idx)
        f_idx = self.combo_format.findText(s.get("default_format", "T20"))
        if f_idx >= 0:
            self.combo_format.setCurrentIndex(f_idx)

        self.chk_countdown.setChecked(s.get("auto_tick_countdown", "true") == "true")
        self.chk_notif_team.setChecked(s.get("notify_team_events", "true") == "true")
        self.chk_notif_contest.setChecked(s.get("notify_contest_events", "true") == "true")
        self.chk_notif_match.setChecked(s.get("notify_match_events", "true") == "true")

    def save_settings(self) -> None:
        user = self.db.get_current_user()
        theme_name = self.combo_theme.currentData() or "Dark Navy & Emerald"
        payload = {
            "theme": theme_name,
            "default_format": self.combo_format.currentText(),
            "auto_tick_countdown": "true" if self.chk_countdown.isChecked() else "false",
            "notify_team_events": "true" if self.chk_notif_team.isChecked() else "false",
            "notify_contest_events": "true" if self.chk_notif_contest.isChecked() else "false",
            "notify_match_events": "true" if self.chk_notif_match.isChecked() else "false",
        }
        self.db.save_user_settings(user["id"], payload)
        self.on_theme_changed(theme_name)
        self.on_settings_saved()
        QtWidgets.QMessageBox.information(self, "Settings Saved", "Your preferences have been saved.")
