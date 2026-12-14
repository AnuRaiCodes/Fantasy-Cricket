"""
Contests & My Contests Page (Virtual Credits & Virtual Prize Points Only).
"""

from typing import Callable, Dict, Optional

from PyQt5 import QtCore, QtWidgets

from database import DatabaseManager


class ContestDetailsDialog(QtWidgets.QDialog):
    """Modal showing contest rules, virtual rewards, and all contest participants."""

    def __init__(
        self, details: Dict, parent: Optional[QtWidgets.QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.details = details
        self.setWindowTitle(f"Contest Details — {details['name']}")
        self.setMinimumSize(680, 520)
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)

        banner = QtWidgets.QFrame()
        banner.setProperty("class", "HighlightCard")
        b_lay = QtWidgets.QVBoxLayout(banner)
        b_lay.setContentsMargins(16, 14, 16, 14)

        b_lay.addWidget(
            QtWidgets.QLabel(
                f"<b style='font-size:14pt;color:#FFFFFF;'>{self.details['name']}</b> "
                f"<span style='color:#10B981;font-weight:700;'>({self.details.get('contest_type', 'Virtual League')})</span>"
            )
        )
        entry_txt = "FREE" if self.details["entry_credits"] == 0 else f"{self.details['entry_credits']} Virtual Credits"
        b_lay.addWidget(
            QtWidgets.QLabel(
                f"Match: <b>{self.details['team_a']} vs {self.details['team_b']}</b> ({self.details['match_title']} • {self.details['match_status']})<br>"
                f"Entry Requirement: <b>{entry_txt}</b>  |  Virtual Reward Pool: <b style='color:#FBBF24;'>{self.details['prize_points']} Virtual Points</b><br>"
                f"Spots: <b>{self.details['participants_count']} / {self.details['max_spots']}</b>  |  Status: <b>{self.details.get('status', 'OPEN')}</b>"
            )
        )
        if self.details.get("description"):
            desc = QtWidgets.QLabel(self.details["description"])
            desc.setProperty("class", "Muted")
            desc.setWordWrap(True)
            b_lay.addWidget(desc)
        lay.addWidget(banner)

        lbl = QtWidgets.QLabel(f"Contest Participants ({len(self.details['participants'])})")
        lbl.setProperty("class", "SectionTitle")
        lay.addWidget(lbl)

        table = QtWidgets.QTableWidget(len(self.details["participants"]), 4)
        table.setHorizontalHeaderLabels(["Rank", "Manager", "Entered Team", "Points"])
        table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        table.setAlternatingRowColors(True)

        for idx, p in enumerate(self.details["participants"]):
            items = [
                QtWidgets.QTableWidgetItem(f"#{idx + 1}"),
                QtWidgets.QTableWidgetItem(f"{p['display_name']} (@{p['username']})"),
                QtWidgets.QTableWidgetItem(p["team_name"]),
                QtWidgets.QTableWidgetItem(f"{p['total_points']:.1f}"),
            ]
            for c_idx, it in enumerate(items):
                it.setTextAlignment(QtCore.Qt.AlignCenter)
                table.setItem(idx, c_idx, it)
        lay.addWidget(table, 1)

        btn_close = QtWidgets.QPushButton("Close")
        btn_close.setProperty("class", "PrimaryBtn")
        btn_close.clicked.connect(self.accept)
        lay.addWidget(btn_close, 0, QtCore.Qt.AlignRight)


class ContestsPage(QtWidgets.QWidget):
    """Displays available contests, contest details/participants, and user's joined contests."""

    def __init__(
        self,
        db: DatabaseManager,
        on_create_team: Callable[[int], None],
        on_contest_joined: Callable[[], None],
        on_view_contest_leaderboard: Optional[Callable[[int], None]] = None,
    ) -> None:
        super().__init__()
        self.db = db
        self.on_create_team = on_create_team
        self.on_contest_joined = on_contest_joined
        self.on_view_contest_leaderboard = on_view_contest_leaderboard
        self.active_tab = "AVAILABLE"
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Contests (Virtual Credits & Rewards)")
        title.setProperty("class", "PageTitle")
        top.addWidget(title)
        top.addStretch(1)

        self.btn_tab_all = QtWidgets.QPushButton("Available Contests")
        self.btn_tab_all.setCheckable(True)
        self.btn_tab_all.setChecked(True)
        self.btn_tab_all.setProperty("class", "FilterTab")
        self.btn_tab_all.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_tab_all.clicked.connect(lambda: self._switch_tab("AVAILABLE"))

        self.btn_tab_mine = QtWidgets.QPushButton("Joined Contests")
        self.btn_tab_mine.setCheckable(True)
        self.btn_tab_mine.setProperty("class", "FilterTab")
        self.btn_tab_mine.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_tab_mine.clicked.connect(lambda: self._switch_tab("MY_CONTESTS"))

        tab_grp = QtWidgets.QButtonGroup(self)
        tab_grp.addButton(self.btn_tab_all)
        tab_grp.addButton(self.btn_tab_mine)

        top.addWidget(self.btn_tab_all)
        top.addWidget(self.btn_tab_mine)
        layout.addLayout(top)

        filter_row = QtWidgets.QHBoxLayout()
        self.lbl_balance = QtWidgets.QLabel("Your Virtual Credits: 500")
        self.lbl_balance.setStyleSheet("color: #10B981; font-weight: 700; font-size: 10.5pt;")
        filter_row.addWidget(self.lbl_balance)
        filter_row.addStretch(1)

        filter_row.addWidget(QtWidgets.QLabel("Filter Match:"))
        self.combo_match = QtWidgets.QComboBox()
        self.combo_match.setMinimumWidth(250)
        self.combo_match.currentIndexChanged.connect(self._render_contests)
        filter_row.addWidget(self.combo_match)
        layout.addLayout(filter_row)

        note = QtWidgets.QLabel(
            "Note: All contests use virtual credits and award virtual prize points only (no real-money gambling)."
        )
        note.setProperty("class", "Muted")
        layout.addWidget(note)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        self.container = QtWidgets.QWidget()
        self.cards_layout = QtWidgets.QVBoxLayout(self.container)
        self.cards_layout.setContentsMargins(0, 0, 6, 0)
        self.cards_layout.setSpacing(12)
        scroll.setWidget(self.container)
        layout.addWidget(scroll, 1)

    def _switch_tab(self, tab_key: str) -> None:
        self.active_tab = tab_key
        self.combo_match.setVisible(tab_key == "AVAILABLE")
        self._render_contests()

    def refresh_data(self) -> None:
        user = self.db.get_current_user()
        self.lbl_balance.setText(f"Your Virtual Credits: {user['virtual_credits']}")

        self.combo_match.blockSignals(True)
        prev = self.combo_match.currentData()
        self.combo_match.clear()
        self.combo_match.addItem("All Matches", None)
        for m in self.db.get_matches("ALL"):
            self.combo_match.addItem(
                f"{m['team_a']} vs {m['team_b']} ({m['status']})", m["id"]
            )
        if prev is not None:
            idx = self.combo_match.findData(prev)
            if idx >= 0:
                self.combo_match.setCurrentIndex(idx)
        self.combo_match.blockSignals(False)

        self._render_contests()

    def _render_contests(self) -> None:
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        user = self.db.get_current_user()
        self.lbl_balance.setText(f"Your Virtual Credits: {user['virtual_credits']}")

        if self.active_tab == "MY_CONTESTS":
            joined = self.db.get_user_contests(user["id"])
            if not joined:
                lbl = QtWidgets.QLabel(
                    "You haven't joined any contests yet. Switch to 'Available Contests' to enter!"
                )
                lbl.setProperty("class", "Muted")
                self.cards_layout.addWidget(lbl)
                self.cards_layout.addStretch(1)
                return
            for c in joined:
                self.cards_layout.addWidget(self._build_joined_card(c))
            self.cards_layout.addStretch(1)
            return

        match_id = self.combo_match.currentData()
        contests = self.db.get_contests(match_id=match_id, user_id=user["id"])
        for c in contests:
            self.cards_layout.addWidget(self._build_contest_card(c))
        self.cards_layout.addStretch(1)

    def _build_contest_card(self, c: Dict) -> QtWidgets.QFrame:
        card = QtWidgets.QFrame()
        card.setProperty("class", "HighlightCard" if c["already_joined"] else "Card")
        lay = QtWidgets.QVBoxLayout(card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(8)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel(
            f"<b style='font-size:11.5pt;color:#FFFFFF;'>{c['name']}</b>  "
            f"<span style='color:#94A3B8;'>• {c['team_a']} vs {c['team_b']} ({c['match_title']})</span>"
        )
        top.addWidget(title, 1)

        badge = QtWidgets.QLabel(c["match_status"])
        badge.setProperty(
            "class",
            "BadgeUpcoming" if c["match_status"] == "UPCOMING" else (
                "BadgeLive" if c["match_status"] == "LIVE" else "BadgeCompleted"
            ),
        )
        top.addWidget(badge)
        lay.addLayout(top)

        desc = QtWidgets.QLabel(c["description"])
        desc.setProperty("class", "Muted")
        lay.addWidget(desc)

        mid = QtWidgets.QHBoxLayout()
        entry_txt = "FREE Entry" if c["entry_credits"] == 0 else f"Entry: {c['entry_credits']} Virtual Credits"
        prize_lbl = QtWidgets.QLabel(f"🏆 Virtual Rewards: {c['prize_points']} Virtual Points")
        prize_lbl.setStyleSheet("color: #FBBF24; font-weight: 700;")
        entry_lbl = QtWidgets.QLabel(entry_txt)
        entry_lbl.setStyleSheet("color: #38BDF8; font-weight: 700; padding-left: 16px;")
        spots_lbl = QtWidgets.QLabel(
            f"Participants: {c['participants_count']} / {c['max_spots']}"
        )
        spots_lbl.setStyleSheet("color: #CBD5E1; font-weight: 600;")

        mid.addWidget(prize_lbl)
        mid.addWidget(entry_lbl)
        mid.addStretch(1)
        mid.addWidget(spots_lbl)
        lay.addLayout(mid)

        bar_row = QtWidgets.QHBoxLayout()
        pbar = QtWidgets.QProgressBar()
        pbar.setRange(0, max(1, c["max_spots"]))
        pbar.setValue(min(c["participants_count"], c["max_spots"]))
        pbar.setFormat(f"{c['participants_count']} / {c['max_spots']} Spots Filled")
        bar_row.addWidget(pbar, 1)

        btn_view = QtWidgets.QPushButton("View Contest")
        btn_view.setProperty("class", "SecondaryBtn")
        btn_view.setCursor(QtCore.Qt.PointingHandCursor)
        btn_view.clicked.connect(lambda _, cid=c["id"]: self.view_contest_details(cid))
        bar_row.addWidget(btn_view)

        if self.on_view_contest_leaderboard:
            btn_lb = QtWidgets.QPushButton("View Leaderboard")
            btn_lb.setProperty("class", "SecondaryBtn")
            btn_lb.setCursor(QtCore.Qt.PointingHandCursor)
            btn_lb.clicked.connect(lambda _, cid=c["id"]: self.on_view_contest_leaderboard(cid))
            bar_row.addWidget(btn_lb)

        btn_join = QtWidgets.QPushButton()
        btn_join.setMinimumWidth(155)
        btn_join.setCursor(QtCore.Qt.PointingHandCursor)

        if c["already_joined"]:
            btn_join.setText(f"✓ Joined ({c['joined_team_name']})")
            btn_join.setProperty("class", "SecondaryBtn")
            btn_join.setEnabled(False)
        elif c["match_status"] != "UPCOMING":
            btn_join.setText("Registration Closed")
            btn_join.setProperty("class", "SecondaryBtn")
            btn_join.setEnabled(False)
        else:
            btn_join.setText("Join Contest")
            btn_join.setProperty("class", "PrimaryBtn")
            btn_join.clicked.connect(lambda _, contest=c: self.handle_join_contest(contest))

        bar_row.addWidget(btn_join)
        lay.addLayout(bar_row)
        return card

    def _build_joined_card(self, c: Dict) -> QtWidgets.QFrame:
        card = QtWidgets.QFrame()
        card.setProperty("class", "HighlightCard")
        lay = QtWidgets.QHBoxLayout(card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(12)

        left = QtWidgets.QVBoxLayout()
        left.addWidget(
            QtWidgets.QLabel(
                f"<b style='font-size:11.5pt;color:#FFFFFF;'>{c['name']}</b> — "
                f"<span style='color:#94A3B8;'>{c['team_a']} vs {c['team_b']} ({c['match_status']})</span>"
            )
        )
        left.addWidget(
            QtWidgets.QLabel(
                f"Entered Team: <b style='color:#10B981;'>{c['team_name']}</b>  •  "
                f"Participants: {c['participants_count']} / {c['max_spots']}"
            )
        )
        lay.addLayout(left, 1)

        right = QtWidgets.QLabel(
            f"Rank: <b style='color:#FBBF24;font-size:12pt;'>#{c['current_rank']}</b><br>"
            f"Points: <b style='color:#10B981;font-size:11pt;'>{c['total_points']:.1f}</b>"
        )
        right.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        lay.addWidget(right)

        btn_view = QtWidgets.QPushButton("View Contest")
        btn_view.setProperty("class", "SecondaryBtn")
        btn_view.clicked.connect(lambda _, cid=c["id"]: self.view_contest_details(cid))
        lay.addWidget(btn_view)

        if self.on_view_contest_leaderboard:
            btn_lb = QtWidgets.QPushButton("Leaderboard")
            btn_lb.setProperty("class", "PrimaryBtn")
            btn_lb.clicked.connect(lambda _, cid=c["id"]: self.on_view_contest_leaderboard(cid))
            lay.addWidget(btn_lb)
        return card

    def view_contest_details(self, contest_id: int) -> None:
        details = self.db.get_contest_details(contest_id)
        if details:
            dlg = ContestDetailsDialog(details, self)
            dlg.exec_()

    def handle_join_contest(self, contest: Dict) -> None:
        user = self.db.get_current_user()
        teams = self.db.get_user_teams(user["id"], match_id=contest["match_id"])

        if not teams:
            reply = QtWidgets.QMessageBox.question(
                self,
                "No Team Found",
                f"You don't have a team for {contest['team_a']} vs {contest['team_b']} yet.\n"
                "Would you like to create an 11-player team for this match now?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                QtWidgets.QMessageBox.Yes,
            )
            if reply == QtWidgets.QMessageBox.Yes:
                self.on_create_team(contest["match_id"])
            return

        if len(teams) == 1:
            chosen_team = teams[0]
        else:
            labels = [
                f"{t['name']} (C: {t['captain_name']}, VC: {t['vice_captain_name']})"
                for t in teams
            ]
            selected_label, ok = QtWidgets.QInputDialog.getItem(
                self,
                "Select Team for Contest",
                f"Choose which team to enter in '{contest['name']}':",
                labels,
                0,
                False,
            )
            if not ok:
                return
            chosen_team = teams[labels.index(selected_label)]

        ok, msg = self.db.join_contest(contest["id"], user["id"], chosen_team["id"])
        if ok:
            QtWidgets.QMessageBox.information(self, "Contest Joined", msg)
            self.refresh_data()
            self.on_contest_joined()
        else:
            QtWidgets.QMessageBox.warning(self, "Cannot Join Contest", msg)
