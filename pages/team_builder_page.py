"""
Team Builder Page (Player Selection + Captain & Vice-Captain Selection).
"""

from typing import Callable, Dict, List, Optional

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_player_avatar
from database import DatabaseManager
from player_manager import PlayerManager
from team_manager import (
    MAX_CREDITS,
    MAX_FROM_ONE_TEAM,
    MIN_ROLE_COUNTS,
    REQUIRED_PLAYERS,
    ROLE_LABELS,
    TeamBuilderState,
)

CATEGORY_META: Dict[str, tuple] = {
    "ALL": ("📋", "All Players"),
    "WK": ("🧤", "WK – Wicketkeeper"),
    "BAT": ("🏏", "BAT – Batsman"),
    "AR": ("⚡", "AR – All-Rounder"),
    "BOWL": ("🎯", "BOWL – Bowler"),
}


class PlayerCardWidget(QtWidgets.QFrame):
    """Interactive player card with avatar, stats, role badge, credits, and Add/Remove button."""

    def __init__(
        self,
        player: Dict,
        is_selected: bool,
        on_select_card: Callable[[Dict], None],
        on_toggle_player: Callable[[Dict], None],
    ) -> None:
        super().__init__()
        self.player = player
        self.on_select_card = on_select_card
        self.setProperty("class", "HighlightCard" if is_selected else "Card")
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self._build_ui(is_selected, on_toggle_player)

    def _build_ui(
        self, is_selected: bool, on_toggle_player: Callable[[Dict], None]
    ) -> None:
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(12)

        avatar = QtWidgets.QLabel()
        avatar.setPixmap(
            create_player_avatar(
                self.player["name"],
                self.player["country_team"],
                self.player.get("jersey_number", 1),
                48,
                self.player.get("photo_path", ""),
            )
        )
        layout.addWidget(avatar)

        info_col = QtWidgets.QVBoxLayout()
        info_col.setSpacing(3)

        top_line = QtWidgets.QHBoxLayout()
        name_lbl = QtWidgets.QLabel(self.player["name"])
        name_lbl.setStyleSheet("color: #FFFFFF; font-weight: 700; font-size: 10.5pt;")
        icon, _ = CATEGORY_META.get(self.player["role"], ("🏏", self.player["role"]))
        role_full = ROLE_LABELS.get(self.player["role"], self.player["role"])
        role_badge = QtWidgets.QLabel(f"{icon} {self.player['role']} • {role_full}")
        role_badge.setProperty("class", "BadgeRole")
        team_lbl = QtWidgets.QLabel(self.player["country_team"])
        team_lbl.setStyleSheet("color: #94A3B8; font-weight: 700; font-size: 9pt;")
        avail = self.player.get("availability_status", "Available")
        avail_lbl = QtWidgets.QLabel(avail)
        avail_lbl.setStyleSheet(
            "color: #10B981; font-size: 8pt; font-weight: 700;"
            if avail == "Available"
            else "color: #F87171; font-size: 8pt; font-weight: 700;"
        )
        top_line.addWidget(name_lbl)
        top_line.addWidget(role_badge)
        top_line.addWidget(team_lbl)
        top_line.addWidget(avail_lbl)
        top_line.addStretch(1)
        info_col.addLayout(top_line)

        stats_lbl = QtWidgets.QLabel(
            f"Matches: {self.player['matches_played']}  •  "
            f"Runs: {self.player['total_runs']}  •  "
            f"Wkts: {self.player['total_wickets']}  •  "
            f"Avg: {self.player['batting_avg']:.1f}"
        )
        stats_lbl.setProperty("class", "Muted")
        info_col.addWidget(stats_lbl)
        layout.addLayout(info_col, 1)

        credit_lbl = QtWidgets.QLabel(f"{self.player['credits']:.1f} Cr")
        credit_lbl.setStyleSheet(
            "color: #FBBF24; font-weight: 800; font-size: 10.5pt; padding-right: 6px;"
        )
        layout.addWidget(credit_lbl)

        self.btn_action = QtWidgets.QPushButton("Remove" if is_selected else "+ Add Player")
        self.btn_action.setProperty("class", "DangerBtn" if is_selected else "PrimaryBtn")
        self.btn_action.setMinimumWidth(104)
        self.btn_action.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_action.clicked.connect(lambda: on_toggle_player(self.player))
        layout.addWidget(self.btn_action)

    def mousePressEvent(self, event) -> None:
        self.on_select_card(self.player)
        super().mousePressEvent(event)


