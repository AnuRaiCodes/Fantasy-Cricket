"""
Match Centre & Match Details Page (Upcoming, Live, Completed + Squad & Scorecard + Cricket Teams).
"""

from typing import Callable, Dict, List, Optional

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_team_logo, format_countdown
from database import DatabaseManager
from pages.widgets import MatchCard
from score_calculator import format_overs


class MatchesPage(QtWidgets.QWidget):
    """Displays categorized matches, cricket teams overview, and match squad/scorecard."""

    def __init__(
        self,
        db: DatabaseManager,
        on_create_team: Callable[[int], None],
        on_live_updated: Callable[[], None],
        on_view_leaderboard: Optional[Callable[[int], None]] = None,
        on_view_players_filter: Optional[Callable[[str, str], None]] = None,
    ) -> None:
        super().__init__()
        self.db = db
        self.on_create_team = on_create_team
        self.on_live_updated = on_live_updated
        self.on_view_leaderboard = on_view_leaderboard
        self.on_view_players_filter = on_view_players_filter
        self.match_cards: List[MatchCard] = []
        self.active_match_id: Optional[int] = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.stack = QtWidgets.QStackedWidget()
        root.addWidget(self.stack)

        # ---- Page 0: Matches List + Participating Cricket Teams ----
        list_page = QtWidgets.QWidget()
        lp_lay = QtWidgets.QVBoxLayout(list_page)
        lp_lay.setContentsMargins(24, 20, 24, 20)
        lp_lay.setSpacing(14)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Match Centre")
        title.setProperty("class", "PageTitle")
        top.addWidget(title)
        top.addStretch(1)

        self.filter_group = QtWidgets.QButtonGroup(self)
        self.filter_buttons: Dict[str, QtWidgets.QPushButton] = {}
        for key, label in (
            ("ALL", "All Matches"),
            ("UPCOMING", "Upcoming Matches"),
            ("LIVE", "Live Matches"),
            ("COMPLETED", "Completed Matches"),
        ):
            btn = QtWidgets.QPushButton(label)
            btn.setCheckable(True)
            btn.setProperty("class", "FilterTab")
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            if key == "ALL":
                btn.setChecked(True)
            btn.clicked.connect(lambda _, k=key: self._render_match_cards(k))
            self.filter_group.addButton(btn)
            self.filter_buttons[key] = btn
            top.addWidget(btn)

        self.btn_cricket_teams = QtWidgets.QPushButton("Cricket Teams")
        self.btn_cricket_teams.setProperty("class", "SecondaryBtn")
        self.btn_cricket_teams.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_cricket_teams.clicked.connect(self._open_cricket_teams_view)
        top.addWidget(self.btn_cricket_teams)
        lp_lay.addLayout(top)

        note = QtWidgets.QLabel(
            "Data Source Notice: Matches tagged SIMULATED use local demonstration fixtures & stats; "
            "live over simulation updates SQLite scores and recalculates all fantasy points."
        )
        note.setProperty("class", "Muted")
        note.setWordWrap(True)
        lp_lay.addWidget(note)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        self.cards_container = QtWidgets.QWidget()
        self.cards_grid = QtWidgets.QGridLayout(self.cards_container)
        self.cards_grid.setSpacing(14)
        scroll.setWidget(self.cards_container)
        lp_lay.addWidget(scroll, 1)

        self.stack.addWidget(list_page)

        # ---- Page 1: Match Details & Squad Scorecard ----
        detail_page = QtWidgets.QWidget()
        dp_lay = QtWidgets.QVBoxLayout(detail_page)
        dp_lay.setContentsMargins(24, 18, 24, 20)
        dp_lay.setSpacing(12)

        nav_row = QtWidgets.QHBoxLayout()
        self.btn_back_matches = QtWidgets.QPushButton("← Back to Matches")
        self.btn_back_matches.setProperty("class", "SecondaryBtn")
        self.btn_back_matches.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_back_matches.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        nav_row.addWidget(self.btn_back_matches)

        self.lbl_detail_header = QtWidgets.QLabel("Match Details")
        self.lbl_detail_header.setProperty("class", "PageTitle")
        nav_row.addWidget(self.lbl_detail_header)
        nav_row.addStretch(1)

        self.btn_detail_lb = QtWidgets.QPushButton("View Leaderboard")
        self.btn_detail_lb.setProperty("class", "SecondaryBtn")
        self.btn_detail_lb.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_detail_lb.clicked.connect(self._open_match_leaderboard)
        nav_row.addWidget(self.btn_detail_lb)

        self.btn_sim_over = QtWidgets.QPushButton("⚡ Simulate Live Over")
        self.btn_sim_over.setProperty("class", "PrimaryBtn")
        self.btn_sim_over.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_sim_over.clicked.connect(self._simulate_over)
        nav_row.addWidget(self.btn_sim_over)

        self.btn_detail_create = QtWidgets.QPushButton("+ Create Team for Match")
        self.btn_detail_create.setProperty("class", "PrimaryBtn")
        self.btn_detail_create.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_detail_create.clicked.connect(self._create_team_for_active_match)
        nav_row.addWidget(self.btn_detail_create)
        dp_lay.addLayout(nav_row)

        # Match summary banner
        self.detail_banner = QtWidgets.QFrame()
        self.detail_banner.setProperty("class", "HighlightCard")
        db_lay = QtWidgets.QHBoxLayout(self.detail_banner)
        db_lay.setContentsMargins(16, 12, 16, 12)
        db_lay.setSpacing(14)

        self.lbl_logo_a = QtWidgets.QLabel()
        self.lbl_logo_b = QtWidgets.QLabel()
        self.lbl_banner_info = QtWidgets.QLabel()
        self.lbl_banner_info.setWordWrap(True)
        self.lbl_banner_status = QtWidgets.QLabel()

        db_lay.addWidget(self.lbl_logo_a)
        db_lay.addWidget(self.lbl_banner_info, 1)
        db_lay.addWidget(self.lbl_banner_status)
        db_lay.addWidget(self.lbl_logo_b)
        dp_lay.addWidget(self.detail_banner)

        self.lbl_live_event = QtWidgets.QLabel("")
        self.lbl_live_event.setStyleSheet("color: #10B981; font-weight: 700;")
        dp_lay.addWidget(self.lbl_live_event)

        squad_lbl = QtWidgets.QLabel("Match Squads & Fantasy Points Scorecard")
        squad_lbl.setProperty("class", "SectionTitle")
        dp_lay.addWidget(squad_lbl)

        self.squad_table = QtWidgets.QTableWidget(0, 10)
        self.squad_table.setHorizontalHeaderLabels(
            [
                "Player",
                "Team",
                "Role",
                "Credits",
                "Runs (B)",
                "4s / 6s",
                "Overs (M)",
                "Wkts (RC)",
                "Ct / St / RO",
                "Fantasy Pts",
            ]
        )
        self.squad_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.squad_table.verticalHeader().setVisible(False)
        self.squad_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.squad_table.setAlternatingRowColors(True)
        dp_lay.addWidget(self.squad_table, 1)

        self.stack.addWidget(detail_page)

        # ---- Page 2: Participating Cricket Teams View ----
        teams_page = QtWidgets.QWidget()
        tp_lay = QtWidgets.QVBoxLayout(teams_page)
        tp_lay.setContentsMargins(24, 20, 24, 20)
        tp_lay.setSpacing(14)

        tp_top = QtWidgets.QHBoxLayout()
        btn_back_ct = QtWidgets.QPushButton("← Back to Matches")
        btn_back_ct.setProperty("class", "SecondaryBtn")
        btn_back_ct.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        tp_top.addWidget(btn_back_ct)
        ct_title = QtWidgets.QLabel("Cricket Team Management & Rosters")
        ct_title.setProperty("class", "PageTitle")
        tp_top.addWidget(ct_title)
        tp_top.addStretch(1)
        tp_lay.addLayout(tp_top)

        ct_scroll = QtWidgets.QScrollArea()
        ct_scroll.setWidgetResizable(True)
        self.ct_container = QtWidgets.QWidget()
        self.ct_grid = QtWidgets.QGridLayout(self.ct_container)
        self.ct_grid.setSpacing(14)
        ct_scroll.setWidget(self.ct_container)
        tp_lay.addWidget(ct_scroll, 1)

        self.stack.addWidget(teams_page)

    def refresh_data(self) -> None:
        """Refresh match list and active detail view if open."""
        active_filter = "ALL"
        for k, btn in self.filter_buttons.items():
            if btn.isChecked():
                active_filter = k
                break
        self._render_match_cards(active_filter)

        if self.stack.currentIndex() == 1 and self.active_match_id is not None:
            self.open_match_details(self.active_match_id)
        elif self.stack.currentIndex() == 2:
            self._open_cricket_teams_view()

    def _render_match_cards(self, status_filter: str) -> None:
        while self.cards_grid.count():
            item = self.cards_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.match_cards.clear()

        matches = self.db.get_matches(status_filter)
        if not matches:
            empty = QtWidgets.QLabel("No matches found in this status category.")
            empty.setProperty("class", "Muted")
            self.cards_grid.addWidget(empty, 0, 0)
            return

        for idx, m in enumerate(matches):
            card = MatchCard(
                m,
                on_view_match=self.open_match_details,
                on_create_team=self.on_create_team,
                on_view_players=self.open_match_details,
                on_view_leaderboard=self.on_view_leaderboard,
            )
            self.match_cards.append(card)
            self.cards_grid.addWidget(card, idx // 2, idx % 2)

    def open_match_details(self, match_id: int) -> None:
        """Open the Match Details & Scorecard screen for match_id."""
        m = self.db.get_match(match_id)
        if not m:
            return
        self.active_match_id = match_id
        self.stack.setCurrentIndex(1)

        self.lbl_detail_header.setText(f"Match #{m['id']}: {m['team_a']} vs {m['team_b']} — {m['title']}")
        self.lbl_logo_a.setPixmap(create_team_logo(m["team_a"], 48))
        self.lbl_logo_b.setPixmap(create_team_logo(m["team_b"], 48))

        countdown = format_countdown(m["match_date"], m["status"])
        self.lbl_banner_info.setText(
            f"<b style='font-size:12pt;color:#FFFFFF;'>{m['team_a_full']} vs {m['team_b_full']}</b> "
            f"<span style='color:#38BDF8;font-weight:700;'>({m.get('match_format', 'T20')} • {m.get('data_source', 'SIMULATED')})</span><br>"
            f"<span style='color:#CBD5E1;'>{m['venue']}  •  {countdown}</span><br>"
            f"<span style='color:#10B981;font-weight:700;'>{m['summary']}</span>"
        )

        self.lbl_banner_status.setText(m["status"])
        if m["status"] == "LIVE":
            self.lbl_banner_status.setProperty("class", "BadgeLive")
        elif m["status"] == "UPCOMING":
            self.lbl_banner_status.setProperty("class", "BadgeUpcoming")
        else:
            self.lbl_banner_status.setProperty("class", "BadgeCompleted")
        self.lbl_banner_status.style().unpolish(self.lbl_banner_status)
        self.lbl_banner_status.style().polish(self.lbl_banner_status)

        self.btn_sim_over.setVisible(m["status"] == "LIVE")
        self.btn_detail_create.setEnabled(m["status"] == "UPCOMING")
        self.btn_detail_create.setText(
            "+ Create Team for Match" if m["status"] == "UPCOMING" else "Team Creation Locked"
        )

        squad = self.db.get_match_squad(match_id)
        self.squad_table.setRowCount(len(squad))
        for idx, p in enumerate(squad):
            vals = [
                p["name"],
                p["country_team"],
                p["role"],
                f"{p['credits']:.1f}",
                f"{p['runs']} ({p['balls_faced']})",
                f"{p['fours']} / {p['sixes']}",
                f"{format_overs(p['balls_bowled'])} ({p['maidens']})",
                f"{p['wickets']} ({p['runs_conceded']})",
                f"{p['catches']} / {p['stumpings']} / {p['run_outs']}",
                f"{p['fantasy_points']:.1f}",
            ]
            for col_idx, val in enumerate(vals):
                item = QtWidgets.QTableWidgetItem(val)
                if col_idx > 0:
                    item.setTextAlignment(QtCore.Qt.AlignCenter)
                if col_idx == 9:
                    item.setForeground(QtCore.Qt.green)
                self.squad_table.setItem(idx, col_idx, item)

    def _open_cricket_teams_view(self) -> None:
        self.stack.setCurrentIndex(2)
        while self.ct_grid.count():
            item = self.ct_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        teams = self.db.get_cricket_teams()
        all_players = self.db.get_all_players()
        for idx, t in enumerate(teams):
            roster = [p for p in all_players if p["country_team"] == t["code"]]
            card = QtWidgets.QFrame()
            card.setProperty("class", "Card")
            c_lay = QtWidgets.QHBoxLayout(card)
            c_lay.setContentsMargins(16, 14, 16, 14)
            c_lay.setSpacing(14)

            logo = QtWidgets.QLabel()
            logo.setPixmap(create_team_logo(t["code"], 52))
            c_lay.addWidget(logo)

            info = QtWidgets.QLabel(
                f"<b style='font-size:12pt;color:#FFFFFF;'>{t['name']} ({t['code']})</b><br>"
                f"<span style='color:#94A3B8;'>Country: {t['country']} • Players in DB: {len(roster)} • "
                f"{'Active' if t['is_active'] else 'Inactive'}</span>"
            )
            c_lay.addWidget(info, 1)

            if self.on_view_players_filter:
                btn_roster = QtWidgets.QPushButton("View Squad")
                btn_roster.setProperty("class", "SecondaryBtn")
                btn_roster.clicked.connect(
                    lambda _, code=t["code"]: self.on_view_players_filter("ALL", code)
                )
                c_lay.addWidget(btn_roster)

            self.ct_grid.addWidget(card, idx // 2, idx % 2)

    def _open_match_leaderboard(self) -> None:
        if self.active_match_id is not None and self.on_view_leaderboard:
            self.on_view_leaderboard(self.active_match_id)

    def _create_team_for_active_match(self) -> None:
        if self.active_match_id is not None:
            self.on_create_team(self.active_match_id)

    def _simulate_over(self) -> None:
        if self.active_match_id is None:
            return
        ok, msg = self.db.simulate_live_match_over(self.active_match_id)
        if ok:
            self.lbl_live_event.setText(f"Latest Live Event: {msg} (All Fantasy Points & Rankings Updated!)")
            self.open_match_details(self.active_match_id)
            self.on_live_updated()
        else:
            QtWidgets.QMessageBox.warning(self, "Simulation", msg)

    def tick_countdowns(self) -> None:
        """Update upcoming match countdown clocks."""
        for card in self.match_cards:
            card.refresh_countdown()
