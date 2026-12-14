"""
Database Management Page (Admin-Protected):
Inspect SQLite tables, run integrity checks, backup DB, export CSV, and reset demo data.
"""

from typing import Callable

from PyQt5 import QtCore, QtWidgets

from database import DatabaseManager


class DatabaseManagementPage(QtWidgets.QWidget):
    """Provides SQLite database diagnostics, backup, CSV export, and demo reset."""

    def __init__(
        self, db: DatabaseManager, on_data_reset: Callable[[], None]
    ) -> None:
        super().__init__()
        self.db = db
        self.on_data_reset = on_data_reset
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Database Management (SQLite)")
        title.setProperty("class", "PageTitle")
        top.addWidget(title)
        top.addStretch(1)
        self.btn_refresh = QtWidgets.QPushButton("↻ Refresh Diagnostics")
        self.btn_refresh.setProperty("class", "SecondaryBtn")
        self.btn_refresh.clicked.connect(self.refresh_data)
        top.addWidget(self.btn_refresh)
        lay.addLayout(top)

        self.stack = QtWidgets.QStackedWidget()
        lay.addWidget(self.stack, 1)

        # Locked state
        locked = QtWidgets.QFrame()
        locked.setProperty("class", "Card")
        ll = QtWidgets.QVBoxLayout(locked)
        ll.setAlignment(QtCore.Qt.AlignCenter)
        lbl_lock = QtWidgets.QLabel(
            "<b style='font-size:15pt;color:#F87171;'>Admin Privileges Required</b><br><br>"
            "Log in as Administrator to manage database backups, CSV exports, or reset data."
        )
        lbl_lock.setAlignment(QtCore.Qt.AlignCenter)
        ll.addWidget(lbl_lock)
        self.stack.addWidget(locked)

        # Active DB panel
        panel = QtWidgets.QWidget()
        pl = QtWidgets.QVBoxLayout(panel)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(14)

        info_card = QtWidgets.QFrame()
        info_card.setProperty("class", "HighlightCard")
        il = QtWidgets.QVBoxLayout(info_card)
        il.setContentsMargins(16, 14, 16, 14)
        self.lbl_db_meta = QtWidgets.QLabel()
        self.lbl_db_meta.setWordWrap(True)
        il.addWidget(self.lbl_db_meta)
        pl.addWidget(info_card)

        act_row = QtWidgets.QHBoxLayout()
        self.btn_backup = QtWidgets.QPushButton("Backup SQLite Database...")
        self.btn_backup.setProperty("class", "PrimaryBtn")
        self.btn_backup.clicked.connect(self._backup_db)

        self.combo_export_tbl = QtWidgets.QComboBox()
        self.combo_export_tbl.setMinimumWidth(200)
        self.btn_export = QtWidgets.QPushButton("Export Table to CSV...")
        self.btn_export.setProperty("class", "SecondaryBtn")
        self.btn_export.clicked.connect(self._export_csv)

        self.btn_reset = QtWidgets.QPushButton("Reset Demo Data")
        self.btn_reset.setProperty("class", "DangerBtn")
        self.btn_reset.clicked.connect(self._reset_demo)

        act_row.addWidget(self.btn_backup)
        act_row.addWidget(self.combo_export_tbl)
        act_row.addWidget(self.btn_export)
        act_row.addStretch(1)
        act_row.addWidget(self.btn_reset)
        pl.addLayout(act_row)

        self.table = QtWidgets.QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Relational Table Name", "Record Count"])
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        pl.addWidget(self.table, 1)

        self.stack.addWidget(panel)

    def refresh_data(self) -> None:
        user = self.db.get_current_user()
        if user.get("role") != "admin":
            self.stack.setCurrentIndex(0)
            return
        self.stack.setCurrentIndex(1)

        ov = self.db.get_database_overview()
        self.lbl_db_meta.setText(
            f"<b>Database File:</b> <code>{ov['db_path']}</code><br>"
            f"<b>File Size:</b> {ov['size_kb']} KB  |  "
            f"<b>SQLite Integrity Check:</b> <span style='color:#10B981;font-weight:700;'>{ov['integrity'].upper()}</span>"
        )

        counts = ov["table_counts"]
        self.combo_export_tbl.clear()
        self.table.setRowCount(len(counts))
        for idx, (tbl, cnt) in enumerate(counts.items()):
            self.combo_export_tbl.addItem(tbl)
            it_name = QtWidgets.QTableWidgetItem(tbl)
            it_cnt = QtWidgets.QTableWidgetItem(str(cnt))
            it_cnt.setTextAlignment(QtCore.Qt.AlignCenter)
            self.table.setItem(idx, 0, it_name)
            self.table.setItem(idx, 1, it_cnt)

    def _backup_db(self) -> None:
        dest, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Backup SQLite Database", "fantasy_cricket_backup.db", "SQLite DB (*.db)"
        )
        if not dest:
            return
        ok, msg = self.db.backup_database(dest)
        if ok:
            QtWidgets.QMessageBox.information(self, "Backup Complete", msg)
        else:
            QtWidgets.QMessageBox.warning(self, "Backup Error", msg)

    def _export_csv(self) -> None:
        tbl = self.combo_export_tbl.currentText()
        if not tbl:
            return
        dest, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Export Table to CSV", f"{tbl}.csv", "CSV Files (*.csv)"
        )
        if not dest:
            return
        ok, msg = self.db.export_table_csv(tbl, dest)
        if ok:
            QtWidgets.QMessageBox.information(self, "Export Complete", msg)
        else:
            QtWidgets.QMessageBox.warning(self, "Export Error", msg)

    def _reset_demo(self) -> None:
        reply = QtWidgets.QMessageBox.question(
            self,
            "Reset Demo Data",
            "This will reset all users, teams, matches, players, and contests to the clean initial dataset.\nContinue?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        if reply == QtWidgets.QMessageBox.Yes:
            self.db.reset_demo_data()
            # Keep admin signed in after reset if reset was invoked from admin screen
            admin = next((u for u in self.db.get_all_users() if u["role"] == "admin"), None)
            if admin:
                self.db.set_current_user(admin["id"])
            self.refresh_data()
            self.on_data_reset()
            QtWidgets.QMessageBox.information(self, "Reset Complete", "Demo dataset restored cleanly.")
