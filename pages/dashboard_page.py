"""
Home Dashboard Page for the Fantasy Cricket Application.
"""

from typing import Callable, Dict, List, Optional

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_app_logo
from database import DatabaseManager
from pages.widgets import MatchCard


class DashboardPage(QtWidgets.QWidget):
    """Home dashboard showing welcome info, stats, match cards, notifications, and leaderboard preview."""

    def __init__(
        self,
        db: DatabaseManager,
        navigate_to: Callable[[str], None],
        on_view_match: Callable[[int], None],
        on_create_team: Callable[[int], None],
        on_view_players: Optional[Callable[[int], None]] = None,
        on_view_leaderboard: Optional[Callable[[int], None]] = None,
    ) -> None:
        super().__init__()
        self.db = db
        self.navigate_to = navigate_to
        self.on_view_match = on_view_match
        self.on_create_team = on_create_team
        self.on_view_players = on_view_players or on_view_match
        self.on_view_leaderboard = on_view_leaderboard or (lambda _mid: navigate_to("leaderboard"))
        self.match_cards: List[MatchCard] = []
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        container = QtWidgets.QWidget()
        scroll.setWidget(container)
        self.main_layout = QtWidgets.QVBoxLayout(container)
        self.main_layout.setContentsMargins(24, 20, 24, 24)
        self.main_layout.setSpacing(16)

        # 1. Hero Banner + Welcome Message + Quick Action Buttons
        hero = QtWidgets.QFrame()
        hero.setProperty("class", "HighlightCard")
        hero_layout = QtWidgets.QHBoxLayout(hero)
        hero_layout.setContentsMargins(20, 18, 20, 18)
        hero_layout.setSpacing(16)

        logo_lbl = QtWidgets.QLabel()
        logo_lbl.setPixmap(create_app_logo(58))
        hero_layout.addWidget(logo_lbl)

        hero_text = QtWidgets.QVBoxLayout()
        self.lbl_welcome = QtWidgets.QLabel("Welcome to Fantasy Cricket Arena!")
        self.lbl_welcome.setStyleSheet("color: #FFFFFF; font-size: 18pt; font-weight: 800;")
        self.lbl_user_sub = QtWidgets.QLabel(
            "Build your dream 11-player XI, pick your Captain (2x) & Vice-Captain (1.5x), "
            "join virtual contests, and climb the live leaderboard."
        )
        self.lbl_user_sub.setStyleSheet("color: #CBD5E1; font-size: 9.5pt;")
        self.lbl_user_sub.setWordWrap(True)
        hero_text.addWidget(self.lbl_welcome)
        hero_text.addWidget(self.lbl_user_sub)
        hero_layout.addLayout(hero_text, 1)

        actions_col = QtWidgets.QHBoxLayout()
        actions_col.setSpacing(8)
        self.btn_quick_create = QtWidgets.QPushButton("+ Create Team")
        self.btn_quick_create.setProperty("class", "PrimaryBtn")
        self.btn_quick_create.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_quick_create.clicked.connect(lambda: self.on_create_team(0))

        self.btn_quick_teams = QtWidgets.QPushButton("My Teams")
        self.btn_quick_teams.setProperty("class", "SecondaryBtn")
        self.btn_quick_teams.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_quick_teams.clicked.connect(lambda: self.navigate_to("my_teams"))

        self.btn_quick_contests = QtWidgets.QPushButton("My Contests")
        self.btn_quick_contests.setProperty("class", "SecondaryBtn")
        self.btn_quick_contests.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_quick_contests.clicked.connect(lambda: self.navigate_to("contests"))

        self.btn_quick_calc = QtWidgets.QPushButton("Points Calculator")
        self.btn_quick_calc.setProperty("class", "SecondaryBtn")
        self.btn_quick_calc.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_quick_calc.clicked.connect(lambda: self.navigate_to("points_calc"))

        actions_col.addWidget(self.btn_quick_create)
        actions_col.addWidget(self.btn_quick_teams)
        actions_col.addWidget(self.btn_quick_contests)
        actions_col.addWidget(self.btn_quick_calc)
        hero_layout.addLayout(actions_col)
        self.main_layout.addWidget(hero)

        # 2. Summary Stats Row
        stats_row = QtWidgets.QHBoxLayout()
        stats_row.setSpacing(12)
        self.stat_credits = self._make_stat_tile("Virtual Credits", "500")
        self.stat_teams = self._make_stat_tile("My Teams", "0")
        self.stat_contests = self._make_stat_tile("My Contests", "0")
        self.stat_matches = self._make_stat_tile("Matches Played", "0")
        self.stat_points = self._make_stat_tile("Total Fantasy Points", "0")
        for tile in (
            self.stat_credits[0],
            self.stat_teams[0],
            self.stat_contests[0],
            self.stat_matches[0],
            self.stat_points[0],
        ):
            stats_row.addWidget(tile)
        self.main_layout.addLayout(stats_row)

        # 3. Notifications Strip
        notif_bar = QtWidgets.QFrame()
        notif_bar.setProperty("class", "PanelBox")
        nb_lay = QtWidgets.QHBoxLayout(notif_bar)
        nb_lay.setContentsMargins(14, 10, 14, 10)
        self.lbl_notif_preview = QtWidgets.QLabel("Notifications: Checking updates...")
        self.lbl_notif_preview.setStyleSheet("color: #E2E8F0; font-size: 9.5pt;")
        nb_lay.addWidget(self.lbl_notif_preview, 1)

        self.btn_open_notifs = QtWidgets.QPushButton("View Notifications")
        self.btn_open_notifs.setProperty("class", "SecondaryBtn")
        self.btn_open_notifs.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_open_notifs.clicked.connect(lambda: self.navigate_to("notifications"))
        nb_lay.addWidget(self.btn_open_notifs)
        self.main_layout.addWidget(notif_bar)

        # 4. Matches Section with Filter Tabs (All / Live / Upcoming / Completed)
        matches_header = QtWidgets.QHBoxLayout()
        m_title = QtWidgets.QLabel("Matches Centre (Upcoming, Live & Completed)")
        m_title.setProperty("class", "SectionTitle")
        matches_header.addWidget(m_title)
        matches_header.addStretch(1)

        self.filter_group = QtWidgets.QButtonGroup(self)
        self.filter_buttons: Dict[str, QtWidgets.QPushButton] = {}
        for status_key, label in (
            ("ALL", "All"),
            ("LIVE", "Live"),
            ("UPCOMING", "Upcoming"),
            ("COMPLETED", "Completed"),
        ):
            btn = QtWidgets.QPushButton(label)
            btn.setCheckable(True)
            btn.setProperty("class", "FilterTab")
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            if status_key == "ALL":
                btn.setChecked(True)
            btn.clicked.connect(lambda _, k=status_key: self._render_matches(k))
            self.filter_group.addButton(btn)
            self.filter_buttons[status_key] = btn
            matches_header.addWidget(btn)

        self.main_layout.addLayout(matches_header)

        self.matches_grid = QtWidgets.QGridLayout()
        self.matches_grid.setSpacing(14)
        self.main_layout.addLayout(self.matches_grid)

        # 5. Points & Leaderboard Preview
        lb_header = QtWidgets.QHBoxLayout()
        lb_title = QtWidgets.QLabel("Leaderboard Preview")
        lb_title.setProperty("class", "SectionTitle")
        lb_header.addWidget(lb_title)
        lb_header.addStretch(1)

        self.btn_view_lb = QtWidgets.QPushButton("Full Leaderboard →")
        self.btn_view_lb.setProperty("class", "SecondaryBtn")
        self.btn_view_lb.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_view_lb.clicked.connect(lambda: self.navigate_to("leaderboard"))
        lb_header.addWidget(self.btn_view_lb)
        self.main_layout.addLayout(lb_header)

        self.lb_table = QtWidgets.QTableWidget(0, 4)
        self.lb_table.setHorizontalHeaderLabels(["Rank", "Manager", "Top Team", "Total Points"])
        self.lb_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.lb_table.verticalHeader().setVisible(False)
        self.lb_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.lb_table.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        self.lb_table.setMinimumHeight(210)
        self.main_layout.addWidget(self.lb_table)

    def _make_stat_tile(self, label_text: str, value_text: str):
        frame = QtWidgets.QFrame()
        frame.setProperty("class", "Card")
        lay = QtWidgets.QVBoxLayout(frame)
        lay.setContentsMargins(14, 12, 14, 12)
        lbl = QtWidgets.QLabel(label_text)
        lbl.setProperty("class", "Muted")
        val = QtWidgets.QLabel(value_text)
        val.setProperty("class", "StatValue")
        lay.addWidget(lbl)
        lay.addWidget(val)
        return frame, val

    def refresh_data(self) -> None:
        """Reload dashboard welcome, stats, notifications, matches, and leaderboard preview."""
        user = self.db.get_current_user()
        summary = self.db.get_user_stats_summary(user["id"])

        role_txt = "Admin" if user.get("role") == "admin" else "Manager"
        self.lbl_welcome.setText(f"Welcome back, {user['display_name']}!")
        self.lbl_user_sub.setText(
            f"@{user['username']} ({role_txt})  •  Favorite Team: {user['favorite_team']}  •  "
            f"All match fixtures marked SIMULATED are demonstration records."
        )

        self.stat_credits[1].setText(str(user["virtual_credits"]))
        self.stat_teams[1].setText(str(summary["teams_created"]))
        self.stat_contests[1].setText(str(summary["contests_joined"]))
        self.stat_matches[1].setText(str(summary["matches_played"]))
        self.stat_points[1].setText(f"{summary['total_points']:.1f}")

        notifs = self.db.get_notifications(user["id"])
        unread = sum(1 for n in notifs if not n["is_read"])
        if notifs:
            latest = notifs[0]
            self.lbl_notif_preview.setText(
                f"🔔 <b>{unread} Unread</b>  •  Latest: <b>{latest['title']}</b> — {latest['message']}"
            )
        else:
            self.lbl_notif_preview.setText("🔔 No notifications yet.")

        active_filter = "ALL"
        for k, btn in self.filter_buttons.items():
            if btn.isChecked():
                active_filter = k
                break
        self._render_matches(active_filter)
        self._render_leaderboard_preview(user["id"])

    def _render_matches(self, status_filter: str) -> None:
        while self.matches_grid.count():
            item = self.matches_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.match_cards.clear()

        matches = self.db.get_matches(status_filter)
        if not matches:
            empty = QtWidgets.QLabel("No matches found in this category.")
            empty.setProperty("class", "Muted")
            self.matches_grid.addWidget(empty, 0, 0)
            return

        cols = 2
        for idx, m in enumerate(matches):
            card = MatchCard(
                m,
                on_view_match=self.on_view_match,
                on_create_team=self.on_create_team,
                on_view_players=self.on_view_players,
                on_view_leaderboard=self.on_view_leaderboard,
            )
            self.match_cards.append(card)
            self.matches_grid.addWidget(card, idx // cols, idx % cols)

    def _render_leaderboard_preview(self, current_user_id: int) -> None:
        rows = self.db.get_leaderboard(match_id=None, current_user_id=current_user_id)
        self.lb_table.setRowCount(len(rows))
        for r_idx, entry in enumerate(rows):
            rank_item = QtWidgets.QTableWidgetItem(f"#{entry['rank']}")
            user_label = (
                f"{entry['username']} (You)"
                if entry["is_current_user"]
                else entry["username"]
            )
            user_item = QtWidgets.QTableWidgetItem(user_label)
            team_item = QtWidgets.QTableWidgetItem(entry["team_name"])
            pts_item = QtWidgets.QTableWidgetItem(f"{entry['points']:.1f}")

            for col_idx, item in enumerate((rank_item, user_item, team_item, pts_item)):
                item.setTextAlignment(QtCore.Qt.AlignCenter)
                if entry["is_current_user"]:
                    item.setBackground(QtCore.Qt.darkGreen)
                self.lb_table.setItem(r_idx, col_idx, item)

    def tick_countdowns(self) -> None:
        """Update upcoming countdown clocks every second."""
        for card in self.match_cards:
            card.refresh_countdown()
