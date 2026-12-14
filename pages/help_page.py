"""
Help & About Page: Rules Reference, Scoring Documentation, and Demo Guide.
"""

from PyQt5 import QtWidgets

from database import DatabaseManager
from score_calculator import get_scoring_rules_text


class HelpAboutPage(QtWidgets.QWidget):
    """Documentation, fantasy cricket rules, and project details for demonstration."""

    def __init__(self, db: DatabaseManager) -> None:
        super().__init__()
        self.db = db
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

        title = QtWidgets.QLabel("Help & About Fantasy Cricket")
        title.setProperty("class", "PageTitle")
        lay.addWidget(title)

        # Card 1: Team Selection Rules
        rules_card = QtWidgets.QFrame()
        rules_card.setProperty("class", "HighlightCard")
        rl = QtWidgets.QVBoxLayout(rules_card)
        rl.setContentsMargins(18, 16, 18, 16)
        rl.addWidget(
            QtWidgets.QLabel(
                "<b style='font-size:12pt;color:#10B981;'>Fantasy Team Selection Rules</b><br><br>"
                "• <b>Squad Size:</b> Exactly <b>11 players</b>.<br>"
                "• <b>Credit Budget:</b> Maximum <b>100.0 credits</b>.<br>"
                "• <b>Role Minimums:</b> Min <b>1 Wicketkeeper (WK)</b>, Min <b>3 Batters (BAT)</b>, "
                "Min <b>1 All-Rounder (AR)</b>, Min <b>3 Bowlers (BOWL)</b>.<br>"
                "• <b>Real-Team Limit:</b> Maximum <b>7 players</b> from any single cricket team.<br>"
                "• <b>Leadership Multipliers:</b> Captain earns <b>2.0x</b> points; Vice-Captain earns <b>1.5x</b> points.<br>"
                "• <b>Match Lock:</b> Teams can only be created, edited, or renamed while a match is <b>UPCOMING</b>."
            )
        )
        lay.addWidget(rules_card)

        # Card 2: Scoring Summary
        score_card = QtWidgets.QFrame()
        score_card.setProperty("class", "Card")
        sl = QtWidgets.QVBoxLayout(score_card)
        sl.setContentsMargins(18, 16, 18, 16)
        sl.addWidget(QtWidgets.QLabel("<b style='font-size:12pt;color:#FFFFFF;'>T20 Fantasy Points Summary</b>"))
        self.lbl_scoring = QtWidgets.QLabel(get_scoring_rules_text("T20").replace("\n", "<br>"))
        self.lbl_scoring.setWordWrap(True)
        self.lbl_scoring.setStyleSheet("color: #CBD5E1; font-size: 9.5pt;")
        sl.addWidget(self.lbl_scoring)
        lay.addWidget(score_card)

        # Card 3: Project Info & Demo Walkthrough
        about_card = QtWidgets.QFrame()
        about_card.setProperty("class", "Card")
        al = QtWidgets.QVBoxLayout(about_card)
        al.setContentsMargins(18, 16, 18, 16)
        al.addWidget(
            QtWidgets.QLabel(
                "<b style='font-size:12pt;color:#FFFFFF;'>About This B.Tech Desktop Application</b><br><br>"
                "• <b>Stack:</b> Python 3, PyQt5 Desktop GUI, SQLite Relational Database, bcrypt Security.<br>"
                "• <b>Demo User Login:</b> Username <code>alex_cricket</code> | Password <code>Demo@123</code><br>"
                "• <b>Admin Login:</b> Username <code>admin</code> | Password <code>Admin@123</code><br>"
                "• <b>Simulated Data Policy:</b> Matches labeled <code>SIMULATED</code> use demonstration fixtures "
                "and virtual credits only (no real-money gambling)."
            )
        )
        lay.addWidget(about_card)
        lay.addStretch(1)

    def refresh_data(self) -> None:
        cfg = self.db.get_scoring_config_for_format("T20")
        self.lbl_scoring.setText(get_scoring_rules_text("T20", cfg).replace("\n", "<br>"))
