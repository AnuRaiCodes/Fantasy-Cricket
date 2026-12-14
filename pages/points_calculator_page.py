"""
Fantasy Points Calculator & Scoring Rules Explorer Page.
"""

from typing import Dict

from PyQt5 import QtCore, QtWidgets

from database import DatabaseManager
from score_calculator import (
    apply_captain_multiplier,
    calculate_batting_points,
    calculate_bowling_points,
    calculate_fielding_points,
    get_scoring_rules_text,
)


class PointsCalculatorPage(QtWidgets.QWidget):
    """Interactive Fantasy Points Calculator, Match Breakdown Viewer, and Format Scoring Guide."""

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
        lay.setSpacing(14)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Fantasy Points Calculator")
        title.setProperty("class", "PageTitle")
        top.addWidget(title)
        top.addStretch(1)

        self.btn_tab_sim = QtWidgets.QPushButton("Interactive Calculator")
        self.btn_tab_sim.setCheckable(True)
        self.btn_tab_sim.setChecked(True)
        self.btn_tab_sim.setProperty("class", "FilterTab")
        self.btn_tab_sim.clicked.connect(lambda: self._switch_tab(0))

        self.btn_tab_match = QtWidgets.QPushButton("Match Points Breakdown")
        self.btn_tab_match.setCheckable(True)
        self.btn_tab_match.setProperty("class", "FilterTab")
        self.btn_tab_match.clicked.connect(lambda: self._switch_tab(1))

        self.btn_tab_rules = QtWidgets.QPushButton("Scoring Rules by Format")
        self.btn_tab_rules.setCheckable(True)
        self.btn_tab_rules.setProperty("class", "FilterTab")
        self.btn_tab_rules.clicked.connect(lambda: self._switch_tab(2))

        grp = QtWidgets.QButtonGroup(self)
        for b in (self.btn_tab_sim, self.btn_tab_match, self.btn_tab_rules):
            grp.addButton(b)
            top.addWidget(b)
        lay.addLayout(top)

        self.stack = QtWidgets.QStackedWidget()
        lay.addWidget(self.stack, 1)

        self.stack.addWidget(self._build_simulator_tab())
        self.stack.addWidget(self._build_match_breakdown_tab())
        self.stack.addWidget(self._build_rules_tab())

    def _switch_tab(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)
        if idx == 1:
            self._load_match_breakdown()
        elif idx == 2:
            self._render_rules()

    def _build_simulator_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QHBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(16)

        # Left Form
        form_card = QtWidgets.QFrame()
        form_card.setProperty("class", "Card")
        fl = QtWidgets.QVBoxLayout(form_card)
        fl.setContentsMargins(16, 14, 16, 14)
        fl.setSpacing(12)

        hdr = QtWidgets.QHBoxLayout()
        hdr.addWidget(QtWidgets.QLabel("<b>Match Format:</b>"))
        self.sim_format = QtWidgets.QComboBox()
        self.sim_format.addItems(["T20", "ODI", "TEST"])
        self.sim_format.currentIndexChanged.connect(self._recalculate_sim)
        hdr.addWidget(self.sim_format)

        hdr.addWidget(QtWidgets.QLabel("<b>Role Multiplier:</b>"))
        self.sim_mult = QtWidgets.QComboBox()
        self.sim_mult.addItem("Standard (1.0x)", "1x")
        self.sim_mult.addItem("Captain (2.0x)", "C")
        self.sim_mult.addItem("Vice-Captain (1.5x)", "VC")
        self.sim_mult.currentIndexChanged.connect(self._recalculate_sim)
        hdr.addWidget(self.sim_mult)
        fl.addLayout(hdr)

        grid = QtWidgets.QGridLayout()
        grid.setSpacing(8)
        self.sp_runs = self._spin(0, 400, 55)
        self.sp_balls = self._spin(0, 600, 35)
        self.sp_fours = self._spin(0, 60, 5)
        self.sp_sixes = self._spin(0, 40, 2)
        self.chk_duck = QtWidgets.QCheckBox("Dismissed (Out for Duck if 0 runs)")
        self.chk_duck.toggled.connect(self._recalculate_sim)

        self.sp_balls_bowled = self._spin(0, 300, 24)
        self.sp_maidens = self._spin(0, 30, 1)
        self.sp_runs_conc = self._spin(0, 300, 22)
        self.sp_wkts = self._spin(0, 10, 2)
        self.sp_bowled_lbw = self._spin(0, 10, 1)

        self.sp_catches = self._spin(0, 10, 1)
        self.sp_stumpings = self._spin(0, 10, 0)
        self.sp_runouts = self._spin(0, 10, 0)

        rows = [
            ("Batting Runs", self.sp_runs, "Bowling Balls Bowled", self.sp_balls_bowled),
            ("Balls Faced", self.sp_balls, "Maiden Overs", self.sp_maidens),
            ("Fours (4s)", self.sp_fours, "Runs Conceded", self.sp_runs_conc),
            ("Sixes (6s)", self.sp_sixes, "Wickets Taken", self.sp_wkts),
            ("Catches", self.sp_catches, "Bowled / LBW Wkts", self.sp_bowled_lbw),
            ("Stumpings", self.sp_stumpings, "Run-outs", self.sp_runouts),
        ]
        for r_idx, (l1, w1, l2, w2) in enumerate(rows):
            grid.addWidget(QtWidgets.QLabel(l1 + ":"), r_idx, 0)
            grid.addWidget(w1, r_idx, 1)
            grid.addWidget(QtWidgets.QLabel(l2 + ":"), r_idx, 2)
            grid.addWidget(w2, r_idx, 3)

        fl.addLayout(grid)
        fl.addWidget(self.chk_duck)

        btn_row = QtWidgets.QHBoxLayout()
        btn_reset = QtWidgets.QPushButton("Reset Inputs to Zero")
        btn_reset.setProperty("class", "SecondaryBtn")
        btn_reset.clicked.connect(self._reset_sim_inputs)
        btn_row.addWidget(btn_reset)
        btn_row.addStretch(1)
        fl.addLayout(btn_row)
        fl.addStretch(1)

        lay.addWidget(form_card, 3)

        # Right Breakdown Card
        out_card = QtWidgets.QFrame()
        out_card.setProperty("class", "HighlightCard")
        ol = QtWidgets.QVBoxLayout(out_card)
        ol.setContentsMargins(18, 18, 18, 18)
        ol.setSpacing(12)

        o_title = QtWidgets.QLabel("Calculated Points Breakdown")
        o_title.setProperty("class", "SectionTitle")
        ol.addWidget(o_title)

        self.lbl_sim_result = QtWidgets.QLabel()
        self.lbl_sim_result.setWordWrap(True)
        ol.addWidget(self.lbl_sim_result)
        ol.addStretch(1)
        lay.addWidget(out_card, 2)

        self._recalculate_sim()
        return w

    def _spin(self, lo: int, hi: int, val: int) -> QtWidgets.QSpinBox:
        sb = QtWidgets.QSpinBox()
        sb.setRange(lo, hi)
        sb.setValue(val)
        sb.valueChanged.connect(self._recalculate_sim)
        return sb

    def _reset_sim_inputs(self) -> None:
        for sb in (
            self.sp_runs, self.sp_balls, self.sp_fours, self.sp_sixes,
            self.sp_balls_bowled, self.sp_maidens, self.sp_runs_conc,
            self.sp_wkts, self.sp_bowled_lbw, self.sp_catches,
            self.sp_stumpings, self.sp_runouts,
        ):
            sb.setValue(0)
        self.chk_duck.setChecked(False)

    def _recalculate_sim(self) -> None:
        fmt = self.sim_format.currentText()
        cfg = self.db.get_scoring_config_for_format(fmt)

        bat = calculate_batting_points(
            self.sp_runs.value(),
            self.sp_balls.value(),
            self.sp_fours.value(),
            self.sp_sixes.value(),
            is_out=self.chk_duck.isChecked(),
            match_format=fmt,
            config=cfg,
        )
        bowl = calculate_bowling_points(
            self.sp_balls_bowled.value(),
            self.sp_maidens.value(),
            self.sp_runs_conc.value(),
            self.sp_wkts.value(),
            bowled_lbw=self.sp_bowled_lbw.value(),
            match_format=fmt,
            config=cfg,
        )
        fld = calculate_fielding_points(
            self.sp_catches.value(),
            self.sp_stumpings.value(),
            self.sp_runouts.value(),
            match_format=fmt,
            config=cfg,
        )
        base = round(bat + bowl + fld, 1)
        mult_mode = self.sim_mult.currentData()
        final = apply_captain_multiplier(
            base,
            is_captain=(mult_mode == "C"),
            is_vice_captain=(mult_mode == "VC"),
            config=cfg,
        )
        sr = (self.sp_runs.value() / self.sp_balls.value() * 100.0) if self.sp_balls.value() > 0 else 0.0
        er = (self.sp_runs_conc.value() / (self.sp_balls_bowled.value() / 6.0)) if self.sp_balls_bowled.value() > 0 else 0.0

        self.lbl_sim_result.setText(
            f"<span style='color:#94A3B8;'>Format: <b>{fmt}</b> (live DB config)</span><br><br>"
            f"<b>Batting Points:</b> <span style='color:#38BDF8;'>{bat:.1f}</span> "
            f"<span style='color:#94A3B8;'>(SR: {sr:.1f})</span><br>"
            f"<b>Bowling Points:</b> <span style='color:#38BDF8;'>{bowl:.1f}</span> "
            f"<span style='color:#94A3B8;'>(Econ: {er:.2f})</span><br>"
            f"<b>Fielding Points:</b> <span style='color:#38BDF8;'>{fld:.1f}</span><br><br>"
            f"<b>Base Total (1x):</b> <span style='color:#FBBF24;font-size:12pt;'>{base:.1f} pts</span><br><br>"
            f"<span style='font-size:18pt;font-weight:800;color:#10B981;'>Final: {final:.1f} pts</span>"
        )

    def _build_match_breakdown_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(10)

        top = QtWidgets.QHBoxLayout()
        top.addWidget(QtWidgets.QLabel("Select Match:"))
        self.combo_match = QtWidgets.QComboBox()
        self.combo_match.setMinimumWidth(300)
        self.combo_match.currentIndexChanged.connect(self._load_match_breakdown)
        top.addWidget(self.combo_match)

        btn_recalc = QtWidgets.QPushButton("↻ Recalculate Match Points")
        btn_recalc.setProperty("class", "PrimaryBtn")
        btn_recalc.clicked.connect(self._recalc_selected_match)
        top.addWidget(btn_recalc)
        top.addStretch(1)
        lay.addLayout(top)

        self.bd_table = QtWidgets.QTableWidget(0, 8)
        self.bd_table.setHorizontalHeaderLabels(
            ["Player", "Team", "Role", "Runs", "Wickets", "Catches/St/RO", "Base Pts", "Status"]
        )
        self.bd_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.bd_table.verticalHeader().setVisible(False)
        self.bd_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.bd_table.setAlternatingRowColors(True)
        lay.addWidget(self.bd_table, 1)
        return w

    def _build_rules_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(10)

        top = QtWidgets.QHBoxLayout()
        top.addWidget(QtWidgets.QLabel("Format:"))
        self.rules_fmt = QtWidgets.QComboBox()
        self.rules_fmt.addItems(["T20", "ODI", "TEST"])
        self.rules_fmt.currentIndexChanged.connect(self._render_rules)
        top.addWidget(self.rules_fmt)
        top.addStretch(1)
        lay.addLayout(top)

        self.lbl_rules_body = QtWidgets.QLabel()
        self.lbl_rules_body.setWordWrap(True)
        self.lbl_rules_body.setStyleSheet(
            "background-color: #131C2E; border: 1px solid #243247; border-radius: 10px; "
            "padding: 18px; color: #E2E8F0; font-size: 10.5pt; line-height: 1.5;"
        )
        lay.addWidget(self.lbl_rules_body, 1)
        return w

    def _render_rules(self) -> None:
        fmt = self.rules_fmt.currentText()
        cfg = self.db.get_scoring_config_for_format(fmt)
        self.lbl_rules_body.setText(get_scoring_rules_text(fmt, cfg).replace("\n", "<br>"))

    def refresh_data(self) -> None:
        self.combo_match.blockSignals(True)
        prev = self.combo_match.currentData()
        self.combo_match.clear()
        for m in self.db.get_matches("ALL"):
            self.combo_match.addItem(
                f"{m['team_a']} vs {m['team_b']} — {m['title']} ({m.get('match_format', 'T20')} • {m['status']})",
                m["id"],
            )
        if prev is not None:
            idx = self.combo_match.findData(prev)
            if idx >= 0:
                self.combo_match.setCurrentIndex(idx)
        self.combo_match.blockSignals(False)
        self._load_match_breakdown()
        self._render_rules()
        self._recalculate_sim()

    def _load_match_breakdown(self) -> None:
        mid = self.combo_match.currentData()
        if not mid:
            return
        squad = self.db.get_match_squad(mid)
        self.bd_table.setRowCount(len(squad))
        for idx, p in enumerate(squad):
            field_cnt = p["catches"] + p["stumpings"] + p["run_outs"]
            vals = [
                p["name"],
                p["country_team"],
                p["role"],
                f"{p['runs']} ({p['balls_faced']}b)",
                f"{p['wickets']} ({p['runs_conceded']}r)",
                str(field_cnt),
                f"{p['fantasy_points']:.1f}",
                p.get("availability_status", "Available"),
            ]
            for c_idx, v in enumerate(vals):
                it = QtWidgets.QTableWidgetItem(v)
                if c_idx > 0:
                    it.setTextAlignment(QtCore.Qt.AlignCenter)
                self.bd_table.setItem(idx, c_idx, it)

    def _recalc_selected_match(self) -> None:
        mid = self.combo_match.currentData()
        if not mid:
            return
        ok, msg = self.db.recalculate_match_points(mid)
        self._load_match_breakdown()
        if ok:
            QtWidgets.QMessageBox.information(self, "Points Recalculated", msg)
