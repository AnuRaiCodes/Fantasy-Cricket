"""
Reusable UI card components (MatchCard) for consistent styling.
"""

from datetime import datetime
from typing import Callable, Dict, Optional

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_team_logo, format_countdown


class MatchCard(QtWidgets.QFrame):
    """Professional sports match card with team logos, format, source, countdown, and action buttons."""

    def __init__(
        self,
        match_data: Dict,
        on_view_match: Callable[[int], None],
        on_create_team: Callable[[int], None],
        on_view_players: Optional[Callable[[int], None]] = None,
        on_view_leaderboard: Optional[Callable[[int], None]] = None,
        parent: Optional[QtWidgets.QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.match_data = match_data
        self.match_id = match_data["id"]
        self.setProperty("class", "Card")
        self.setObjectName("MatchCard")
        self.setMinimumWidth(300)
        self._build_ui(on_view_match, on_create_team, on_view_players, on_view_leaderboard)

    def _build_ui(
        self,
        on_view_match: Callable[[int], None],
        on_create_team: Callable[[int], None],
        on_view_players: Optional[Callable[[int], None]],
        on_view_leaderboard: Optional[Callable[[int], None]],
    ) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # Header: Match ID + Title + Format + Data Source + Status Badge
        top_row = QtWidgets.QHBoxLayout()
        top_row.setSpacing(6)
        title_lbl = QtWidgets.QLabel(f"#{self.match_id} • {self.match_data['title']}")
        title_lbl.setStyleSheet("font-weight: 700; font-size: 10pt; color: #F8FAFC;")
        title_lbl.setWordWrap(True)
        top_row.addWidget(title_lbl, 1)

        fmt_badge = QtWidgets.QLabel(self.match_data.get("match_format", "T20"))
        fmt_badge.setProperty("class", "BadgeRole")
        top_row.addWidget(fmt_badge)

        src = self.match_data.get("data_source", "SIMULATED")
        src_badge = QtWidgets.QLabel(src)
        src_badge.setStyleSheet(
            "background-color: #1E293B; color: #FBBF24; border: 1px solid #475569; "
            "border-radius: 4px; padding: 2px 6px; font-size: 7.5pt; font-weight: 700;"
        )
        src_badge.setToolTip("Clearly distinguishes simulated sample match data from live official feeds")
        top_row.addWidget(src_badge)

        status = self.match_data["status"]
        badge = QtWidgets.QLabel(status)
        if status == "LIVE":
            badge.setProperty("class", "BadgeLive")
        elif status == "UPCOMING":
            badge.setProperty("class", "BadgeUpcoming")
        else:
            badge.setProperty("class", "BadgeCompleted")
        top_row.addWidget(badge)
        layout.addLayout(top_row)

        # Center: Team A vs Team B with logos
        teams_row = QtWidgets.QHBoxLayout()
        teams_row.setSpacing(10)

        logo_a = QtWidgets.QLabel()
        logo_a.setPixmap(create_team_logo(self.match_data["team_a"], 42))
        name_a = QtWidgets.QLabel(
            f"<b>{self.match_data['team_a']}</b><br><span style='color:#94A3B8;font-size:8.5pt;'>{self.match_data['team_a_full']}</span>"
        )
        teams_row.addWidget(logo_a)
        teams_row.addWidget(name_a)

        teams_row.addStretch(1)
        vs_lbl = QtWidgets.QLabel("VS")
        vs_lbl.setStyleSheet(
            "color: #10B981; font-weight: 800; font-size: 10pt; padding: 0 6px;"
        )
        teams_row.addWidget(vs_lbl)
        teams_row.addStretch(1)

        name_b = QtWidgets.QLabel(
            f"<b>{self.match_data['team_b']}</b><br><span style='color:#94A3B8;font-size:8.5pt;'>{self.match_data['team_b_full']}</span>"
        )
        name_b.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        logo_b = QtWidgets.QLabel()
        logo_b.setPixmap(create_team_logo(self.match_data["team_b"], 42))
        teams_row.addWidget(name_b)
        teams_row.addWidget(logo_b)
        layout.addLayout(teams_row)

        # Date, Venue & Countdown
        try:
            dt = datetime.fromisoformat(self.match_data["match_date"])
            date_str = dt.strftime("%d %b %Y, %I:%M %p")
        except Exception:
            date_str = self.match_data["match_date"]

        meta_lbl = QtWidgets.QLabel(f"{date_str} • {self.match_data['venue']}")
        meta_lbl.setProperty("class", "Muted")
        meta_lbl.setWordWrap(True)
        layout.addWidget(meta_lbl)

        self.countdown_lbl = QtWidgets.QLabel()
        self.refresh_countdown()
        layout.addWidget(self.countdown_lbl)

        # Primary Action Buttons Row
        btn_row = QtWidgets.QHBoxLayout()
        btn_row.setSpacing(6)

        self.btn_view = QtWidgets.QPushButton("View Match")
        self.btn_view.setProperty("class", "SecondaryBtn")
        self.btn_view.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_view.clicked.connect(lambda: on_view_match(self.match_id))
        btn_row.addWidget(self.btn_view)

        if on_view_players:
            self.btn_players = QtWidgets.QPushButton("View Players")
            self.btn_players.setProperty("class", "SecondaryBtn")
            self.btn_players.setCursor(QtCore.Qt.PointingHandCursor)
            self.btn_players.clicked.connect(lambda: on_view_players(self.match_id))
            btn_row.addWidget(self.btn_players)

        if on_view_leaderboard:
            self.btn_lb = QtWidgets.QPushButton("Leaderboard")
            self.btn_lb.setProperty("class", "SecondaryBtn")
            self.btn_lb.setCursor(QtCore.Qt.PointingHandCursor)
            self.btn_lb.clicked.connect(lambda: on_view_leaderboard(self.match_id))
            btn_row.addWidget(self.btn_lb)

        self.btn_create = QtWidgets.QPushButton(
            "Create Team" if status == "UPCOMING" else "Match Locked"
        )
        self.btn_create.setProperty("class", "PrimaryBtn")
        self.btn_create.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_create.setEnabled(status == "UPCOMING")
        self.btn_create.clicked.connect(lambda: on_create_team(self.match_id))
        btn_row.addWidget(self.btn_create)

        layout.addLayout(btn_row)

    def refresh_countdown(self) -> None:
        """Update the countdown or live summary label."""
        status = self.match_data["status"]
        if status == "UPCOMING":
            text = format_countdown(self.match_data["match_date"], status)
            self.countdown_lbl.setStyleSheet(
                "color: #10B981; font-weight: 700; font-size: 9.5pt;"
            )
        elif status == "LIVE":
            text = f"● {self.match_data['summary']}"
            self.countdown_lbl.setStyleSheet(
                "color: #F87171; font-weight: 700; font-size: 9.5pt;"
            )
        else:
            text = self.match_data["summary"]
            self.countdown_lbl.setStyleSheet(
                "color: #94A3B8; font-weight: 600; font-size: 9pt;"
            )
        self.countdown_lbl.setWordWrap(True)
        self.countdown_lbl.setText(text)
