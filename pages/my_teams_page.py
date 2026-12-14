"""
My Teams Page & Team Details Dialog.
"""

from typing import Callable, Dict, Optional

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_player_avatar
from database import DatabaseManager


class TeamDetailsDialog(QtWidgets.QDialog):
    """Modal dialog showing all 11 players, C/VC multipliers, and points breakdown."""

    def __init__(
        self, team_details: Dict, parent: Optional[QtWidgets.QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.team_details = team_details
        self.setWindowTitle(f"Team Details — {team_details['name']}")
        self.setMinimumSize(720, 580)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        header = QtWidgets.QFrame()
        header.setProperty("class", "HighlightCard")
        h_lay = QtWidgets.QHBoxLayout(header)
        h_lay.setContentsMargins(16, 12, 16, 12)

        info = QtWidgets.QLabel(
            f"<b style='font-size:13pt;color:#FFFFFF;'>{self.team_details['name']}</b><br>"
            f"<span style='color:#CBD5E1;'>{self.team_details['match_title']} ({self.team_details.get('match_format', 'T20')} • {self.team_details['match_status']})</span>"
        )
        pts = QtWidgets.QLabel(
            f"Credits: <b>{self.team_details['total_credits']:.1f}/100</b><br>"
            f"<span style='color:#10B981;font-size:12pt;font-weight:800;'>Total Points: {self.team_details['total_points']:.1f}</span>"
        )
        pts.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        h_lay.addWidget(info, 1)
        h_lay.addWidget(pts)
        layout.addWidget(header)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QtWidgets.QWidget()
        inner_lay = QtWidgets.QVBoxLayout(inner)
        inner_lay.setSpacing(8)
        scroll.setWidget(inner)
        layout.addWidget(scroll, 1)

        for p in self.team_details["players"]:
            row = QtWidgets.QFrame()
            row.setProperty("class", "Card")
            r_lay = QtWidgets.QHBoxLayout(row)
            r_lay.setContentsMargins(12, 8, 12, 8)
            r_lay.setSpacing(10)

            av = QtWidgets.QLabel()
            av.setPixmap(
                create_player_avatar(
                    p["name"], p["country_team"], p.get("jersey_number", 1), 38, p.get("photo_path", "")
                )
            )
            r_lay.addWidget(av)

            bd_txt = (
                f"Bat {p.get('batting_points', 0.0):.0f} | "
                f"Bowl {p.get('bowling_points', 0.0):.0f} | "
                f"Field {p.get('fielding_points', 0.0):.0f}"
            )
            name_lbl = QtWidgets.QLabel(
                f"<b>{p['name']}</b> <span style='color:#94A3B8;'>({p['role']} • {p['country_team']})</span><br>"
                f"<span style='color:#64748B;font-size:8.5pt;'>{bd_txt} • Base: {p['base_points']:.1f}</span>"
            )
            r_lay.addWidget(name_lbl, 1)

            if p["is_captain"]:
                c_badge = QtWidgets.QLabel("C (2x)")
                c_badge.setProperty("class", "BadgeCaptain")
                r_lay.addWidget(c_badge)
            elif p["is_vice_captain"]:
                vc_badge = QtWidgets.QLabel("VC (1.5x)")
                vc_badge.setProperty("class", "BadgeVC")
                r_lay.addWidget(vc_badge)

            cr_lbl = QtWidgets.QLabel(f"{p['credits']:.1f} Cr")
            cr_lbl.setStyleSheet("color: #FBBF24; font-weight: 700;")
            r_lay.addWidget(cr_lbl)

            pts_lbl = QtWidgets.QLabel(f"{p['final_points']:.1f} pts")
            pts_lbl.setStyleSheet("color: #10B981; font-weight: 800; min-width: 75px;")
            pts_lbl.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            r_lay.addWidget(pts_lbl)

            inner_lay.addWidget(row)

        btn_close = QtWidgets.QPushButton("Close")
        btn_close.setProperty("class", "PrimaryBtn")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, QtCore.Qt.AlignRight)


class MyTeamsPage(QtWidgets.QWidget):
    """Displays all created teams with View, Edit, Rename, Delete, and View Match actions."""

    def __init__(
        self,
        db: DatabaseManager,
        on_create_team: Callable[[int], None],
        on_edit_team: Callable[[Dict], None],
        on_view_match: Optional[Callable[[int], None]] = None,
        on_teams_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__()
        self.db = db
        self.on_create_team = on_create_team
        self.on_edit_team = on_edit_team
        self.on_view_match = on_view_match
        self.on_teams_changed = on_teams_changed
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("My Teams")
        title.setProperty("class", "PageTitle")
        top.addWidget(title)
        top.addStretch(1)

        top.addWidget(QtWidgets.QLabel("Filter by Match:"))
        self.combo_match_filter = QtWidgets.QComboBox()
        self.combo_match_filter.setMinimumWidth(240)
        self.combo_match_filter.currentIndexChanged.connect(self._render_teams)
        top.addWidget(self.combo_match_filter)

        self.btn_new = QtWidgets.QPushButton("+ Create New Team")
        self.btn_new.setProperty("class", "PrimaryBtn")
        self.btn_new.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_new.clicked.connect(lambda: self.on_create_team(0))
        top.addWidget(self.btn_new)
        layout.addLayout(top)

        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.container = QtWidgets.QWidget()
        self.cards_layout = QtWidgets.QVBoxLayout(self.container)
        self.cards_layout.setContentsMargins(0, 0, 6, 0)
        self.cards_layout.setSpacing(12)
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll, 1)

    def refresh_data(self) -> None:
        """Reload match dropdown and user's teams from SQLite."""
        self.combo_match_filter.blockSignals(True)
        prev = self.combo_match_filter.currentData()
        self.combo_match_filter.clear()
        self.combo_match_filter.addItem("All Matches", None)
        for m in self.db.get_matches("ALL"):
            self.combo_match_filter.addItem(
                f"{m['team_a']} vs {m['team_b']} ({m['status']})", m["id"]
            )
        if prev is not None:
            idx = self.combo_match_filter.findData(prev)
            if idx >= 0:
                self.combo_match_filter.setCurrentIndex(idx)
        self.combo_match_filter.blockSignals(False)
        self._render_teams()

    def _render_teams(self) -> None:
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        user = self.db.get_current_user()
        match_id = self.combo_match_filter.currentData()
        teams = self.db.get_user_teams(user["id"], match_id=match_id)

        if not teams:
            empty = QtWidgets.QLabel(
                "You have not created any teams for this selection yet.\n"
                "Click '+ Create New Team' to pick your 11 players!"
            )
            empty.setProperty("class", "Muted")
            self.cards_layout.addWidget(empty)
            self.cards_layout.addStretch(1)
            return

        for t in teams:
            card = QtWidgets.QFrame()
            card.setProperty("class", "Card")
            c_lay = QtWidgets.QVBoxLayout(card)
            c_lay.setContentsMargins(16, 14, 16, 14)
            c_lay.setSpacing(10)

            top_row = QtWidgets.QHBoxLayout()
            name_lbl = QtWidgets.QLabel(
                f"<b style='font-size:12pt;color:#FFFFFF;'>{t['name']}</b>  "
                f"<span style='color:#94A3B8;'>• {t['team_a']} vs {t['team_b']} ({t['match_title']})</span>"
            )
            top_row.addWidget(name_lbl, 1)

            status_badge = QtWidgets.QLabel(t["match_status"])
            if t["match_status"] == "LIVE":
                status_badge.setProperty("class", "BadgeLive")
            elif t["match_status"] == "UPCOMING":
                status_badge.setProperty("class", "BadgeUpcoming")
            else:
                status_badge.setProperty("class", "BadgeCompleted")
            top_row.addWidget(status_badge)
            c_lay.addLayout(top_row)

            mid_row = QtWidgets.QHBoxLayout()
            cap_lbl = QtWidgets.QLabel(f"C (2x): {t['captain_name']}")
            cap_lbl.setProperty("class", "BadgeCaptain")
            vc_lbl = QtWidgets.QLabel(f"VC (1.5x): {t['vice_captain_name']}")
            vc_lbl.setProperty("class", "BadgeVC")
            cr_lbl = QtWidgets.QLabel(f"Credits: {t['total_credits']:.1f} / 100")
            cr_lbl.setStyleSheet("color: #FBBF24; font-weight: 700; padding-left: 8px;")
            pts_lbl = QtWidgets.QLabel(f"Fantasy Points: {t['total_points']:.1f}")
            pts_lbl.setStyleSheet("color: #10B981; font-weight: 800; font-size: 11pt;")

            mid_row.addWidget(cap_lbl)
            mid_row.addWidget(vc_lbl)
            mid_row.addWidget(cr_lbl)
            mid_row.addStretch(1)
            mid_row.addWidget(pts_lbl)
            c_lay.addLayout(mid_row)

            details = self.db.get_team_details(t["id"])
            player_names = ", ".join(p["name"] for p in details["players"]) if details else ""
            players_lbl = QtWidgets.QLabel(f"Squad (11): {player_names}")
            players_lbl.setProperty("class", "Muted")
            players_lbl.setWordWrap(True)
            c_lay.addWidget(players_lbl)

            btn_row = QtWidgets.QHBoxLayout()
            btn_row.addStretch(1)

            if self.on_view_match:
                btn_match = QtWidgets.QPushButton("View Match")
                btn_match.setProperty("class", "SecondaryBtn")
                btn_match.setCursor(QtCore.Qt.PointingHandCursor)
                btn_match.clicked.connect(lambda _, mid=t["match_id"]: self.on_view_match(mid))
                btn_row.addWidget(btn_match)

            btn_view = QtWidgets.QPushButton("View Details")
            btn_view.setProperty("class", "SecondaryBtn")
            btn_view.setCursor(QtCore.Qt.PointingHandCursor)
            btn_view.clicked.connect(lambda _, tid=t["id"]: self.open_team_details(tid))
            btn_row.addWidget(btn_view)

            btn_rename = QtWidgets.QPushButton("Rename")
            btn_rename.setProperty("class", "SecondaryBtn")
            btn_rename.setCursor(QtCore.Qt.PointingHandCursor)
            btn_rename.setEnabled(t["match_status"] == "UPCOMING")
            if t["match_status"] != "UPCOMING":
                btn_rename.setToolTip("Renaming is locked after match starts")
            btn_rename.clicked.connect(
                lambda _, tid=t["id"], cur=t["name"]: self._rename_team(tid, cur)
            )
            btn_row.addWidget(btn_rename)

            btn_edit = QtWidgets.QPushButton("Edit Team")
            btn_edit.setProperty("class", "PrimaryBtn")
            btn_edit.setCursor(QtCore.Qt.PointingHandCursor)
            btn_edit.setEnabled(t["match_status"] == "UPCOMING")
            if t["match_status"] != "UPCOMING":
                btn_edit.setToolTip("Editing is locked after match starts")
            btn_edit.clicked.connect(lambda _, tid=t["id"]: self._edit_team(tid))
            btn_row.addWidget(btn_edit)

            btn_del = QtWidgets.QPushButton("Delete Team")
            btn_del.setProperty("class", "DangerBtn")
            btn_del.setCursor(QtCore.Qt.PointingHandCursor)
            btn_del.clicked.connect(
                lambda _, tid=t["id"], tname=t["name"]: self._delete_team(tid, tname)
            )
            btn_row.addWidget(btn_del)
            c_lay.addLayout(btn_row)

            self.cards_layout.addWidget(card)
        self.cards_layout.addStretch(1)

    def open_team_details(self, team_id: int) -> None:
        details = self.db.get_team_details(team_id)
        if not details:
            return
        dlg = TeamDetailsDialog(details, self)
        dlg.exec_()

    def _rename_team(self, team_id: int, current_name: str) -> None:
        new_name, ok = QtWidgets.QInputDialog.getText(
            self, "Rename Fantasy Team", "Enter new team name:", text=current_name
        )
        if not ok:
            return
        success, msg = self.db.rename_team(team_id, new_name)
        if success:
            self._render_teams()
            if self.on_teams_changed:
                self.on_teams_changed()
            QtWidgets.QMessageBox.information(self, "Team Renamed", msg)
        else:
            QtWidgets.QMessageBox.warning(self, "Rename Failed", msg)

    def _edit_team(self, team_id: int) -> None:
        details = self.db.get_team_details(team_id)
        if details:
            self.on_edit_team(details)

    def _delete_team(self, team_id: int, team_name: str) -> None:
        reply = QtWidgets.QMessageBox.question(
            self,
            "Delete Team",
            f"Are you sure you want to delete '{team_name}'?\n"
            "Any contest entries using this team will also be removed.",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        if reply != QtWidgets.QMessageBox.Yes:
            return

        ok, msg = self.db.delete_team(team_id)
        if ok:
            self._render_teams()
            if self.on_teams_changed:
                self.on_teams_changed()
        else:
            QtWidgets.QMessageBox.warning(self, "Error", msg)
