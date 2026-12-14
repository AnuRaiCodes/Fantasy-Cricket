"""
Players Database Page: Browse, Search, Filter by Category (WK/BAT/AR/BOWL), and Inspect Players.
"""

from typing import Dict, List

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_player_avatar
from database import CATEGORY_DISPLAY_NAMES, DatabaseManager
from player_manager import PlayerManager

CATEGORY_TABS = (
    ("ALL", "📋", "All Players", "Every Role"),
    ("WK", "🧤", "WK", "Wicketkeeper"),
    ("BAT", "🏏", "BAT", "Batsman"),
    ("AR", "⚡", "AR", "All-Rounder"),
    ("BOWL", "🎯", "BOWL", "Bowler"),
)


class PlayersDatabasePage(QtWidgets.QWidget):
    """Searchable, category-tabbed directory of all players in SQLite."""

    def __init__(self, db: DatabaseManager, player_manager: PlayerManager) -> None:
        super().__init__()
        self.db = db
        self.player_manager = player_manager
        self.active_category: str = "ALL"
        self.all_players: List[Dict] = []
        self.filtered_players: List[Dict] = []
        self.category_buttons: Dict[str, QtWidgets.QPushButton] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(12)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Players Database & Categories")
        title.setProperty("class", "PageTitle")
        top.addWidget(title)
        top.addStretch(1)

        self.lbl_count = QtWidgets.QLabel("0 Players")
        self.lbl_count.setStyleSheet("color: #10B981; font-weight: 700; font-size: 10.5pt;")
        top.addWidget(self.lbl_count)
        lay.addLayout(top)

        # Prominent 5-Category Tabs (All Players, WK, BAT, AR, BOWL)
        cat_row = QtWidgets.QHBoxLayout()
        cat_row.setSpacing(8)
        self.cat_group = QtWidgets.QButtonGroup(self)
        for key, icon, short_lbl, sub_lbl in CATEGORY_TABS:
            btn = QtWidgets.QPushButton(f"{icon} {short_lbl}\n{sub_lbl}")
            btn.setCheckable(True)
            btn.setProperty("class", "FilterTab")
            btn.setMinimumHeight(48)
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            if key == "ALL":
                btn.setChecked(True)
            btn.clicked.connect(lambda _, k=key: self._on_category_clicked(k))
            self.cat_group.addButton(btn)
            self.category_buttons[key] = btn
            cat_row.addWidget(btn, 1)
        lay.addLayout(cat_row)

        # Search + Team + Availability Filters Row
        filters = QtWidgets.QHBoxLayout()
        filters.setSpacing(10)

        self.search_input = QtWidgets.QLineEdit()
        self.search_input.setPlaceholderText("Search by player name, country, team, batting/bowling style...")
        self.search_input.textChanged.connect(self._apply_filters)
        filters.addWidget(self.search_input, 2)

        self.combo_team = QtWidgets.QComboBox()
        self.combo_team.currentIndexChanged.connect(self._apply_filters)
        filters.addWidget(self.combo_team)

        self.combo_avail = QtWidgets.QComboBox()
        self.combo_avail.addItems(["All Statuses", "Available", "Injured", "Unavailable"])
        self.combo_avail.currentIndexChanged.connect(self._apply_filters)
        filters.addWidget(self.combo_avail)

        lay.addLayout(filters)

        # Split: Table + Inspector Card
        body = QtWidgets.QHBoxLayout()
        body.setSpacing(14)

        self.table = QtWidgets.QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Player Name", "Team", "Category", "Credits", "Runs", "Wickets", "Status"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.itemSelectionChanged.connect(self._on_row_selected)
        body.addWidget(self.table, 3)

        # Player Inspector Card
        self.inspector = QtWidgets.QFrame()
        self.inspector.setProperty("class", "Card")
        self.inspector.setMinimumWidth(290)
        i_lay = QtWidgets.QVBoxLayout(self.inspector)
        i_lay.setContentsMargins(16, 16, 16, 16)
        i_lay.setSpacing(10)

        self.lbl_p_avatar = QtWidgets.QLabel()
        self.lbl_p_avatar.setAlignment(QtCore.Qt.AlignCenter)
        i_lay.addWidget(self.lbl_p_avatar)

        self.lbl_p_info = QtWidgets.QLabel("Select any player row to view full profile & category details.")
        self.lbl_p_info.setWordWrap(True)
        self.lbl_p_info.setStyleSheet("color: #CBD5E1; font-size: 9.5pt;")
        i_lay.addWidget(self.lbl_p_info)
        i_lay.addStretch(1)

        body.addWidget(self.inspector, 1)
        lay.addLayout(body, 1)

    def _on_category_clicked(self, category_key: str) -> None:
        self.active_category = category_key
        self._apply_filters()

    def apply_preset_filter(self, role: str = "ALL", team_code: str = "ALL") -> None:
        self.refresh_data()
        key = (role or "ALL").upper()
        if key in self.category_buttons:
            self.active_category = key
            self.category_buttons[key].setChecked(True)
        t_idx = self.combo_team.findData(team_code)
        if t_idx >= 0:
            self.combo_team.setCurrentIndex(t_idx)
        self._apply_filters()

    def refresh_data(self) -> None:
        self.all_players = self.player_manager.get_all_players()
        counts = self.player_manager.get_category_counts()
        for key, icon, short_lbl, sub_lbl in CATEGORY_TABS:
            self.category_buttons[key].setText(
                f"{icon} {short_lbl} ({counts.get(key, 0)})\n{sub_lbl}"
            )

        self.combo_team.blockSignals(True)
        prev_team = self.combo_team.currentData()
        self.combo_team.clear()
        self.combo_team.addItem("All Teams", "ALL")
        for t in self.db.get_cricket_teams():
            self.combo_team.addItem(f"{t['code']} — {t['name']}", t["code"])
        if prev_team:
            idx = self.combo_team.findData(prev_team)
            if idx >= 0:
                self.combo_team.setCurrentIndex(idx)
        self.combo_team.blockSignals(False)
        self._apply_filters()

    def _apply_filters(self) -> None:
        avail_txt = self.combo_avail.currentText()
        avail = "ALL" if avail_txt == "All Statuses" else avail_txt
        self.filtered_players = self.player_manager.get_players_by_category(
            role=self.active_category,
            search_query=self.search_input.text(),
            team_filter=self.combo_team.currentData() or "ALL",
            availability_filter=avail,
        )
        self.lbl_count.setText(f"{len(self.filtered_players)} / {len(self.all_players)} Players")
        self.table.setRowCount(len(self.filtered_players))
        icon_map = {"WK": "🧤", "BAT": "🏏", "AR": "⚡", "BOWL": "🎯"}
        for idx, p in enumerate(self.filtered_players):
            cat_icon = icon_map.get(p["role"], "🏏")
            cat_name = CATEGORY_DISPLAY_NAMES.get(p["role"], p["role"])
            vals = [
                f"#{p['id']}",
                p["name"],
                p["country_team"],
                f"{cat_icon} {p['role']} ({cat_name})",
                f"{p['credits']:.1f}",
                str(p["total_runs"]),
                str(p["total_wickets"]),
                p.get("availability_status", "Available"),
            ]
            for c_idx, v in enumerate(vals):
                it = QtWidgets.QTableWidgetItem(v)
                if c_idx != 1:
                    it.setTextAlignment(QtCore.Qt.AlignCenter)
                self.table.setItem(idx, c_idx, it)
        if self.filtered_players:
            self.table.selectRow(0)
        else:
            self.lbl_p_info.setText("No players match your selected category or search filter.")

    def _on_row_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self.filtered_players):
            return
        p = self.filtered_players[row]
        self.lbl_p_avatar.setPixmap(
            create_player_avatar(
                p["name"],
                p["country_team"],
                p.get("jersey_number", 1),
                76,
                p.get("photo_path", ""),
            )
        )
        cat_name = CATEGORY_DISPLAY_NAMES.get(p["role"], p["role"])
        self.lbl_p_info.setText(
            f"<b style='font-size:12pt;color:#FFFFFF;'>{p['name']}</b><br>"
            f"<span style='color:#10B981;font-weight:700;'>ID #{p['id']} • {p['role']} ({cat_name}) • {p['country_full']} ({p['country_team']})</span><br><br>"
            f"<b>Credit Value:</b> <span style='color:#FBBF24;'>{p['credits']:.1f} Cr</span><br>"
            f"<b>Availability:</b> {p.get('availability_status', 'Available')}<br>"
            f"<b>Jersey Number:</b> #{p.get('jersey_number', 1)}<br>"
            f"<b>Batting Style:</b> {p.get('batting_style', 'Right-hand bat')}<br>"
            f"<b>Bowling Style:</b> {p.get('bowling_style', 'None')}<br><br>"
            f"<b>Career Matches:</b> {p['matches_played']}<br>"
            f"<b>Career Runs:</b> {p['total_runs']} (Avg {p['batting_avg']:.1f}, SR {p['strike_rate']:.1f})<br>"
            f"<b>Career Wickets:</b> {p['total_wickets']}"
        )