class TeamBuilderPage(QtWidgets.QWidget):
    """Complete two-step Team Builder: (1) Player Selection, (2) Captain & Vice-Captain."""

    def __init__(
        self,
        db: DatabaseManager,
        player_manager: PlayerManager,
        on_back: Callable[[], None],
        on_team_saved: Callable[[], None],
    ) -> None:
        super().__init__()
        self.db = db
        self.player_manager = player_manager
        self.on_back = on_back
        self.on_team_saved = on_team_saved
        self.builder = TeamBuilderState()

        self.current_squad: List[Dict] = []
        self.active_role: str = "ALL"
        self.active_real_team: str = "ALL"
        self.inspected_player: Optional[Dict] = None
        self.match_meta: Optional[Dict] = None

        self._build_ui()

    def _build_ui(self) -> None:
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        self.step_stack = QtWidgets.QStackedWidget()
        root.addWidget(self.step_stack)

        # ---------------- STEP 1: PLAYER SELECTION ----------------
        self.step1 = QtWidgets.QWidget()
        s1_layout = QtWidgets.QVBoxLayout(self.step1)
        s1_layout.setContentsMargins(0, 0, 0, 0)
        s1_layout.setSpacing(12)

        # Top Bar
        top_bar = QtWidgets.QHBoxLayout()
        self.btn_back = QtWidgets.QPushButton("← Back")
        self.btn_back.setProperty("class", "SecondaryBtn")
        self.btn_back.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_back.clicked.connect(self.on_back)
        top_bar.addWidget(self.btn_back)

        self.lbl_builder_title = QtWidgets.QLabel("Create Fantasy Team")
        self.lbl_builder_title.setProperty("class", "PageTitle")
        top_bar.addWidget(self.lbl_builder_title)
        top_bar.addStretch(1)

        top_bar.addWidget(QtWidgets.QLabel("Match:"))
        self.combo_match = QtWidgets.QComboBox()
        self.combo_match.setMinimumWidth(260)
        self.combo_match.currentIndexChanged.connect(self._on_match_dropdown_changed)
        top_bar.addWidget(self.combo_match)
        s1_layout.addLayout(top_bar)

        # Rules & Budget Banner
        status_panel = QtWidgets.QFrame()
        status_panel.setProperty("class", "PanelBox")
        sp_lay = QtWidgets.QHBoxLayout(status_panel)
        sp_lay.setContentsMargins(14, 10, 14, 10)
        sp_lay.setSpacing(16)

        self.lbl_players_count = QtWidgets.QLabel("Players: 0 / 11")
        self.lbl_players_count.setStyleSheet("font-weight: 700; font-size: 10.5pt; color: #FFFFFF;")
        self.lbl_credits_left = QtWidgets.QLabel("Credits Left: 100.0")
        self.lbl_credits_left.setStyleSheet("font-weight: 700; font-size: 10.5pt; color: #10B981;")
        self.lbl_team_split = QtWidgets.QLabel("Team Split: —")
        self.lbl_team_split.setStyleSheet("font-weight: 600; color: #CBD5E1;")
        self.lbl_role_status = QtWidgets.QLabel("WK 0/1+ • BAT 0/3+ • AR 0/1+ • BOWL 0/3+")
        self.lbl_role_status.setStyleSheet("font-weight: 600; color: #38BDF8;")

        sp_lay.addWidget(self.lbl_players_count)
        sp_lay.addWidget(self.lbl_credits_left)
        sp_lay.addWidget(self.lbl_team_split)
        sp_lay.addStretch(1)
        sp_lay.addWidget(self.lbl_role_status)
        s1_layout.addWidget(status_panel)

        self.progress_players = QtWidgets.QProgressBar()
        self.progress_players.setRange(0, REQUIRED_PLAYERS)
        self.progress_players.setValue(0)
        self.progress_players.setFormat("0 / 11 Players Selected")
        s1_layout.addWidget(self.progress_players)

        # Prominent 5-Category Tabs Bar (All Players, WK, BAT, AR, BOWL)
        role_row = QtWidgets.QHBoxLayout()
        role_row.setSpacing(8)
        self.role_btn_group = QtWidgets.QButtonGroup(self)
        self.role_buttons: Dict[str, QtWidgets.QPushButton] = {}
        for role_key in ("ALL", "WK", "BAT", "AR", "BOWL"):
            icon, label = CATEGORY_META[role_key]
            btn = QtWidgets.QPushButton(f"{icon} {label}")
            btn.setCheckable(True)
            btn.setProperty("class", "FilterTab")
            btn.setMinimumHeight(48)
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            if role_key == "ALL":
                btn.setChecked(True)
            btn.clicked.connect(lambda _, r=role_key: self._on_role_filter(r))
            self.role_btn_group.addButton(btn)
            self.role_buttons[role_key] = btn
            role_row.addWidget(btn, 1)
        s1_layout.addLayout(role_row)

        # Body Split: Left (Search + Team Filter + Player Cards) | Right (Player Details + Selected XI)
        body = QtWidgets.QHBoxLayout()
        body.setSpacing(16)

        # Left column
        left_col = QtWidgets.QVBoxLayout()
        left_col.setSpacing(10)

        search_row = QtWidgets.QHBoxLayout()
        self.search_input = QtWidgets.QLineEdit()
        self.search_input.setPlaceholderText("Search players by name, country, or category...")
        self.search_input.textChanged.connect(self._render_player_cards)
        search_row.addWidget(self.search_input, 1)

        self.combo_team_filter = QtWidgets.QComboBox()
        self.combo_team_filter.addItem("All Teams", "ALL")
        self.combo_team_filter.currentIndexChanged.connect(self._on_team_filter_changed)
        search_row.addWidget(self.combo_team_filter)
        left_col.addLayout(search_row)

        self.cards_scroll = QtWidgets.QScrollArea()
        self.cards_scroll.setWidgetResizable(True)
        self.cards_container = QtWidgets.QWidget()
        self.cards_layout = QtWidgets.QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(0, 0, 6, 0)
        self.cards_layout.setSpacing(8)
        self.cards_scroll.setWidget(self.cards_container)
        left_col.addWidget(self.cards_scroll, 1)

        body.addLayout(left_col, 3)

        # Right column: Player Details + Selected Squad + Next Button
        right_col = QtWidgets.QVBoxLayout()
        right_col.setSpacing(12)

        # Inspected Player Details Card
        self.detail_box = QtWidgets.QFrame()
        self.detail_box.setProperty("class", "Card")
        d_lay = QtWidgets.QVBoxLayout(self.detail_box)
        d_lay.setContentsMargins(14, 12, 14, 12)
        d_lay.setSpacing(6)

        d_header = QtWidgets.QLabel("Selected Player Details")
        d_header.setProperty("class", "SectionTitle")
        d_lay.addWidget(d_header)

        self.lbl_detail_content = QtWidgets.QLabel(
            "Click any player card to inspect full career stats, credits, and role."
        )
        self.lbl_detail_content.setWordWrap(True)
        self.lbl_detail_content.setStyleSheet("color: #CBD5E1; font-size: 9.5pt;")
        d_lay.addWidget(self.lbl_detail_content)
        right_col.addWidget(self.detail_box)

        # Selected Players List Box
        selected_box = QtWidgets.QFrame()
        selected_box.setProperty("class", "PanelBox")
        sb_lay = QtWidgets.QVBoxLayout(selected_box)
        sb_lay.setContentsMargins(14, 12, 14, 12)
        sb_lay.setSpacing(8)

        sb_title = QtWidgets.QLabel("Your Selected Squad (Max 11)")
        sb_title.setProperty("class", "SectionTitle")
        sb_lay.addWidget(sb_title)

        self.selected_scroll = QtWidgets.QScrollArea()
        self.selected_scroll.setWidgetResizable(True)
        self.selected_container = QtWidgets.QWidget()
        self.selected_list_layout = QtWidgets.QVBoxLayout(self.selected_container)
        self.selected_list_layout.setContentsMargins(0, 0, 4, 0)
        self.selected_list_layout.setSpacing(6)
        self.selected_scroll.setWidget(self.selected_container)
        sb_lay.addWidget(self.selected_scroll, 1)

        self.lbl_validation_hint = QtWidgets.QLabel("")
        self.lbl_validation_hint.setWordWrap(True)
        self.lbl_validation_hint.setStyleSheet("color: #FBBF24; font-size: 9pt;")
        sb_lay.addWidget(self.lbl_validation_hint)

        self.btn_next_step = QtWidgets.QPushButton("Next: Select Captain & Vice-Captain →")
        self.btn_next_step.setProperty("class", "PrimaryBtn")
        self.btn_next_step.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_next_step.clicked.connect(self.go_to_captain_step)
        sb_lay.addWidget(self.btn_next_step)

        right_col.addWidget(selected_box, 1)
        body.addLayout(right_col, 2)
        s1_layout.addLayout(body, 1)

        self.step_stack.addWidget(self.step1)

        # ---------------- STEP 2: CAPTAIN & VICE-CAPTAIN ----------------
        self.step2 = QtWidgets.QWidget()
        s2_layout = QtWidgets.QVBoxLayout(self.step2)
        s2_layout.setContentsMargins(0, 0, 0, 0)
        s2_layout.setSpacing(12)

        s2_top = QtWidgets.QHBoxLayout()
        self.btn_back_step1 = QtWidgets.QPushButton("← Back to Players")
        self.btn_back_step1.setProperty("class", "SecondaryBtn")
        self.btn_back_step1.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_back_step1.clicked.connect(lambda: self.step_stack.setCurrentIndex(0))
        s2_top.addWidget(self.btn_back_step1)

        s2_title = QtWidgets.QLabel("Choose Captain (2x) & Vice-Captain (1.5x)")
        s2_title.setProperty("class", "PageTitle")
        s2_top.addWidget(s2_title)
        s2_top.addStretch(1)
        s2_layout.addLayout(s2_top)

        name_card = QtWidgets.QFrame()
        name_card.setProperty("class", "Card")
        nc_lay = QtWidgets.QHBoxLayout(name_card)
        nc_lay.setContentsMargins(16, 12, 16, 12)
        nc_lay.setSpacing(12)

        nc_lay.addWidget(QtWidgets.QLabel("<b>Team Name:</b>"))
        self.input_team_name = QtWidgets.QLineEdit()
        self.input_team_name.setPlaceholderText("Enter a unique name for your fantasy team...")
        nc_lay.addWidget(self.input_team_name, 1)

        self.lbl_cvc_summary = QtWidgets.QLabel("Captain: None  |  Vice-Captain: None")
        self.lbl_cvc_summary.setStyleSheet("color: #10B981; font-weight: 700;")
        nc_lay.addWidget(self.lbl_cvc_summary)
        s2_layout.addWidget(name_card)

        self.cvc_scroll = QtWidgets.QScrollArea()
        self.cvc_scroll.setWidgetResizable(True)
        self.cvc_container = QtWidgets.QWidget()
        self.cvc_layout = QtWidgets.QVBoxLayout(self.cvc_container)
        self.cvc_layout.setContentsMargins(0, 0, 6, 0)
        self.cvc_layout.setSpacing(8)
        self.cvc_scroll.setWidget(self.cvc_container)
        s2_layout.addWidget(self.cvc_scroll, 1)

        save_row = QtWidgets.QHBoxLayout()
        self.btn_edit_team_step2 = QtWidgets.QPushButton("Edit Team Players")
        self.btn_edit_team_step2.setProperty("class", "SecondaryBtn")
        self.btn_edit_team_step2.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_edit_team_step2.clicked.connect(lambda: self.step_stack.setCurrentIndex(0))
        save_row.addWidget(self.btn_edit_team_step2)
        save_row.addStretch(1)
        self.btn_save_final = QtWidgets.QPushButton("Save Team")
        self.btn_save_final.setProperty("class", "PrimaryBtn")
        self.btn_save_final.setMinimumWidth(200)
        self.btn_save_final.setMinimumHeight(40)
        self.btn_save_final.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_save_final.clicked.connect(self.save_final_team)
        save_row.addWidget(self.btn_save_final)
        save_row.addStretch(1)
        s2_layout.addLayout(save_row)

        self.step_stack.addWidget(self.step2)

    def start_new_team(self, match_id: int = 0) -> None:
        """Initialize the Team Builder for creating a fresh team."""
        self.step_stack.setCurrentIndex(0)
        self.lbl_builder_title.setText("Create Fantasy Team")
        self.combo_match.setEnabled(True)
        self._load_upcoming_matches_dropdown(selected_match_id=match_id)

        active_mid = self.combo_match.currentData()
        if not active_mid:
            QtWidgets.QMessageBox.warning(
                self,
                "No Upcoming Matches",
                "There are no upcoming matches open for team creation right now.",
            )
            return

        self.builder.reset(match_id=active_mid)
        self.input_team_name.setText("")
        self._load_match_squad(active_mid)

    def start_edit_team(self, team_details: Dict) -> None:
        """Load an existing UPCOMING team into the Team Builder for editing."""
        if team_details["match_status"] != "UPCOMING":
            QtWidgets.QMessageBox.warning(
                self,
                "Match Locked",
                "This team cannot be edited because the match has already started.",
            )
            return

        self.step_stack.setCurrentIndex(0)
        self.lbl_builder_title.setText(f"Edit Team: {team_details['name']}")
        self._load_upcoming_matches_dropdown(selected_match_id=team_details["match_id"])
        self.combo_match.setEnabled(False)
        self.builder.load_existing_team(team_details)
        self.input_team_name.setText(team_details["name"])
        self._load_match_squad(team_details["match_id"])

    def _load_upcoming_matches_dropdown(self, selected_match_id: int = 0) -> None:
        self.combo_match.blockSignals(True)
        self.combo_match.clear()
        upcoming = self.db.get_matches("UPCOMING")
        selected_idx = 0
        for idx, m in enumerate(upcoming):
            self.combo_match.addItem(
                f"{m['team_a']} vs {m['team_b']} — {m['title']}", m["id"]
            )
            if m["id"] == selected_match_id:
                selected_idx = idx
        if upcoming:
            self.combo_match.setCurrentIndex(selected_idx)
        self.combo_match.blockSignals(False)

    def _on_match_dropdown_changed(self) -> None:
        match_id = self.combo_match.currentData()
        if match_id and match_id != self.builder.match_id:
            self.builder.reset(match_id=match_id)
            self._load_match_squad(match_id)

    def _load_match_squad(self, match_id: int) -> None:
        self.match_meta = self.db.get_match(match_id)
        self.current_squad = self.player_manager.get_squad_for_match(match_id)
        self.inspected_player = self.current_squad[0] if self.current_squad else None

        # Update team filter options
        self.combo_team_filter.blockSignals(True)
        self.combo_team_filter.clear()
        self.combo_team_filter.addItem("All Teams", "ALL")
        if self.match_meta:
            self.combo_team_filter.addItem(
                f"{self.match_meta['team_a']} ({self.match_meta['team_a_full']})",
                self.match_meta["team_a"],
            )
            self.combo_team_filter.addItem(
                f"{self.match_meta['team_b']} ({self.match_meta['team_b_full']})",
                self.match_meta["team_b"],
            )
        self.active_real_team = "ALL"
        self.combo_team_filter.blockSignals(False)

        if not self.input_team_name.text().strip() and self.match_meta:
            user = self.db.get_current_user()
            existing = self.db.get_user_teams(user["id"], match_id)
            self.input_team_name.setText(
                f"{self.match_meta['team_a']}v{self.match_meta['team_b']} XI #{len(existing) + 1}"
            )

        self._refresh_builder_views()

    def _on_role_filter(self, role: str) -> None:
        self.active_role = role
        self._render_player_cards()

    def _on_team_filter_changed(self) -> None:
        self.active_real_team = self.combo_team_filter.currentData() or "ALL"
        self._render_player_cards()

    def _refresh_builder_views(self) -> None:
        self._update_status_banner()
        self._update_inspected_detail()
        self._render_player_cards()
        self._render_selected_sidebar()

    def _update_status_banner(self) -> None:
        count = len(self.builder.selected_players)
        self.lbl_players_count.setText(f"Players: {count} / {REQUIRED_PLAYERS}")
        self.progress_players.setValue(count)
        self.progress_players.setFormat(f"{count} / {REQUIRED_PLAYERS} Players Selected")
        rem = self.builder.credits_remaining
        color = "#10B981" if rem >= 0 else "#EF4444"
        self.lbl_credits_left.setStyleSheet(
            f"font-weight: 700; font-size: 10.5pt; color: {color};"
        )
        self.lbl_credits_left.setText(f"Credits Left: {rem:.1f} / {MAX_CREDITS:.0f}")

        if self.match_meta:
            tc = self.builder.get_real_team_counts()
            ta = self.match_meta["team_a"]
            tb = self.match_meta["team_b"]
            self.lbl_team_split.setText(
                f"{ta}: {tc.get(ta, 0)}/{MAX_FROM_ONE_TEAM}  |  {tb}: {tc.get(tb, 0)}/{MAX_FROM_ONE_TEAM}"
            )

        rc = self.builder.get_role_counts()
        self.lbl_role_status.setText(
            f"🧤 WK {rc['WK']}/{MIN_ROLE_COUNTS['WK']}+  •  "
            f"🏏 BAT {rc['BAT']}/{MIN_ROLE_COUNTS['BAT']}+  •  "
            f"⚡ AR {rc['AR']}/{MIN_ROLE_COUNTS['AR']}+  •  "
            f"🎯 BOWL {rc['BOWL']}/{MIN_ROLE_COUNTS['BOWL']}+"
        )

        # Update category tabs with icons, full labels, and live selected/minimum counts
        self.role_buttons["ALL"].setText(f"📋 All Players\n({len(self.current_squad)} Squad)")
        for role, full_lbl in (
            ("WK", "Wicketkeeper"),
            ("BAT", "Batsman"),
            ("AR", "All-Rounder"),
            ("BOWL", "Bowler"),
        ):
            icon, _ = CATEGORY_META[role]
            self.role_buttons[role].setText(
                f"{icon} {role} ({rc[role]}/{MIN_ROLE_COUNTS[role]}+)\n{full_lbl}"
            )

        ok, msg = self.builder.validate_squad_selection()
        self.btn_next_step.setEnabled(ok)
        if ok:
            self.lbl_validation_hint.setStyleSheet("color: #10B981; font-size: 9pt; font-weight: 700;")
            self.lbl_validation_hint.setText("✓ All 11-player squad rules satisfied! Ready for Captain selection.")
        else:
            self.lbl_validation_hint.setStyleSheet("color: #FBBF24; font-size: 9pt;")
            self.lbl_validation_hint.setText(msg)

    def _update_inspected_detail(self) -> None:
        p = self.inspected_player
        if not p:
            return
        self.lbl_detail_content.setText(
            f"<b style='font-size:11pt;color:#FFFFFF;'>{p['name']}</b> "
            f"<span style='color:#10B981;font-weight:700;'>({p['role']} • {p['country_full']})</span><br>"
            f"Credits: <b style='color:#FBBF24;'>{p['credits']:.1f}</b>  |  "
            f"Jersey: <b>#{p.get('jersey_number', 1)}</b>  |  "
            f"Status: <b>{p.get('availability_status', 'Available')}</b><br>"
            f"Bat: {p.get('batting_style', 'Right-hand bat')}  |  Bowl: {p.get('bowling_style', 'None')}<br>"
            f"Career Matches: <b>{p['matches_played']}</b>  |  "
            f"Runs: <b>{p['total_runs']}</b>  |  Wickets: <b>{p['total_wickets']}</b>  |  "
            f"Avg: <b>{p['batting_avg']:.1f}</b>  |  SR: <b>{p['strike_rate']:.1f}</b>"
        )

    def _render_player_cards(self) -> None:
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        filtered = self.player_manager.filter_players(
            self.current_squad,
            role=self.active_role,
            search_query=self.search_input.text(),
            team_filter=self.active_real_team,
        )

        if not filtered:
            lbl = QtWidgets.QLabel("No players match your current search or filters.")
            lbl.setProperty("class", "Muted")
            self.cards_layout.addWidget(lbl)
            self.cards_layout.addStretch(1)
            return

        for p in filtered:
            card = PlayerCardWidget(
                player=p,
                is_selected=self.builder.is_selected(p["id"]),
                on_select_card=self._on_inspect_player,
                on_toggle_player=self._on_toggle_player,
            )
            self.cards_layout.addWidget(card)
        self.cards_layout.addStretch(1)

    def _render_selected_sidebar(self) -> None:
        while self.selected_list_layout.count():
            item = self.selected_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self.builder.selected_players:
            empty = QtWidgets.QLabel("No players selected yet. Click '+ Add Player' on player cards.")
            empty.setProperty("class", "Muted")
            empty.setWordWrap(True)
            self.selected_list_layout.addWidget(empty)
            self.selected_list_layout.addStretch(1)
            return

        for p in self.builder.selected_players:
            row_frame = QtWidgets.QFrame()
            row_frame.setProperty("class", "Card")
            row_lay = QtWidgets.QHBoxLayout(row_frame)
            row_lay.setContentsMargins(10, 6, 10, 6)

            lbl = QtWidgets.QLabel(
                f"<b>{p['name']}</b> <span style='color:#94A3B8;'>({p['role']} • {p['country_team']})</span>"
            )
            cr = QtWidgets.QLabel(f"{p['credits']:.1f}")
            cr.setStyleSheet("color: #FBBF24; font-weight: 700;")

            btn_rem = QtWidgets.QPushButton("✕")
            btn_rem.setProperty("class", "DangerBtn")
            btn_rem.setFixedSize(28, 26)
            btn_rem.setToolTip(f"Remove {p['name']}")
            btn_rem.setCursor(QtCore.Qt.PointingHandCursor)
            btn_rem.clicked.connect(lambda _, pid=p["id"]: self._on_remove_by_id(pid))

            row_lay.addWidget(lbl, 1)
            row_lay.addWidget(cr)
            row_lay.addWidget(btn_rem)
            self.selected_list_layout.addWidget(row_frame)
        self.selected_list_layout.addStretch(1)

    def _on_inspect_player(self, player: Dict) -> None:
        self.inspected_player = player
        self._update_inspected_detail()

    def _on_toggle_player(self, player: Dict) -> None:
        self.inspected_player = player
        if self.builder.is_selected(player["id"]):
            self.builder.remove_player(player["id"])
        else:
            ok, msg = self.builder.add_player(player)
            if not ok:
                QtWidgets.QMessageBox.warning(self, "Team Selection Rule", msg)
                return
        self._refresh_builder_views()

    def _on_remove_by_id(self, player_id: int) -> None:
        self.builder.remove_player(player_id)
        self._refresh_builder_views()

    def go_to_captain_step(self) -> None:
        """Validate 11-player rules and proceed to Captain / Vice-Captain step."""
        ok, msg = self.builder.validate_squad_selection()
        if not ok:
            QtWidgets.QMessageBox.warning(
                self, "Team Rules Not Satisfied", msg
            )
            return

        self._render_captain_list()
        self.step_stack.setCurrentIndex(1)

    def _render_captain_list(self) -> None:
        while self.cvc_layout.count():
            item = self.cvc_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        cap_name = "None"
        vc_name = "None"

        for p in self.builder.selected_players:
            is_c = p["id"] == self.builder.captain_id
            is_vc = p["id"] == self.builder.vice_captain_id
            if is_c:
                cap_name = p["name"]
            if is_vc:
                vc_name = p["name"]

            card = QtWidgets.QFrame()
            card.setProperty("class", "HighlightCard" if (is_c or is_vc) else "Card")
            lay = QtWidgets.QHBoxLayout(card)
            lay.setContentsMargins(14, 10, 14, 10)
            lay.setSpacing(12)

            av = QtWidgets.QLabel()
            av.setPixmap(
                create_player_avatar(
                    p["name"], p["country_team"], p.get("jersey_number", 1), 42
                )
            )
            lay.addWidget(av)

            info = QtWidgets.QLabel(
                f"<b>{p['name']}</b><br>"
                f"<span style='color:#94A3B8;font-size:9pt;'>{p['role']} • {p['country_full']} • {p['credits']:.1f} Cr</span>"
            )
            lay.addWidget(info, 1)

            btn_c = QtWidgets.QPushButton("C (2x)" if not is_c else "★ Captain (2x)")
            btn_c.setProperty("class", "PrimaryBtn" if is_c else "SecondaryBtn")
            btn_c.setMinimumWidth(120)
            btn_c.setCursor(QtCore.Qt.PointingHandCursor)
            btn_c.clicked.connect(lambda _, pid=p["id"]: self._pick_captain(pid))
            lay.addWidget(btn_c)

            btn_vc = QtWidgets.QPushButton("VC (1.5x)" if not is_vc else "★ Vice-Cap (1.5x)")
            btn_vc.setProperty("class", "PrimaryBtn" if is_vc else "SecondaryBtn")
            btn_vc.setMinimumWidth(135)
            btn_vc.setCursor(QtCore.Qt.PointingHandCursor)
            btn_vc.clicked.connect(lambda _, pid=p["id"]: self._pick_vice_captain(pid))
            lay.addWidget(btn_vc)

            self.cvc_layout.addWidget(card)

        self.cvc_layout.addStretch(1)
        self.lbl_cvc_summary.setText(
            f"Captain (2x): {cap_name}   |   Vice-Captain (1.5x): {vc_name}"
        )

    def _pick_captain(self, player_id: int) -> None:
        self.builder.set_captain(player_id)
        self._render_captain_list()

    def _pick_vice_captain(self, player_id: int) -> None:
        self.builder.set_vice_captain(player_id)
        self._render_captain_list()

    def save_final_team(self) -> None:
        """Validate Captain/VC & name, save to SQLite, and notify parent."""
        team_name = self.input_team_name.text().strip()
        ok, msg = self.builder.validate_final_team(team_name)
        if not ok:
            QtWidgets.QMessageBox.warning(self, "Incomplete Team", msg)
            return

        if self.builder.editing_team_id:
            saved, save_msg = self.db.update_team(
                team_id=self.builder.editing_team_id,
                name=team_name,
                player_ids=self.builder.selected_ids,
                captain_id=self.builder.captain_id,
                vice_captain_id=self.builder.vice_captain_id,
                total_credits=self.builder.credits_used,
            )
        else:
            user = self.db.get_current_user()
            saved, save_msg, _ = self.db.create_team(
                user_id=user["id"],
                match_id=self.builder.match_id,
                name=team_name,
                player_ids=self.builder.selected_ids,
                captain_id=self.builder.captain_id,
                vice_captain_id=self.builder.vice_captain_id,
                total_credits=self.builder.credits_used,
            )

        if not saved:
            QtWidgets.QMessageBox.warning(self, "Save Error", save_msg)
            return

        QtWidgets.QMessageBox.information(self, "Team Saved", save_msg)
        self.on_team_saved()
