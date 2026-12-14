"""
User Dashboard Page: personal hub for teams, contests, points, and quick actions.
"""

from typing import Callable

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_user_avatar
from database import DatabaseManager, TEAM_FULL_NAMES


class UserDashboardPage(QtWidgets.QWidget):
    """Dedicated User Dashboard displaying personal fantasy career overview and quick actions."""

    def __init__(
        self,
        db: DatabaseManager,
        navigate_to: Callable[[str], None],
        on_create_team: Callable[[int], None],
        on_view_match: Callable[[int], None],
    ) -> None:
        super().__init__()
        self.db = db
        self.navigate_to = navigate_to
        self.on_create_team = on_create_team
        self.on_view_match = on_view_match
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

        title = QtWidgets.QLabel("User Dashboard")
        title.setProperty("class", "PageTitle")
        lay.addWidget(title)

        # User Banner
        banner = QtWidgets.QFrame()
        banner.setProperty("class", "HighlightCard")
        b_lay = QtWidgets.QHBoxLayout(banner)
        b_lay.setContentsMargins(18, 14, 18, 14)
        b_lay.setSpacing(14)

        self.lbl_avatar = QtWidgets.QLabel()
        b_lay.addWidget(self.lbl_avatar)

        self.lbl_user_info = QtWidgets.QLabel()
        self.lbl_user_info.setWordWrap(True)
        b_lay.addWidget(self.lbl_user_info, 1)

        quick_box = QtWidgets.QHBoxLayout()
        for label, cb, cls in (
            ("+ Create Team", lambda: self.on_create_team(0), "PrimaryBtn"),
            ("Players DB", lambda: self.navigate_to("players"), "SecondaryBtn"),
            ("Calculator", lambda: self.navigate_to("points_calc"), "SecondaryBtn"),
            ("Edit Profile", lambda: self.navigate_to("profile"), "SecondaryBtn"),
        ):
            btn = QtWidgets.QPushButton(label)
            btn.setProperty("class", cls)
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            btn.clicked.connect(cb)
            quick_box.addWidget(btn)
        b_lay.addLayout(quick_box)
        lay.addWidget(banner)

        # Stats Cards
        stats_row = QtWidgets.QHBoxLayout()
        stats_row.setSpacing(12)
        self.tile_rank = self._make_tile("Global Rank")
        self.tile_points = self._make_tile("Total Fantasy Points")
        self.tile_teams = self._make_tile("My Teams")
        self.tile_contests = self._make_tile("Joined Contests")
        self.tile_credits = self._make_tile("Virtual Credits")
        for f, _ in (
            self.tile_rank,
            self.tile_points,
            self.tile_teams,
            self.tile_contests,
            self.tile_credits,
        ):
            stats_row.addWidget(f)
        lay.addLayout(stats_row)

        # Recent Teams & Joined Contests Split
        split = QtWidgets.QHBoxLayout()
        split.setSpacing(16)

        # Left: Recent Teams
        teams_box = QtWidgets.QFrame()
        teams_box.setProperty("class", "Card")
        tb_lay = QtWidgets.QVBoxLayout(teams_box)
        tb_lay.setContentsMargins(16, 14, 16, 14)
        tb_lay.setSpacing(10)

        t_hdr = QtWidgets.QHBoxLayout()
        t_lbl = QtWidgets.QLabel("My Recent Fantasy Teams")
        t_lbl.setProperty("class", "SectionTitle")
        t_hdr.addWidget(t_lbl)
        t_hdr.addStretch(1)
        btn_all_teams = QtWidgets.QPushButton("Manage All →")
        btn_all_teams.setProperty("class", "SecondaryBtn")
        btn_all_teams.clicked.connect(lambda: self.navigate_to("my_teams"))
        t_hdr.addWidget(btn_all_teams)
        tb_lay.addLayout(t_hdr)

        self.teams_table = QtWidgets.QTableWidget(0, 4)
        self.teams_table.setHorizontalHeaderLabels(["Team Name", "Match", "Status", "Points"])
        self.teams_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.teams_table.verticalHeader().setVisible(False)
        self.teams_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.teams_table.setMinimumHeight(210)
        tb_lay.addWidget(self.teams_table)
        split.addWidget(teams_box, 1)

        # Right: Joined Contests
        cont_box = QtWidgets.QFrame()
        cont_box.setProperty("class", "Card")
        cb_lay = QtWidgets.QVBoxLayout(cont_box)
        cb_lay.setContentsMargins(16, 14, 16, 14)
        cb_lay.setSpacing(10)

        c_hdr = QtWidgets.QHBoxLayout()
        c_lbl = QtWidgets.QLabel("My Joined Contests")
        c_lbl.setProperty("class", "SectionTitle")
        c_hdr.addWidget(c_lbl)
        c_hdr.addStretch(1)
        btn_all_cont = QtWidgets.QPushButton("All Contests →")
        btn_all_cont.setProperty("class", "SecondaryBtn")
        btn_all_cont.clicked.connect(lambda: self.navigate_to("contests"))
        c_hdr.addWidget(btn_all_cont)
        cb_lay.addLayout(c_hdr)

        self.contests_table = QtWidgets.QTableWidget(0, 4)
        self.contests_table.setHorizontalHeaderLabels(["Contest", "Team", "Rank", "Points"])
        self.contests_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.contests_table.verticalHeader().setVisible(False)
        self.contests_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.contests_table.setMinimumHeight(210)
        cb_lay.addWidget(self.contests_table)
        split.addWidget(cont_box, 1)

        lay.addLayout(split)

    def _make_tile(self, title: str):
        frame = QtWidgets.QFrame()
        frame.setProperty("class", "Card")
        fl = QtWidgets.QVBoxLayout(frame)
        fl.setContentsMargins(14, 12, 14, 12)
        lbl = QtWidgets.QLabel(title)
        lbl.setProperty("class", "Muted")
        val = QtWidgets.QLabel("—")
        val.setProperty("class", "StatValue")
        fl.addWidget(lbl)
        fl.addWidget(val)
        return frame, val

    def refresh_data(self) -> None:
        user = self.db.get_current_user()
        summary = self.db.get_user_stats_summary(user["id"])

        self.lbl_avatar.setPixmap(
            create_user_avatar(
                user["display_name"],
                user.get("avatar_color", "#10B981"),
                user.get("avatar_path", ""),
                62,
            )
        )
        fav = TEAM_FULL_NAMES.get(user["favorite_team"], user["favorite_team"])
        self.lbl_user_info.setText(
            f"<b style='font-size:14pt;color:#FFFFFF;'>{user.get('full_name') or user['display_name']}</b> "
            f"<span style='color:#10B981;font-weight:700;'>@{user['username']}</span><br>"
            f"<span style='color:#CBD5E1;'>{user.get('email', '')}  •  Favorite Team: {fav}</span>"
        )

        lb = self.db.get_leaderboard(current_user_id=user["id"])
        rank_str = "N/A"
        for entry in lb:
            if entry["is_current_user"]:
                rank_str = f"#{entry['rank']}"
                break

        self.tile_rank[1].setText(rank_str)
        self.tile_points[1].setText(f"{summary['total_points']:.1f}")
        self.tile_teams[1].setText(str(summary["teams_created"]))
        self.tile_contests[1].setText(str(summary["contests_joined"]))
        self.tile_credits[1].setText(str(user["virtual_credits"]))

        teams = self.db.get_user_teams(user["id"])[:8]
        self.teams_table.setRowCount(len(teams))
        for idx, t in enumerate(teams):
            vals = [
                t["name"],
                f"{t['team_a']} vs {t['team_b']}",
                t["match_status"],
                f"{t['total_points']:.1f}",
            ]
            for c_idx, v in enumerate(vals):
                it = QtWidgets.QTableWidgetItem(v)
                if c_idx > 0:
                    it.setTextAlignment(QtCore.Qt.AlignCenter)
                self.teams_table.setItem(idx, c_idx, it)

        joined = self.db.get_user_contests(user["id"])[:8]
        self.contests_table.setRowCount(len(joined))
        for idx, c in enumerate(joined):
            vals = [
                f"{c['name']} ({c['team_a']}v{c['team_b']})",
                c["team_name"],
                f"#{c['current_rank']}",
                f"{c['total_points']:.1f}",
            ]
            for c_idx, v in enumerate(vals):
                it = QtWidgets.QTableWidgetItem(v)
                if c_idx > 0:
                    it.setTextAlignment(QtCore.Qt.AlignCenter)
                self.contests_table.setItem(idx, c_idx, it)
