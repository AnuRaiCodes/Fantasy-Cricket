"""
Leaderboard Page showing Global, Match-wise, and Contest-wise rankings.
"""

from typing import Optional

from PyQt5 import QtCore, QtGui, QtWidgets

from database import DatabaseManager


class LeaderboardPage(QtWidgets.QWidget):
    """Displays Global, Match-wise, and Contest-wise participant rankings."""

    def __init__(self, db: DatabaseManager) -> None:
        super().__init__()
        self.db = db
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Leaderboard")
        title.setProperty("class", "PageTitle")
        top.addWidget(title)
        top.addStretch(1)

        top.addWidget(QtWidgets.QLabel("Mode:"))
        self.combo_mode = QtWidgets.QComboBox()
        self.combo_mode.addItem("Global Leaderboard", "GLOBAL")
        self.combo_mode.addItem("Match-wise Leaderboard", "MATCH")
        self.combo_mode.addItem("Contest-wise Leaderboard", "CONTEST")
        self.combo_mode.currentIndexChanged.connect(self._on_mode_changed)
        top.addWidget(self.combo_mode)

        self.combo_scope = QtWidgets.QComboBox()
        self.combo_scope.setMinimumWidth(280)
        self.combo_scope.currentIndexChanged.connect(self._render_table)
        top.addWidget(self.combo_scope)

        self.btn_refresh = QtWidgets.QPushButton("↻ Refresh")
        self.btn_refresh.setProperty("class", "SecondaryBtn")
        self.btn_refresh.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.refresh_data)
        top.addWidget(self.btn_refresh)
        layout.addLayout(top)

        # User Highlight Card
        self.user_rank_banner = QtWidgets.QFrame()
        self.user_rank_banner.setProperty("class", "HighlightCard")
        ub_lay = QtWidgets.QHBoxLayout(self.user_rank_banner)
        ub_lay.setContentsMargins(16, 12, 16, 12)
        self.lbl_user_standing = QtWidgets.QLabel("Your Current Standing")
        self.lbl_user_standing.setStyleSheet("font-size: 11pt; font-weight: 700; color: #FFFFFF;")
        ub_lay.addWidget(self.lbl_user_standing)
        layout.addWidget(self.user_rank_banner)

        self.table = QtWidgets.QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Rank", "Username", "Team Name", "Match Details", "Total Points"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table, 1)

    def _on_mode_changed(self) -> None:
        self._populate_scope_dropdown()
        self._render_table()

    def _populate_scope_dropdown(self, target_id: Optional[int] = None) -> None:
        mode = self.combo_mode.currentData()
        self.combo_scope.blockSignals(True)
        prev = target_id if target_id is not None else self.combo_scope.currentData()
        self.combo_scope.clear()

        if mode == "GLOBAL":
            self.combo_scope.addItem("All Matches Cumulative Standings", None)
            self.combo_scope.setEnabled(False)
        elif mode == "MATCH":
            self.combo_scope.setEnabled(True)
            for m in self.db.get_matches("ALL"):
                self.combo_scope.addItem(
                    f"{m['team_a']} vs {m['team_b']} — {m['title']} ({m['status']})", m["id"]
                )
        else:
            self.combo_scope.setEnabled(True)
            for c in self.db.get_contests():
                self.combo_scope.addItem(
                    f"{c['name']} — {c['team_a']}v{c['team_b']} ({c['match_status']})", c["id"]
                )

        if prev is not None:
            idx = self.combo_scope.findData(prev)
            if idx >= 0:
                self.combo_scope.setCurrentIndex(idx)
        self.combo_scope.blockSignals(False)

    def select_match(self, match_id: int) -> None:
        """Jump straight to Match-wise Leaderboard for match_id."""
        self.combo_mode.blockSignals(True)
        self.combo_mode.setCurrentIndex(1)
        self.combo_mode.blockSignals(False)
        self._populate_scope_dropdown(target_id=match_id)
        self._render_table()

    def select_contest(self, contest_id: int) -> None:
        """Jump straight to Contest-wise Leaderboard for contest_id."""
        self.combo_mode.blockSignals(True)
        self.combo_mode.setCurrentIndex(2)
        self.combo_mode.blockSignals(False)
        self._populate_scope_dropdown(target_id=contest_id)
        self._render_table()

    def refresh_data(self) -> None:
        self._populate_scope_dropdown()
        self._render_table()

    def _render_table(self) -> None:
        user = self.db.get_current_user()
        mode = self.combo_mode.currentData()
        scope_id = self.combo_scope.currentData()

        if mode == "MATCH" and scope_id is not None:
            rows = self.db.get_leaderboard(match_id=scope_id, current_user_id=user["id"])
        elif mode == "CONTEST" and scope_id is not None:
            rows = self.db.get_leaderboard(contest_id=scope_id, current_user_id=user["id"])
        else:
            rows = self.db.get_leaderboard(current_user_id=user["id"])

        self.table.setRowCount(len(rows))
        user_ranks = []

        for r_idx, entry in enumerate(rows):
            rank_num = entry["rank"]
            medal = (
                "🥇 #1"
                if rank_num == 1
                else ("🥈 #2" if rank_num == 2 else ("🥉 #3" if rank_num == 3 else f"#{rank_num}"))
            )
            uname = f"{entry['username']} (You)" if entry["is_current_user"] else entry["username"]
            if entry["is_current_user"]:
                user_ranks.append((rank_num, entry["points"]))

            match_detail = entry.get("match_teams") or entry.get("match_title", "All Matches")
            if entry.get("match_title") and entry.get("match_teams"):
                match_detail = f"{entry['match_teams']} ({entry['match_title']})"

            items = [
                QtWidgets.QTableWidgetItem(medal),
                QtWidgets.QTableWidgetItem(uname),
                QtWidgets.QTableWidgetItem(entry["team_name"]),
                QtWidgets.QTableWidgetItem(match_detail),
                QtWidgets.QTableWidgetItem(f"{entry['points']:.1f}"),
            ]
            for col_idx, item in enumerate(items):
                item.setTextAlignment(QtCore.Qt.AlignCenter)
                if entry["is_current_user"]:
                    item.setBackground(QtGui.QColor("#065F46"))
                    item.setForeground(QtGui.QColor("#FFFFFF"))
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                self.table.setItem(r_idx, col_idx, item)

        if user_ranks:
            best_rank, best_pts = user_ranks[0]
            self.lbl_user_standing.setText(
                f"Your Rank: #{best_rank}  •  Fantasy Points: {best_pts:.1f}  •  Manager: {user['username']}"
            )
        else:
            self.lbl_user_standing.setText(
                f"You do not have an entry in this leaderboard scope yet ({user['username']})."
            )
