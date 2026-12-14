"""
Admin Dashboard Page (Protected by Role-Based Access Control).

Provides complete CRUD and management tools for:
- Analytics & Activity Logs
- User Management (Add, Edit, Delete, Role/Status)
- Match Management (Add, Edit, Delete, Status, Squad Assignment)
- Cricket Team Management (Add, Edit, Delete)
- Player Management (Add, Edit, Delete, Search, Filter, Assign to Match)
- Contest Management (Create, Edit, Delete, View Participants)
- Scoring Rules & Match Statistics Management (Recalculate Points)
"""

from datetime import datetime, timedelta
from typing import Callable, Dict, Optional

from PyQt5 import QtCore, QtWidgets

from database import DatabaseManager
from pages.contests_page import ContestDetailsDialog


class AdminDashboardPage(QtWidgets.QWidget):
    """Comprehensive Admin Panel restricted to users with role == 'admin'."""

    def __init__(
        self,
        db: DatabaseManager,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__()
        self.db = db
        self.on_data_changed = on_data_changed
        self._build_ui()

    def _check_admin(self) -> bool:
        user = self.db.get_current_user()
        return user.get("role") == "admin"

    def _build_ui(self) -> None:
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(24, 18, 24, 20)
        lay.setSpacing(12)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Admin Dashboard")
        title.setProperty("class", "PageTitle")
        top.addWidget(title)

        badge = QtWidgets.QLabel("ADMIN RBAC PROTECTED")
        badge.setProperty("class", "BadgeCaptain")
        top.addWidget(badge)
        top.addStretch(1)
        lay.addLayout(top)

        self.access_stack = QtWidgets.QStackedWidget()
        lay.addWidget(self.access_stack, 1)

        # Page 0: Unauthorized Lock Screen
        denied = QtWidgets.QFrame()
        denied.setProperty("class", "Card")
        dl = QtWidgets.QVBoxLayout(denied)
        dl.setAlignment(QtCore.Qt.AlignCenter)
        lbl_d = QtWidgets.QLabel(
            "<b style='font-size:16pt;color:#F87171;'>Unauthorized Access Denied</b><br><br>"
            "<span style='color:#CBD5E1;'>This module requires an Administrator account.<br>"
            "Sign in with admin credentials (<code>admin</code> / <code>Admin@123</code>) to unlock Admin Tools.</span>"
        )
        lbl_d.setAlignment(QtCore.Qt.AlignCenter)
        dl.addWidget(lbl_d)
        self.access_stack.addWidget(denied)

        # Page 1: Full Admin Tab Workspace
        admin_panel = QtWidgets.QWidget()
        ap_lay = QtWidgets.QVBoxLayout(admin_panel)
        ap_lay.setContentsMargins(0, 0, 0, 0)
        ap_lay.setSpacing(10)

        tab_bar = QtWidgets.QHBoxLayout()
        self.tab_buttons = []
        self.sub_stack = QtWidgets.QStackedWidget()

        tab_specs = [
            ("Analytics", self._build_analytics_tab()),
            ("Users", self._build_users_tab()),
            ("Matches", self._build_matches_tab()),
            ("Cricket Teams", self._build_cricket_teams_tab()),
            ("Players", self._build_players_tab()),
            ("Contests", self._build_contests_tab()),
            ("Scoring & Stats", self._build_scoring_tab()),
        ]
        grp = QtWidgets.QButtonGroup(self)
        for idx, (label, widget) in enumerate(tab_specs):
            btn = QtWidgets.QPushButton(label)
            btn.setCheckable(True)
            btn.setProperty("class", "FilterTab")
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            if idx == 0:
                btn.setChecked(True)
            btn.clicked.connect(lambda _, i=idx: self._switch_subtab(i))
            grp.addButton(btn)
            self.tab_buttons.append(btn)
            tab_bar.addWidget(btn)
            self.sub_stack.addWidget(widget)
        tab_bar.addStretch(1)
        ap_lay.addLayout(tab_bar)
        ap_lay.addWidget(self.sub_stack, 1)

        self.access_stack.addWidget(admin_panel)

    def _switch_subtab(self, idx: int) -> None:
        self.sub_stack.setCurrentIndex(idx)
        self.refresh_data()

    # ------------------------------------------------------------------
    # 1. Analytics Tab
    # ------------------------------------------------------------------
    def _build_analytics_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(12)

        row = QtWidgets.QHBoxLayout()
        self.an_users = self._stat_card("Registered Users")
        self.an_matches = self._stat_card("Total Matches")
        self.an_players = self._stat_card("Total Players")
        self.an_teams = self._stat_card("Fantasy Teams")
        self.an_contests = self._stat_card("Total Contests")
        self.an_entries = self._stat_card("Contest Entries")
        for f, _ in (
            self.an_users, self.an_matches, self.an_players,
            self.an_teams, self.an_contests, self.an_entries,
        ):
            row.addWidget(f)
        lay.addLayout(row)

        lbl = QtWidgets.QLabel("Recent Application Activity Log")
        lbl.setProperty("class", "SectionTitle")
        lay.addWidget(lbl)

        self.logs_table = QtWidgets.QTableWidget(0, 4)
        self.logs_table.setHorizontalHeaderLabels(["Time", "Username", "Action", "Details"])
        self.logs_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.logs_table.verticalHeader().setVisible(False)
        self.logs_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.logs_table.setAlternatingRowColors(True)
        lay.addWidget(self.logs_table, 1)
        return w

    def _stat_card(self, title: str):
        f = QtWidgets.QFrame()
        f.setProperty("class", "Card")
        fl = QtWidgets.QVBoxLayout(f)
        fl.setContentsMargins(12, 10, 12, 10)
        l = QtWidgets.QLabel(title)
        l.setProperty("class", "Muted")
        v = QtWidgets.QLabel("0")
        v.setProperty("class", "StatValue")
        fl.addWidget(l)
        fl.addWidget(v)
        return f, v

    # ------------------------------------------------------------------
    # 2. Users Management Tab
    # ------------------------------------------------------------------
    def _build_users_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(10)

        bar = QtWidgets.QHBoxLayout()
        btn_add = QtWidgets.QPushButton("+ Add User")
        btn_add.setProperty("class", "PrimaryBtn")
        btn_add.clicked.connect(self._add_user_dialog)
        btn_edit = QtWidgets.QPushButton("Edit Selected User")
        btn_edit.setProperty("class", "SecondaryBtn")
        btn_edit.clicked.connect(self._edit_user_dialog)
        btn_del = QtWidgets.QPushButton("Delete Selected User")
        btn_del.setProperty("class", "DangerBtn")
        btn_del.clicked.connect(self._delete_selected_user)
        bar.addWidget(btn_add)
        bar.addWidget(btn_edit)
        bar.addWidget(btn_del)
        bar.addStretch(1)
        lay.addLayout(bar)

        self.users_table = QtWidgets.QTableWidget(0, 7)
        self.users_table.setHorizontalHeaderLabels(
            ["ID", "Username", "Full Name", "Email", "Role", "Status", "Credits"]
        )
        self.users_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.users_table.verticalHeader().setVisible(False)
        self.users_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.users_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.users_table.setAlternatingRowColors(True)
        lay.addWidget(self.users_table, 1)
        return w

    # ------------------------------------------------------------------
    # 3. Matches Management Tab
    # ------------------------------------------------------------------
    def _build_matches_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(10)

        bar = QtWidgets.QHBoxLayout()
        btn_add = QtWidgets.QPushButton("+ Add Match")
        btn_add.setProperty("class", "PrimaryBtn")
        btn_add.clicked.connect(self._add_match_dialog)
        btn_edit = QtWidgets.QPushButton("Edit Match")
        btn_edit.setProperty("class", "SecondaryBtn")
        btn_edit.clicked.connect(self._edit_match_dialog)
        btn_squad = QtWidgets.QPushButton("Manage Match Squad")
        btn_squad.setProperty("class", "SecondaryBtn")
        btn_squad.clicked.connect(self._manage_match_squad_dialog)
        btn_del = QtWidgets.QPushButton("Delete Match")
        btn_del.setProperty("class", "DangerBtn")
        btn_del.clicked.connect(self._delete_selected_match)

        bar.addWidget(btn_add)
        bar.addWidget(btn_edit)
        bar.addWidget(btn_squad)
        bar.addWidget(btn_del)
        bar.addStretch(1)
        lay.addLayout(bar)

        self.matches_table = QtWidgets.QTableWidget(0, 7)
        self.matches_table.setHorizontalHeaderLabels(
            ["ID", "Title", "Teams", "Format", "Status", "Source", "Venue"]
        )
        self.matches_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.matches_table.verticalHeader().setVisible(False)
        self.matches_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.matches_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.matches_table.setAlternatingRowColors(True)
        lay.addWidget(self.matches_table, 1)
        return w

    # ------------------------------------------------------------------
    # 4. Cricket Teams Tab
    # ------------------------------------------------------------------
    def _build_cricket_teams_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(10)

        bar = QtWidgets.QHBoxLayout()
        btn_add = QtWidgets.QPushButton("+ Add Cricket Team")
        btn_add.setProperty("class", "PrimaryBtn")
        btn_add.clicked.connect(self._add_cricket_team_dialog)
        btn_edit = QtWidgets.QPushButton("Edit Team")
        btn_edit.setProperty("class", "SecondaryBtn")
        btn_edit.clicked.connect(self._edit_cricket_team_dialog)
        btn_del = QtWidgets.QPushButton("Delete Team")
        btn_del.setProperty("class", "DangerBtn")
        btn_del.clicked.connect(self._delete_selected_cricket_team)
        bar.addWidget(btn_add)
        bar.addWidget(btn_edit)
        bar.addWidget(btn_del)
        bar.addStretch(1)
        lay.addLayout(bar)

        self.ct_table = QtWidgets.QTableWidget(0, 6)
        self.ct_table.setHorizontalHeaderLabels(
            ["ID", "Code", "Team Name", "Country", "Colors", "Active"]
        )
        self.ct_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.ct_table.verticalHeader().setVisible(False)
        self.ct_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.ct_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.ct_table.setAlternatingRowColors(True)
        lay.addWidget(self.ct_table, 1)
        return w

    # ------------------------------------------------------------------
    # 5. Players Management Tab
    # ------------------------------------------------------------------
    def _build_players_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(10)

        # Prominent 5-Category Tabs for Admin Player Management
        cat_bar = QtWidgets.QHBoxLayout()
        cat_bar.setSpacing(6)
        self.p_cat_group = QtWidgets.QButtonGroup(self)
        self.p_cat_buttons: Dict[str, QtWidgets.QPushButton] = {}
        self.p_active_category: str = "ALL"
        for key, icon, short_lbl, sub_lbl in (
            ("ALL", "📋", "All Players", "Every Role"),
            ("WK", "🧤", "WK", "Wicketkeeper"),
            ("BAT", "🏏", "BAT", "Batsman"),
            ("AR", "⚡", "AR", "All-Rounder"),
            ("BOWL", "🎯", "BOWL", "Bowler"),
        ):
            btn = QtWidgets.QPushButton(f"{icon} {short_lbl}\n{sub_lbl}")
            btn.setCheckable(True)
            btn.setProperty("class", "FilterTab")
            btn.setMinimumHeight(46)
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            if key == "ALL":
                btn.setChecked(True)
            btn.clicked.connect(lambda _, k=key: self._on_admin_player_cat(k))
            self.p_cat_group.addButton(btn)
            self.p_cat_buttons[key] = btn
            cat_bar.addWidget(btn, 1)
        lay.addLayout(cat_bar)

        bar = QtWidgets.QHBoxLayout()
        self.p_search = QtWidgets.QLineEdit()
        self.p_search.setPlaceholderText("Search players by name, team, or category...")
        self.p_search.textChanged.connect(self._populate_players_table)
        bar.addWidget(self.p_search, 1)

        btn_add = QtWidgets.QPushButton("+ Add Player")
        btn_add.setProperty("class", "PrimaryBtn")
        btn_add.clicked.connect(self._add_player_dialog)
        btn_edit = QtWidgets.QPushButton("Edit Player")
        btn_edit.setProperty("class", "SecondaryBtn")
        btn_edit.clicked.connect(self._edit_player_dialog)
        btn_assign = QtWidgets.QPushButton("Assign to Match")
        btn_assign.setProperty("class", "SecondaryBtn")
        btn_assign.clicked.connect(self._assign_player_to_match_dialog)
        btn_del = QtWidgets.QPushButton("Delete Player")
        btn_del.setProperty("class", "DangerBtn")
        btn_del.clicked.connect(self._delete_selected_player)

        for b in (btn_add, btn_edit, btn_assign, btn_del):
            bar.addWidget(b)
        lay.addLayout(bar)

        self.players_table = QtWidgets.QTableWidget(0, 8)
        self.players_table.setHorizontalHeaderLabels(
            ["ID", "Name", "Team", "Category", "Credits", "Batting Style", "Bowling Style", "Status"]
        )
        self.players_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.players_table.verticalHeader().setVisible(False)
        self.players_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.players_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.players_table.setAlternatingRowColors(True)
        lay.addWidget(self.players_table, 1)
        return w

    # ------------------------------------------------------------------
    # 6. Contests Management Tab
    # ------------------------------------------------------------------
    def _build_contests_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(10)

        bar = QtWidgets.QHBoxLayout()
        btn_add = QtWidgets.QPushButton("+ Create Contest")
        btn_add.setProperty("class", "PrimaryBtn")
        btn_add.clicked.connect(self._add_contest_dialog)
        btn_edit = QtWidgets.QPushButton("Edit Contest")
        btn_edit.setProperty("class", "SecondaryBtn")
        btn_edit.clicked.connect(self._edit_contest_dialog)
        btn_part = QtWidgets.QPushButton("View Participants")
        btn_part.setProperty("class", "SecondaryBtn")
        btn_part.clicked.connect(self._view_contest_participants)
        btn_del = QtWidgets.QPushButton("Delete Contest")
        btn_del.setProperty("class", "DangerBtn")
        btn_del.clicked.connect(self._delete_selected_contest)
        for b in (btn_add, btn_edit, btn_part, btn_del):
            bar.addWidget(b)
        bar.addStretch(1)
        lay.addLayout(bar)

        self.contests_table = QtWidgets.QTableWidget(0, 7)
        self.contests_table.setHorizontalHeaderLabels(
            ["ID", "Contest Name", "Match", "Entry Credits", "Prize Pts", "Spots", "Status"]
        )
        self.contests_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.contests_table.verticalHeader().setVisible(False)
        self.contests_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.contests_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.contests_table.setAlternatingRowColors(True)
        lay.addWidget(self.contests_table, 1)
        return w

    # ------------------------------------------------------------------
    # 7. Scoring Rules & Match Stats Tab
    # ------------------------------------------------------------------
    def _build_scoring_tab(self) -> QtWidgets.QWidget:
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        w = QtWidgets.QWidget()
        scroll.setWidget(w)
        lay = QtWidgets.QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 8, 8)
        lay.setSpacing(14)

        # Section A: Configure Scoring Rules
        rule_card = QtWidgets.QFrame()
        rule_card.setProperty("class", "Card")
        rl = QtWidgets.QVBoxLayout(rule_card)
        rl.setContentsMargins(16, 14, 16, 14)
        rl.setSpacing(10)

        r_hdr = QtWidgets.QHBoxLayout()
        r_hdr.addWidget(QtWidgets.QLabel("<b>Configure Scoring Rules by Match Format:</b>"))
        self.sc_fmt = QtWidgets.QComboBox()
        self.sc_fmt.addItems(["T20", "ODI", "TEST"])
        self.sc_fmt.currentIndexChanged.connect(self._load_scoring_rule_fields)
        r_hdr.addWidget(self.sc_fmt)
        r_hdr.addStretch(1)
        btn_save_rules = QtWidgets.QPushButton("Save Rules & Recalculate All Matches")
        btn_save_rules.setProperty("class", "PrimaryBtn")
        btn_save_rules.clicked.connect(self._save_scoring_rules)
        r_hdr.addWidget(btn_save_rules)
        rl.addLayout(r_hdr)

        r_grid = QtWidgets.QGridLayout()
        r_grid.setSpacing(8)
        self.rule_spins: Dict[str, QtWidgets.QDoubleSpinBox] = {}
        rule_fields = [
            ("run_points", "Run Pts"), ("four_bonus", "Four Bonus"), ("six_bonus", "Six Bonus"),
            ("fifty_bonus", "50 Bonus"), ("century_bonus", "100 Bonus"), ("duck_penalty", "Duck Penalty"),
            ("wicket_points", "Wicket Pts"), ("bowled_lbw_bonus", "Bowled/LBW Bonus"), ("maiden_points", "Maiden Pts"),
            ("catch_points", "Catch Pts"), ("stumping_points", "Stumping Pts"), ("run_out_points", "Run-out Pts"),
            ("captain_multiplier", "Captain Mult"), ("vice_captain_multiplier", "VC Mult"),
        ]
        for idx, (key, label) in enumerate(rule_fields):
            sp = QtWidgets.QDoubleSpinBox()
            sp.setRange(-20.0, 100.0)
            sp.setSingleStep(0.5)
            sp.setDecimals(1)
            self.rule_spins[key] = sp
            r, c = divmod(idx, 3)
            r_grid.addWidget(QtWidgets.QLabel(label + ":"), r, c * 2)
            r_grid.addWidget(sp, r, c * 2 + 1)
        rl.addLayout(r_grid)
        lay.addWidget(rule_card)

        # Section B: Update Player Match Statistics
        stat_card = QtWidgets.QFrame()
        stat_card.setProperty("class", "Card")
        sl = QtWidgets.QVBoxLayout(stat_card)
        sl.setContentsMargins(16, 14, 16, 14)
        sl.setSpacing(10)

        s_hdr = QtWidgets.QHBoxLayout()
        s_hdr.addWidget(QtWidgets.QLabel("<b>Update Player Match Statistics:</b>"))
        self.st_match = QtWidgets.QComboBox()
        self.st_match.setMinimumWidth(240)
        self.st_match.currentIndexChanged.connect(self._on_stat_match_changed)
        self.st_player = QtWidgets.QComboBox()
        self.st_player.setMinimumWidth(220)
        self.st_player.currentIndexChanged.connect(self._on_stat_player_changed)
        s_hdr.addWidget(self.st_match)
        s_hdr.addWidget(self.st_player)
        s_hdr.addStretch(1)
        sl.addLayout(s_hdr)

        s_grid = QtWidgets.QGridLayout()
        s_grid.setSpacing(8)
        self.st_spins: Dict[str, QtWidgets.QSpinBox] = {}
        stat_fields = [
            ("runs", "Runs"), ("balls_faced", "Balls Faced"), ("fours", "Fours"),
            ("sixes", "Sixes"), ("balls_bowled", "Balls Bowled"), ("maidens", "Maidens"),
            ("runs_conceded", "Runs Conceded"), ("wickets", "Wickets"), ("bowled_lbw", "Bowled/LBW"),
            ("catches", "Catches"), ("stumpings", "Stumpings"), ("run_outs", "Run-outs"),
        ]
        for idx, (key, label) in enumerate(stat_fields):
            sp = QtWidgets.QSpinBox()
            sp.setRange(0, 500)
            self.st_spins[key] = sp
            r, c = divmod(idx, 3)
            s_grid.addWidget(QtWidgets.QLabel(label + ":"), r, c * 2)
            s_grid.addWidget(sp, r, c * 2 + 1)
        sl.addLayout(s_grid)

        b_row = QtWidgets.QHBoxLayout()
        self.st_chk_out = QtWidgets.QCheckBox("Dismissed (is out)")
        b_row.addWidget(self.st_chk_out)
        b_row.addStretch(1)
        btn_save_stat = QtWidgets.QPushButton("Save Player Stats & Recalculate Points")
        btn_save_stat.setProperty("class", "PrimaryBtn")
        btn_save_stat.clicked.connect(self._save_player_stats)
        b_row.addWidget(btn_save_stat)
        sl.addLayout(b_row)
        lay.addWidget(stat_card)

        return scroll

    # ------------------------------------------------------------------
    # Refresh & Population Logic
    # ------------------------------------------------------------------
    def refresh_data(self) -> None:
        if not self._check_admin():
            self.access_stack.setCurrentIndex(0)
            return
        self.access_stack.setCurrentIndex(1)

        # Analytics
        an = self.db.get_admin_analytics()
        self.an_users[1].setText(str(an["total_users"]))
        self.an_matches[1].setText(str(an["total_matches"]))
        self.an_players[1].setText(str(an["total_players"]))
        self.an_teams[1].setText(str(an["total_teams"]))
        self.an_contests[1].setText(str(an["total_contests"]))
        self.an_entries[1].setText(str(an["total_entries"]))

        logs = an["recent_logs"]
        self.logs_table.setRowCount(len(logs))
        for idx, lg in enumerate(logs):
            for c_idx, val in enumerate(
                (lg["created_at"], lg["username"], lg["action"], lg["details"])
            ):
                self.logs_table.setItem(idx, c_idx, QtWidgets.QTableWidgetItem(str(val)))

        # Users
        self._users_cache = self.db.get_all_users()
        self.users_table.setRowCount(len(self._users_cache))
        for idx, u in enumerate(self._users_cache):
            vals = [
                str(u["id"]), u["username"], u.get("full_name") or u["display_name"],
                u["email"], u["role"].upper(), u["status"], str(u["virtual_credits"]),
            ]
            for c_idx, val in enumerate(vals):
                it = QtWidgets.QTableWidgetItem(val)
                it.setTextAlignment(QtCore.Qt.AlignCenter)
                self.users_table.setItem(idx, c_idx, it)

        # Matches
        self._matches_cache = self.db.get_matches("ALL")
        self.matches_table.setRowCount(len(self._matches_cache))
        for idx, m in enumerate(self._matches_cache):
            vals = [
                str(m["id"]), m["title"], f"{m['team_a']} vs {m['team_b']}",
                m.get("match_format", "T20"), m["status"], m.get("data_source", "SIMULATED"), m["venue"],
            ]
            for c_idx, val in enumerate(vals):
                it = QtWidgets.QTableWidgetItem(val)
                if c_idx != 1:
                    it.setTextAlignment(QtCore.Qt.AlignCenter)
                self.matches_table.setItem(idx, c_idx, it)

        # Cricket Teams
        self._ct_cache = self.db.get_cricket_teams()
        self.ct_table.setRowCount(len(self._ct_cache))
        for idx, t in enumerate(self._ct_cache):
            vals = [
                str(t["id"]), t["code"], t["name"], t["country"],
                f"{t['primary_color']} / {t['accent_color']}",
                "Yes" if t["is_active"] else "No",
            ]
            for c_idx, val in enumerate(vals):
                it = QtWidgets.QTableWidgetItem(val)
                it.setTextAlignment(QtCore.Qt.AlignCenter)
                self.ct_table.setItem(idx, c_idx, it)

        # Players
        self._populate_players_table()

        # Contests
        self._contests_cache = self.db.get_contests()
        self.contests_table.setRowCount(len(self._contests_cache))
        for idx, c in enumerate(self._contests_cache):
            vals = [
                str(c["id"]), c["name"], f"{c['team_a']} vs {c['team_b']}",
                str(c["entry_credits"]), str(c["prize_points"]),
                f"{c['participants_count']}/{c['max_spots']}", c.get("status", "OPEN"),
            ]
            for c_idx, val in enumerate(vals):
                it = QtWidgets.QTableWidgetItem(val)
                if c_idx != 1:
                    it.setTextAlignment(QtCore.Qt.AlignCenter)
                self.contests_table.setItem(idx, c_idx, it)

        # Scoring & Stats dropdowns
        self._load_scoring_rule_fields()
        self.st_match.blockSignals(True)
        prev_m = self.st_match.currentData()
        self.st_match.clear()
        for m in self._matches_cache:
            self.st_match.addItem(f"#{m['id']} {m['team_a']}v{m['team_b']} ({m['status']})", m["id"])
        if prev_m:
            idx = self.st_match.findData(prev_m)
            if idx >= 0:
                self.st_match.setCurrentIndex(idx)
        self.st_match.blockSignals(False)
        self._on_stat_match_changed()

    def _on_admin_player_cat(self, cat_key: str) -> None:
        self.p_active_category = cat_key
        self._populate_players_table()

    def _populate_players_table(self) -> None:
        counts = self.db.get_category_counts()
        for key, icon, short_lbl, sub_lbl in (
            ("ALL", "📋", "All Players", "Every Role"),
            ("WK", "🧤", "WK", "Wicketkeeper"),
            ("BAT", "🏏", "BAT", "Batsman"),
            ("AR", "⚡", "AR", "All-Rounder"),
            ("BOWL", "🎯", "BOWL", "Bowler"),
        ):
            self.p_cat_buttons[key].setText(
                f"{icon} {short_lbl} ({counts.get(key, 0)})\n{sub_lbl}"
            )

        filtered = self.db.get_players_by_category(
            role=self.p_active_category,
            search_query=self.p_search.text(),
        )
        self._players_cache = filtered
        self.players_table.setRowCount(len(filtered))
        for idx, p in enumerate(filtered):
            vals = [
                str(p["id"]), p["name"], p["country_team"], p["role"],
                f"{p['credits']:.1f}", p.get("batting_style", ""),
                p.get("bowling_style", ""), p.get("availability_status", "Available"),
            ]
            for c_idx, val in enumerate(vals):
                it = QtWidgets.QTableWidgetItem(val)
                if c_idx != 1:
                    it.setTextAlignment(QtCore.Qt.AlignCenter)
                self.players_table.setItem(idx, c_idx, it)

    # ------------------------------------------------------------------
    # CRUD Dialog Handlers
    # ------------------------------------------------------------------
    def _add_user_dialog(self) -> None:
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle("Add User")
        f = QtWidgets.QFormLayout(dlg)
        fn = QtWidgets.QLineEdit()
        un = QtWidgets.QLineEdit()
        em = QtWidgets.QLineEdit()
        pw = QtWidgets.QLineEdit()
        pw.setEchoMode(QtWidgets.QLineEdit.Password)
        rl = QtWidgets.QComboBox()
        rl.addItems(["user", "admin"])
        st = QtWidgets.QComboBox()
        st.addItems(["ACTIVE", "SUSPENDED"])
        cr = QtWidgets.QSpinBox()
        cr.setRange(0, 100000)
        cr.setValue(500)
        f.addRow("Full Name:", fn)
        f.addRow("Username:", un)
        f.addRow("Email:", em)
        f.addRow("Password:", pw)
        f.addRow("Role:", rl)
        f.addRow("Status:", st)
        f.addRow("Virtual Credits:", cr)
        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        f.addRow(btns)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            ok, msg = self.db.admin_add_user(fn.text(), un.text(), em.text(), pw.text(), rl.currentText(), st.currentText(), cr.value())
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _edit_user_dialog(self) -> None:
        row = self.users_table.currentRow()
        if row < 0 or row >= len(self._users_cache):
            QtWidgets.QMessageBox.information(self, "Select User", "Select a user row first.")
            return
        u = self._users_cache[row]
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle(f"Edit User: {u['username']}")
        f = QtWidgets.QFormLayout(dlg)
        fn = QtWidgets.QLineEdit(u.get("full_name") or u["display_name"])
        un = QtWidgets.QLineEdit(u["username"])
        em = QtWidgets.QLineEdit(u["email"])
        rl = QtWidgets.QComboBox()
        rl.addItems(["user", "admin"])
        rl.setCurrentText(u["role"])
        st = QtWidgets.QComboBox()
        st.addItems(["ACTIVE", "SUSPENDED"])
        st.setCurrentText(u["status"])
        cr = QtWidgets.QSpinBox()
        cr.setRange(0, 100000)
        cr.setValue(int(u["virtual_credits"]))
        f.addRow("Full Name:", fn)
        f.addRow("Username:", un)
        f.addRow("Email:", em)
        f.addRow("Role:", rl)
        f.addRow("Status:", st)
        f.addRow("Virtual Credits:", cr)
        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        f.addRow(btns)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            ok, msg = self.db.admin_update_user(u["id"], fn.text(), un.text(), em.text(), rl.currentText(), st.currentText(), cr.value())
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _delete_selected_user(self) -> None:
        row = self.users_table.currentRow()
        if row < 0 or row >= len(self._users_cache):
            return
        u = self._users_cache[row]
        cur = self.db.get_current_user()
        if QtWidgets.QMessageBox.question(self, "Delete User", f"Delete user '{u['username']}'?") == QtWidgets.QMessageBox.Yes:
            ok, msg = self.db.admin_delete_user(u["id"], cur["id"])
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _match_form_dialog(self, existing: Optional[Dict] = None) -> None:
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle("Edit Match" if existing else "Add Match")
        f = QtWidgets.QFormLayout(dlg)
        teams = self.db.get_cricket_teams()
        codes = [t["code"] for t in teams]

        title = QtWidgets.QLineEdit(existing["title"] if existing else "T20 Challenge Match")
        ta = QtWidgets.QComboBox()
        ta.addItems(codes)
        tb = QtWidgets.QComboBox()
        tb.addItems(codes)
        if existing:
            ta.setCurrentText(existing["team_a"])
            tb.setCurrentText(existing["team_b"])
        elif len(codes) >= 2:
            tb.setCurrentIndex(1)

        venue = QtWidgets.QLineEdit(existing["venue"] if existing else "Chinnaswamy Stadium, Bengaluru")
        mdate = QtWidgets.QLineEdit(
            existing["match_date"] if existing else (datetime.now() + timedelta(days=3)).isoformat(timespec="seconds")
        )
        fmt = QtWidgets.QComboBox()
        fmt.addItems(["T20", "ODI", "TEST"])
        if existing:
            fmt.setCurrentText(existing.get("match_format", "T20"))
        status = QtWidgets.QComboBox()
        status.addItems(["UPCOMING", "LIVE", "COMPLETED"])
        if existing:
            status.setCurrentText(existing["status"])
        src = QtWidgets.QComboBox()
        src.addItems(["SIMULATED", "OFFICIAL"])
        if existing:
            src.setCurrentText(existing.get("data_source", "SIMULATED"))
        summary = QtWidgets.QLineEdit(existing["summary"] if existing else "")

        f.addRow("Title:", title)
        f.addRow("Team A:", ta)
        f.addRow("Team B:", tb)
        f.addRow("Venue:", venue)
        f.addRow("Date/Time (ISO):", mdate)
        f.addRow("Format:", fmt)
        f.addRow("Status:", status)
        f.addRow("Data Source:", src)
        f.addRow("Summary:", summary)
        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        f.addRow(btns)

        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            if existing:
                ok, msg = self.db.update_match(
                    existing["id"], title.text(), ta.currentText(), tb.currentText(),
                    venue.text(), mdate.text(), status.currentText(), fmt.currentText(),
                    src.currentText(), summary.text(),
                )
            else:
                ok, msg, _ = self.db.add_match(
                    title.text(), ta.currentText(), tb.currentText(), venue.text(),
                    mdate.text(), status.currentText(), fmt.currentText(), src.currentText(),
                    summary.text(),
                )
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _add_match_dialog(self) -> None:
        self._match_form_dialog(None)

    def _edit_match_dialog(self) -> None:
        row = self.matches_table.currentRow()
        if row < 0 or row >= len(self._matches_cache):
            QtWidgets.QMessageBox.information(self, "Select Match", "Select a match row first.")
            return
        self._match_form_dialog(self._matches_cache[row])

    def _manage_match_squad_dialog(self) -> None:
        row = self.matches_table.currentRow()
        if row < 0 or row >= len(self._matches_cache):
            QtWidgets.QMessageBox.information(self, "Select Match", "Select a match row first.")
            return
        m = self._matches_cache[row]
        squad_ids = {p["id"] for p in self.db.get_match_squad(m["id"])}
        eligible = [p for p in self.db.get_all_players() if p["country_team"] in (m["team_a"], m["team_b"])]

        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle(f"Manage Squad — {m['team_a']} vs {m['team_b']}")
        dlg.setMinimumSize(460, 500)
        lay = QtWidgets.QVBoxLayout(dlg)
        lw = QtWidgets.QListWidget()
        for p in eligible:
            item = QtWidgets.QListWidgetItem(f"{p['name']} ({p['country_team']} • {p['role']} • {p['credits']:.1f} Cr)")
            item.setData(QtCore.Qt.UserRole, p["id"])
            item.setCheckState(QtCore.Qt.Checked if p["id"] in squad_ids else QtCore.Qt.Unchecked)
            lw.addItem(item)
        lay.addWidget(lw)
        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addWidget(btns)

        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            for idx in range(lw.count()):
                it = lw.item(idx)
                pid = it.data(QtCore.Qt.UserRole)
                if it.checkState() == QtCore.Qt.Checked and pid not in squad_ids:
                    self.db.assign_player_to_match(m["id"], pid)
                elif it.checkState() == QtCore.Qt.Unchecked and pid in squad_ids:
                    self.db.remove_player_from_match(m["id"], pid)
            self.refresh_data()
            self.on_data_changed()

    def _delete_selected_match(self) -> None:
        row = self.matches_table.currentRow()
        if row < 0 or row >= len(self._matches_cache):
            return
        m = self._matches_cache[row]
        if QtWidgets.QMessageBox.question(self, "Delete Match", f"Delete match '{m['title']}'?") == QtWidgets.QMessageBox.Yes:
            ok, msg = self.db.delete_match(m["id"])
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _add_cricket_team_dialog(self) -> None:
        self._cricket_team_dialog(None)

    def _edit_cricket_team_dialog(self) -> None:
        row = self.ct_table.currentRow()
        if row < 0 or row >= len(self._ct_cache):
            return
        self._cricket_team_dialog(self._ct_cache[row])

    def _cricket_team_dialog(self, existing: Optional[Dict]) -> None:
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle("Edit Cricket Team" if existing else "Add Cricket Team")
        f = QtWidgets.QFormLayout(dlg)
        code = QtWidgets.QLineEdit(existing["code"] if existing else "")
        name = QtWidgets.QLineEdit(existing["name"] if existing else "")
        country = QtWidgets.QLineEdit(existing["country"] if existing else "")
        p_col = QtWidgets.QLineEdit(existing["primary_color"] if existing else "#1D4ED8")
        a_col = QtWidgets.QLineEdit(existing["accent_color"] if existing else "#F59E0B")
        chk_act = QtWidgets.QCheckBox("Active")
        chk_act.setChecked(bool(existing["is_active"]) if existing else True)
        f.addRow("Code (e.g. PAK):", code)
        f.addRow("Team Name:", name)
        f.addRow("Country:", country)
        f.addRow("Primary Color:", p_col)
        f.addRow("Accent Color:", a_col)
        if existing:
            f.addRow("Status:", chk_act)
        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        f.addRow(btns)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            if existing:
                ok, msg = self.db.update_cricket_team(
                    existing["id"], code.text(), name.text(), country.text(), p_col.text(), a_col.text(), int(chk_act.isChecked())
                )
            else:
                ok, msg = self.db.add_cricket_team(code.text(), name.text(), country.text(), p_col.text(), a_col.text())
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _delete_selected_cricket_team(self) -> None:
        row = self.ct_table.currentRow()
        if row < 0 or row >= len(self._ct_cache):
            return
        t = self._ct_cache[row]
        if QtWidgets.QMessageBox.question(self, "Delete Team", f"Delete cricket team '{t['name']}'?") == QtWidgets.QMessageBox.Yes:
            ok, msg = self.db.delete_cricket_team(t["id"])
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _add_player_dialog(self) -> None:
        self._player_dialog(None)

    def _edit_player_dialog(self) -> None:
        row = self.players_table.currentRow()
        if row < 0 or row >= len(self._players_cache):
            return
        self._player_dialog(self._players_cache[row])

    def _player_dialog(self, existing: Optional[Dict]) -> None:
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle("Edit Player" if existing else "Add Player")
        f = QtWidgets.QFormLayout(dlg)
        teams = [t["code"] for t in self.db.get_cricket_teams()]

        name = QtWidgets.QLineEdit(existing["name"] if existing else "")
        team = QtWidgets.QComboBox()
        team.addItems(teams)
        if existing:
            team.setCurrentText(existing["country_team"])
        role = QtWidgets.QComboBox()
        for code, label in (
            ("WK", "🧤 WK – Wicketkeeper"),
            ("BAT", "🏏 BAT – Batsman"),
            ("AR", "⚡ AR – All-Rounder"),
            ("BOWL", "🎯 BOWL – Bowler"),
        ):
            role.addItem(label, code)
        if existing:
            r_idx = role.findData(existing["role"])
            if r_idx >= 0:
                role.setCurrentIndex(r_idx)
        credits = QtWidgets.QDoubleSpinBox()
        credits.setRange(5.0, 15.0)
        credits.setSingleStep(0.5)
        credits.setValue(float(existing["credits"]) if existing else 8.5)
        mp = QtWidgets.QSpinBox()
        mp.setRange(0, 500)
        mp.setValue(int(existing["matches_played"]) if existing else 25)
        runs = QtWidgets.QSpinBox()
        runs.setRange(0, 30000)
        runs.setValue(int(existing["total_runs"]) if existing else 500)
        wkts = QtWidgets.QSpinBox()
        wkts.setRange(0, 1500)
        wkts.setValue(int(existing["total_wickets"]) if existing else 10)
        avg = QtWidgets.QDoubleSpinBox()
        avg.setRange(0.0, 150.0)
        avg.setValue(float(existing["batting_avg"]) if existing else 28.0)
        sr = QtWidgets.QDoubleSpinBox()
        sr.setRange(0.0, 300.0)
        sr.setValue(float(existing["strike_rate"]) if existing else 135.0)
        jersey = QtWidgets.QSpinBox()
        jersey.setRange(1, 999)
        jersey.setValue(int(existing["jersey_number"]) if existing else 7)
        bat_s = QtWidgets.QLineEdit(existing.get("batting_style", "Right-hand bat") if existing else "Right-hand bat")
        bowl_s = QtWidgets.QLineEdit(existing.get("bowling_style", "Right-arm medium") if existing else "Right-arm medium")
        avail = QtWidgets.QComboBox()
        avail.addItems(["Available", "Injured", "Unavailable"])
        if existing:
            avail.setCurrentText(existing.get("availability_status", "Available"))

        f.addRow("Player Name:", name)
        f.addRow("Team:", team)
        f.addRow("Player Category:", role)
        f.addRow("Credits:", credits)
        f.addRow("Matches:", mp)
        f.addRow("Career Runs:", runs)
        f.addRow("Career Wickets:", wkts)
        f.addRow("Batting Avg:", avg)
        f.addRow("Strike Rate:", sr)
        f.addRow("Jersey #:", jersey)
        f.addRow("Batting Style:", bat_s)
        f.addRow("Bowling Style:", bowl_s)
        f.addRow("Availability:", avail)
        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        f.addRow(btns)

        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            selected_role = role.currentData() or "BAT"
            if existing:
                ok, msg = self.db.update_player(
                    existing["id"], name.text(), team.currentText(), selected_role,
                    credits.value(), mp.value(), runs.value(), wkts.value(), avg.value(),
                    sr.value(), jersey.value(), bat_s.text(), bowl_s.text(), avail.currentText(),
                    existing.get("photo_path", ""),
                )
            else:
                ok, msg, _ = self.db.add_player(
                    name.text(), team.currentText(), selected_role,
                    credits.value(), mp.value(), runs.value(), wkts.value(), avg.value(),
                    sr.value(), jersey.value(), bat_s.text(), bowl_s.text(), avail.currentText(),
                )
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _assign_player_to_match_dialog(self) -> None:
        row = self.players_table.currentRow()
        if row < 0 or row >= len(self._players_cache):
            return
        p = self._players_cache[row]
        matches = self.db.get_matches("ALL")
        labels = [f"#{m['id']} {m['team_a']} vs {m['team_b']} ({m['title']})" for m in matches]
        if not labels:
            return
        choice, ok = QtWidgets.QInputDialog.getItem(
            self, "Assign Player to Match", f"Assign {p['name']} to match:", labels, 0, False
        )
        if ok:
            mid = matches[labels.index(choice)]["id"]
            self.db.assign_player_to_match(mid, p["id"])
            QtWidgets.QMessageBox.information(self, "Assigned", f"{p['name']} assigned to match #{mid}.")

    def _delete_selected_player(self) -> None:
        row = self.players_table.currentRow()
        if row < 0 or row >= len(self._players_cache):
            return
        p = self._players_cache[row]
        if QtWidgets.QMessageBox.question(self, "Delete Player", f"Delete player '{p['name']}'?") == QtWidgets.QMessageBox.Yes:
            ok, msg = self.db.delete_player(p["id"])
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _add_contest_dialog(self) -> None:
        self._contest_dialog(None)

    def _edit_contest_dialog(self) -> None:
        row = self.contests_table.currentRow()
        if row < 0 or row >= len(self._contests_cache):
            return
        self._contest_dialog(self._contests_cache[row])

    def _contest_dialog(self, existing: Optional[Dict]) -> None:
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle("Edit Contest" if existing else "Create Contest")
        f = QtWidgets.QFormLayout(dlg)
        matches = self.db.get_matches("ALL")

        m_combo = QtWidgets.QComboBox()
        for m in matches:
            m_combo.addItem(f"#{m['id']} {m['team_a']} vs {m['team_b']} ({m['status']})", m["id"])
        if existing:
            idx = m_combo.findData(existing["match_id"])
            if idx >= 0:
                m_combo.setCurrentIndex(idx)
            m_combo.setEnabled(False)

        name = QtWidgets.QLineEdit(existing["name"] if existing else "Campus Champions Cup")
        entry_cr = QtWidgets.QSpinBox()
        entry_cr.setRange(0, 5000)
        entry_cr.setValue(int(existing["entry_credits"]) if existing else 25)
        prize = QtWidgets.QSpinBox()
        prize.setRange(0, 50000)
        prize.setValue(int(existing["prize_points"]) if existing else 300)
        spots = QtWidgets.QSpinBox()
        spots.setRange(2, 10000)
        spots.setValue(int(existing["max_spots"]) if existing else 30)
        desc = QtWidgets.QLineEdit(existing["description"] if existing else "Virtual credits contest")

        f.addRow("Match:", m_combo)
        f.addRow("Contest Name:", name)
        f.addRow("Entry Virtual Credits:", entry_cr)
        f.addRow("Virtual Prize Points:", prize)
        f.addRow("Max Participants:", spots)
        f.addRow("Description:", desc)
        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        f.addRow(btns)

        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            if existing:
                ok, msg = self.db.update_contest(existing["id"], name.text(), entry_cr.value(), prize.value(), spots.value(), desc.text())
            else:
                ok, msg = self.db.create_contest(m_combo.currentData(), name.text(), entry_cr.value(), prize.value(), spots.value(), desc.text())
            if ok:
                self.refresh_data()
                self.on_data_changed()
            else:
                QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _view_contest_participants(self) -> None:
        row = self.contests_table.currentRow()
        if row < 0 or row >= len(self._contests_cache):
            return
        details = self.db.get_contest_details(self._contests_cache[row]["id"])
        if details:
            ContestDetailsDialog(details, self).exec_()

    def _delete_selected_contest(self) -> None:
        row = self.contests_table.currentRow()
        if row < 0 or row >= len(self._contests_cache):
            return
        c = self._contests_cache[row]
        if QtWidgets.QMessageBox.question(self, "Delete Contest", f"Delete contest '{c['name']}'?") == QtWidgets.QMessageBox.Yes:
            ok, msg = self.db.delete_contest(c["id"])
            if ok:
                self.refresh_data()
                self.on_data_changed()

    def _load_scoring_rule_fields(self) -> None:
        fmt = self.sc_fmt.currentText()
        cfg = self.db.get_scoring_config_for_format(fmt)
        for key, sp in self.rule_spins.items():
            sp.setValue(float(cfg.get(key, 0.0)))

    def _save_scoring_rules(self) -> None:
        fmt = self.sc_fmt.currentText()
        cfg = {k: sp.value() for k, sp in self.rule_spins.items()}
        ok, msg = self.db.save_scoring_config_for_format(fmt, cfg)
        if ok:
            self.on_data_changed()
            QtWidgets.QMessageBox.information(self, "Scoring Updated", msg)
        else:
            QtWidgets.QMessageBox.warning(self, "Error", msg)

    def _on_stat_match_changed(self) -> None:
        mid = self.st_match.currentData()
        if not mid:
            return
        squad = self.db.get_match_squad(mid)
        self._stat_squad_cache = {p["id"]: p for p in squad}
        self.st_player.blockSignals(True)
        self.st_player.clear()
        for p in squad:
            self.st_player.addItem(f"{p['name']} ({p['country_team']} • {p['role']})", p["id"])
        self.st_player.blockSignals(False)
        self._on_stat_player_changed()

    def _on_stat_player_changed(self) -> None:
        pid = self.st_player.currentData()
        p = getattr(self, "_stat_squad_cache", {}).get(pid)
        if not p:
            return
        for key, sp in self.st_spins.items():
            sp.setValue(int(p.get(key, 0)))
        self.st_chk_out.setChecked(bool(p.get("is_out", 0)))

    def _save_player_stats(self) -> None:
        mid = self.st_match.currentData()
        pid = self.st_player.currentData()
        if not mid or not pid:
            return
        payload = {k: sp.value() for k, sp in self.st_spins.items()}
        payload["is_out"] = 1 if self.st_chk_out.isChecked() else 0
        ok, msg = self.db.update_player_match_stats(mid, pid, payload)
        if ok:
            self._on_stat_match_changed()
            self.on_data_changed()
            QtWidgets.QMessageBox.information(self, "Stats Saved", msg)
        else:
            QtWidgets.QMessageBox.warning(self, "Error", msg)
