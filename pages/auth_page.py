"""
Splash Screen and Complete Authentication Module (Login, Registration, Forgot Password).
"""

from typing import Callable, Dict, Optional

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_app_logo
from database import DatabaseManager


class SplashScreen(QtWidgets.QWidget):
    """Branded startup splash screen showing database initialization progress."""

    finished = QtCore.pyqtSignal()

    def __init__(self, duration_ms: int = 1200) -> None:
        super().__init__()
        self.setWindowFlags(
            QtCore.Qt.SplashScreen | QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowStaysOnTopHint
        )
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground, False)
        self.setFixedSize(520, 320)
        self._step = 0
        self._messages = [
            "Initializing SQLite Relational Database...",
            "Loading Player Squads & Match Fixtures...",
            "Calibrating Fantasy Points Engine...",
            "Launching Fantasy Cricket Desktop Arena...",
        ]
        self._build_ui()

        interval = max(10, duration_ms // 4)
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._advance)
        self.timer.start(interval)

    def _build_ui(self) -> None:
        self.setStyleSheet(
            "QWidget { background-color: #070B14; border: 2px solid #10B981; border-radius: 14px; }"
            "QLabel { border: none; background: transparent; }"
        )
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 26)
        layout.setSpacing(12)

        logo = QtWidgets.QLabel()
        logo.setPixmap(create_app_logo(82))
        logo.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(logo)

        title = QtWidgets.QLabel("FANTASY CRICKET ARENA")
        title.setAlignment(QtCore.Qt.AlignCenter)
        title.setStyleSheet("color: #FFFFFF; font-size: 18pt; font-weight: 800; letter-spacing: 1px;")
        layout.addWidget(title)

        subtitle = QtWidgets.QLabel(
            "Build Your 11-Player XI  •  Live Scoring Engine  •  Virtual Contests"
        )
        subtitle.setAlignment(QtCore.Qt.AlignCenter)
        subtitle.setStyleSheet("color: #10B981; font-size: 9.5pt; font-weight: 600;")
        layout.addWidget(subtitle)

        layout.addStretch(1)

        self.lbl_status = QtWidgets.QLabel(self._messages[0])
        self.lbl_status.setAlignment(QtCore.Qt.AlignCenter)
        self.lbl_status.setStyleSheet("color: #CBD5E1; font-size: 9pt;")
        layout.addWidget(self.lbl_status)

        self.progress = QtWidgets.QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(25)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(10)
        self.progress.setStyleSheet(
            "QProgressBar { background-color: #131C2E; border: 1px solid #243247; border-radius: 5px; }"
            "QProgressBar::chunk { background-color: #10B981; border-radius: 4px; }"
        )
        layout.addWidget(self.progress)

    def _advance(self) -> None:
        self._step += 1
        if self._step >= len(self._messages):
            self.timer.stop()
            self.close()
            self.finished.emit()
            return
        self.lbl_status.setText(self._messages[self._step])
        self.progress.setValue((self._step + 1) * 25)


class AuthDialog(QtWidgets.QDialog):
    """Login, Registration, and Forgot Password dialog backed by SQLite + bcrypt."""

    def __init__(
        self,
        db: DatabaseManager,
        prefill_username: str = "",
        parent: Optional[QtWidgets.QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.db = db
        self.authenticated_user: Optional[Dict] = None
        self.setWindowTitle("Fantasy Cricket — Sign In or Register")
        self.setMinimumSize(840, 560)
        self.resize(880, 590)
        self._build_ui(prefill_username)

    def _build_ui(self, prefill_username: str) -> None:
        root = QtWidgets.QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Left Branding & Demo Credentials Panel ----
        left = QtWidgets.QFrame()
        left.setFixedWidth(320)
        left.setStyleSheet(
            "QFrame { background-color: #070B14; border-right: 1px solid #1E293B; }"
        )
        l_lay = QtWidgets.QVBoxLayout(left)
        l_lay.setContentsMargins(24, 28, 24, 24)
        l_lay.setSpacing(14)

        logo = QtWidgets.QLabel()
        logo.setPixmap(create_app_logo(68))
        l_lay.addWidget(logo)

        brand = QtWidgets.QLabel(
            "<span style='font-size:17pt;font-weight:800;color:#FFFFFF;'>FANTASY</span><br>"
            "<span style='font-size:15pt;font-weight:800;color:#10B981;'>CRICKET ARENA</span>"
        )
        l_lay.addWidget(brand)

        desc = QtWidgets.QLabel(
            "Select 11 players within 100 credits, pick your Captain (2x) and Vice-Captain (1.5x), "
            "join virtual contests, and track live leaderboards."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #94A3B8; font-size: 9.5pt;")
        l_lay.addWidget(desc)

        l_lay.addStretch(1)

        demo_box = QtWidgets.QFrame()
        demo_box.setProperty("class", "HighlightCard")
        db_lay = QtWidgets.QVBoxLayout(demo_box)
        db_lay.setContentsMargins(14, 12, 14, 12)
        db_lay.setSpacing(8)

        db_title = QtWidgets.QLabel("Demo Login Credentials")
        db_title.setStyleSheet("color: #10B981; font-weight: 800; font-size: 10pt;")
        db_lay.addWidget(db_title)

        demo_info = QtWidgets.QLabel(
            "<b>Standard User:</b><br>"
            "Username: <code>alex_cricket</code><br>"
            "Password: <code>Demo@123</code><br><br>"
            "<b>Admin Account:</b><br>"
            "Username: <code>admin</code><br>"
            "Password: <code>Admin@123</code>"
        )
        demo_info.setStyleSheet("color: #E2E8F0; font-size: 9pt;")
        db_lay.addWidget(demo_info)

        btn_row = QtWidgets.QHBoxLayout()
        self.btn_fill_user = QtWidgets.QPushButton("Fill User")
        self.btn_fill_user.setProperty("class", "SecondaryBtn")
        self.btn_fill_user.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_fill_user.clicked.connect(lambda: self._fill_demo("alex_cricket", "Demo@123"))

        self.btn_fill_admin = QtWidgets.QPushButton("Fill Admin")
        self.btn_fill_admin.setProperty("class", "SecondaryBtn")
        self.btn_fill_admin.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_fill_admin.clicked.connect(lambda: self._fill_demo("admin", "Admin@123"))

        btn_row.addWidget(self.btn_fill_user)
        btn_row.addWidget(self.btn_fill_admin)
        db_lay.addLayout(btn_row)
        l_lay.addWidget(demo_box)

        root.addWidget(left)

        # ---- Right Auth Stack ----
        right_wrap = QtWidgets.QWidget()
        rw_lay = QtWidgets.QVBoxLayout(right_wrap)
        rw_lay.setContentsMargins(28, 24, 28, 24)
        rw_lay.setSpacing(12)

        # Tab Toggle Bar
        tab_bar = QtWidgets.QHBoxLayout()
        self.btn_tab_login = QtWidgets.QPushButton("Sign In")
        self.btn_tab_login.setCheckable(True)
        self.btn_tab_login.setChecked(True)
        self.btn_tab_login.setProperty("class", "FilterTab")
        self.btn_tab_login.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_tab_login.clicked.connect(lambda: self._switch_view(0))

        self.btn_tab_register = QtWidgets.QPushButton("Register Account")
        self.btn_tab_register.setCheckable(True)
        self.btn_tab_register.setProperty("class", "FilterTab")
        self.btn_tab_register.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_tab_register.clicked.connect(lambda: self._switch_view(1))

        self.btn_tab_forgot = QtWidgets.QPushButton("Forgot Password")
        self.btn_tab_forgot.setCheckable(True)
        self.btn_tab_forgot.setProperty("class", "FilterTab")
        self.btn_tab_forgot.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_tab_forgot.clicked.connect(lambda: self._switch_view(2))

        grp = QtWidgets.QButtonGroup(self)
        grp.addButton(self.btn_tab_login)
        grp.addButton(self.btn_tab_register)
        grp.addButton(self.btn_tab_forgot)

        tab_bar.addWidget(self.btn_tab_login)
        tab_bar.addWidget(self.btn_tab_register)
        tab_bar.addWidget(self.btn_tab_forgot)
        tab_bar.addStretch(1)
        rw_lay.addLayout(tab_bar)

        self.stack = QtWidgets.QStackedWidget()
        rw_lay.addWidget(self.stack, 1)

        self.stack.addWidget(self._build_login_page(prefill_username))
        self.stack.addWidget(self._build_register_page())
        self.stack.addWidget(self._build_forgot_page())

        root.addWidget(right_wrap, 1)

    def _build_login_page(self, prefill_username: str) -> QtWidgets.QWidget:
        page = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(0, 12, 0, 0)
        lay.setSpacing(12)

        heading = QtWidgets.QLabel("Welcome Back!")
        heading.setProperty("class", "PageTitle")
        lay.addWidget(heading)

        sub = QtWidgets.QLabel("Sign in with your username or email to access your fantasy teams.")
        sub.setProperty("class", "Muted")
        lay.addWidget(sub)

        lay.addSpacing(4)
        lay.addWidget(QtWidgets.QLabel("Username or Email:"))
        self.login_ident = QtWidgets.QLineEdit(prefill_username)
        self.login_ident.setPlaceholderText("e.g., alex_cricket or alex@fantasycricket.local")
        lay.addWidget(self.login_ident)

        lay.addWidget(QtWidgets.QLabel("Password:"))
        pw_row = QtWidgets.QHBoxLayout()
        self.login_password = QtWidgets.QLineEdit()
        self.login_password.setEchoMode(QtWidgets.QLineEdit.Password)
        self.login_password.setPlaceholderText("Enter your password...")
        self.login_password.returnPressed.connect(self.handle_login)
        pw_row.addWidget(self.login_password, 1)

        self.btn_toggle_pw = QtWidgets.QPushButton("Show")
        self.btn_toggle_pw.setCheckable(True)
        self.btn_toggle_pw.setProperty("class", "SecondaryBtn")
        self.btn_toggle_pw.setFixedWidth(74)
        self.btn_toggle_pw.toggled.connect(self._toggle_login_password)
        pw_row.addWidget(self.btn_toggle_pw)
        lay.addLayout(pw_row)

        opts_row = QtWidgets.QHBoxLayout()
        self.chk_remember = QtWidgets.QCheckBox("Remember login (stay signed in)")
        self.chk_remember.setStyleSheet("color: #CBD5E1;")
        opts_row.addWidget(self.chk_remember)
        opts_row.addStretch(1)

        self.btn_forgot_link = QtWidgets.QPushButton("Forgot Password?")
        self.btn_forgot_link.setProperty("class", "SecondaryBtn")
        self.btn_forgot_link.clicked.connect(lambda: self._switch_view(2))
        opts_row.addWidget(self.btn_forgot_link)
        lay.addLayout(opts_row)

        self.lbl_login_error = QtWidgets.QLabel("")
        self.lbl_login_error.setStyleSheet("color: #F87171; font-weight: 600;")
        self.lbl_login_error.setWordWrap(True)
        lay.addWidget(self.lbl_login_error)

        self.btn_login_submit = QtWidgets.QPushButton("Sign In to Fantasy Cricket")
        self.btn_login_submit.setProperty("class", "PrimaryBtn")
        self.btn_login_submit.setMinimumHeight(42)
        self.btn_login_submit.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_login_submit.clicked.connect(self.handle_login)
        lay.addWidget(self.btn_login_submit)

        lay.addStretch(1)
        return page

    def _build_register_page(self) -> QtWidgets.QWidget:
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        page = QtWidgets.QWidget()
        scroll.setWidget(page)

        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(0, 8, 8, 8)
        lay.setSpacing(9)

        heading = QtWidgets.QLabel("Create New Account")
        heading.setProperty("class", "PageTitle")
        lay.addWidget(heading)

        grid = QtWidgets.QGridLayout()
        grid.setSpacing(8)

        self.reg_full_name = QtWidgets.QLineEdit()
        self.reg_full_name.setPlaceholderText("Full Name (e.g., Rahul Dravid)")
        self.reg_username = QtWidgets.QLineEdit()
        self.reg_username.setPlaceholderText("Username (no spaces)")
        self.reg_email = QtWidgets.QLineEdit()
        self.reg_email.setPlaceholderText("Email address")

        self.reg_fav_team = QtWidgets.QComboBox()
        for t in self.db.get_cricket_teams(active_only=True):
            self.reg_fav_team.addItem(f"{t['name']} ({t['code']})", t["code"])

        self.reg_password = QtWidgets.QLineEdit()
        self.reg_password.setEchoMode(QtWidgets.QLineEdit.Password)
        self.reg_password.setPlaceholderText("Min 6 characters")
        self.reg_confirm = QtWidgets.QLineEdit()
        self.reg_confirm.setEchoMode(QtWidgets.QLineEdit.Password)
        self.reg_confirm.setPlaceholderText("Repeat password")

        self.reg_sec_q = QtWidgets.QComboBox()
        self.reg_sec_q.addItems([
            "What is your favorite cricket stadium?",
            "Who is your all-time favorite cricketer?",
            "What city were you born in?",
        ])
        self.reg_sec_a = QtWidgets.QLineEdit()
        self.reg_sec_a.setPlaceholderText("Security answer (for password recovery)")

        grid.addWidget(QtWidgets.QLabel("Full Name:"), 0, 0)
        grid.addWidget(self.reg_full_name, 0, 1)
        grid.addWidget(QtWidgets.QLabel("Username:"), 1, 0)
        grid.addWidget(self.reg_username, 1, 1)
        grid.addWidget(QtWidgets.QLabel("Email:"), 2, 0)
        grid.addWidget(self.reg_email, 2, 1)
        grid.addWidget(QtWidgets.QLabel("Favorite Team:"), 3, 0)
        grid.addWidget(self.reg_fav_team, 3, 1)
        grid.addWidget(QtWidgets.QLabel("Password:"), 4, 0)
        grid.addWidget(self.reg_password, 4, 1)
        grid.addWidget(QtWidgets.QLabel("Confirm Password:"), 5, 0)
        grid.addWidget(self.reg_confirm, 5, 1)
        grid.addWidget(QtWidgets.QLabel("Security Question:"), 6, 0)
        grid.addWidget(self.reg_sec_q, 6, 1)
        grid.addWidget(QtWidgets.QLabel("Security Answer:"), 7, 0)
        grid.addWidget(self.reg_sec_a, 7, 1)
        lay.addLayout(grid)

        self.lbl_reg_error = QtWidgets.QLabel("")
        self.lbl_reg_error.setStyleSheet("color: #F87171; font-weight: 600;")
        self.lbl_reg_error.setWordWrap(True)
        lay.addWidget(self.lbl_reg_error)

        self.btn_reg_submit = QtWidgets.QPushButton("Create Account & Sign In")
        self.btn_reg_submit.setProperty("class", "PrimaryBtn")
        self.btn_reg_submit.setMinimumHeight(40)
        self.btn_reg_submit.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_reg_submit.clicked.connect(self.handle_register)
        lay.addWidget(self.btn_reg_submit)
        lay.addStretch(1)
        return scroll

    def _build_forgot_page(self) -> QtWidgets.QWidget:
        page = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(0, 12, 0, 0)
        lay.setSpacing(10)

        heading = QtWidgets.QLabel("Reset Forgotten Password")
        heading.setProperty("class", "PageTitle")
        lay.addWidget(heading)

        lay.addWidget(QtWidgets.QLabel("1. Enter your Username or Email:"))
        find_row = QtWidgets.QHBoxLayout()
        self.fp_ident = QtWidgets.QLineEdit()
        self.fp_ident.setPlaceholderText("Username or Email")
        find_row.addWidget(self.fp_ident, 1)
        self.btn_fp_find = QtWidgets.QPushButton("Find Account")
        self.btn_fp_find.setProperty("class", "SecondaryBtn")
        self.btn_fp_find.clicked.connect(self._find_forgot_account)
        find_row.addWidget(self.btn_fp_find)
        lay.addLayout(find_row)

        self.lbl_fp_question = QtWidgets.QLabel("Security Question: (Find your account first)")
        self.lbl_fp_question.setStyleSheet("color: #38BDF8; font-weight: 700;")
        self.lbl_fp_question.setWordWrap(True)
        lay.addWidget(self.lbl_fp_question)

        lay.addWidget(QtWidgets.QLabel("2. Security Answer:"))
        self.fp_answer = QtWidgets.QLineEdit()
        self.fp_answer.setPlaceholderText("Your security answer (demo accounts: wankhede)")
        lay.addWidget(self.fp_answer)

        lay.addWidget(QtWidgets.QLabel("3. New Password & Confirmation:"))
        self.fp_new_pw = QtWidgets.QLineEdit()
        self.fp_new_pw.setEchoMode(QtWidgets.QLineEdit.Password)
        self.fp_new_pw.setPlaceholderText("New password (min 6 chars)")
        self.fp_confirm_pw = QtWidgets.QLineEdit()
        self.fp_confirm_pw.setEchoMode(QtWidgets.QLineEdit.Password)
        self.fp_confirm_pw.setPlaceholderText("Confirm new password")
        lay.addWidget(self.fp_new_pw)
        lay.addWidget(self.fp_confirm_pw)

        self.lbl_fp_msg = QtWidgets.QLabel("")
        self.lbl_fp_msg.setWordWrap(True)
        lay.addWidget(self.lbl_fp_msg)

        self.btn_fp_reset = QtWidgets.QPushButton("Reset Password")
        self.btn_fp_reset.setProperty("class", "PrimaryBtn")
        self.btn_fp_reset.setMinimumHeight(38)
        self.btn_fp_reset.clicked.connect(self.handle_reset_password)
        lay.addWidget(self.btn_fp_reset)
        lay.addStretch(1)
        return page

    def _switch_view(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        if index == 0:
            self.btn_tab_login.setChecked(True)
        elif index == 1:
            self.btn_tab_register.setChecked(True)
        else:
            self.btn_tab_forgot.setChecked(True)

    def _fill_demo(self, username: str, password: str) -> None:
        self._switch_view(0)
        self.login_ident.setText(username)
        self.login_password.setText(password)
        self.lbl_login_error.setText("")

    def _toggle_login_password(self, checked: bool) -> None:
        self.login_password.setEchoMode(
            QtWidgets.QLineEdit.Normal if checked else QtWidgets.QLineEdit.Password
        )
        self.btn_toggle_pw.setText("Hide" if checked else "Show")

    def handle_login(self) -> None:
        ok, msg, user = self.db.authenticate_user(
            self.login_ident.text(),
            self.login_password.text(),
            remember_me=self.chk_remember.isChecked(),
        )
        if not ok or not user:
            self.lbl_login_error.setText(msg)
            return
        self.authenticated_user = user
        self.accept()

    def handle_register(self) -> None:
        ok, msg, user = self.db.register_user(
            full_name=self.reg_full_name.text(),
            username=self.reg_username.text(),
            email=self.reg_email.text(),
            password=self.reg_password.text(),
            confirm_password=self.reg_confirm.text(),
            security_question=self.reg_sec_q.currentText(),
            security_answer=self.reg_sec_a.text(),
            favorite_team=self.reg_fav_team.currentData() or "IND",
        )
        if not ok or not user:
            self.lbl_reg_error.setText(msg)
            return
        self.authenticated_user = user
        self.accept()

    def _find_forgot_account(self) -> None:
        ok, msg, info = self.db.get_forgot_password_question(self.fp_ident.text())
        if not ok or not info:
            self.lbl_fp_question.setStyleSheet("color: #F87171; font-weight: 700;")
            self.lbl_fp_question.setText(msg)
            return
        self.lbl_fp_question.setStyleSheet("color: #38BDF8; font-weight: 700;")
        self.lbl_fp_question.setText(f"Security Question ({info['username']}): {info['security_question']}")
        self.lbl_fp_msg.setText("")

    def handle_reset_password(self) -> None:
        ok, msg = self.db.reset_password_with_security_answer(
            self.fp_ident.text(),
            self.fp_answer.text(),
            self.fp_new_pw.text(),
            self.fp_confirm_pw.text(),
        )
        if ok:
            self.lbl_fp_msg.setStyleSheet("color: #10B981; font-weight: 700;")
            self.lbl_fp_msg.setText(msg)
            self.login_ident.setText(self.fp_ident.text().strip())
        else:
            self.lbl_fp_msg.setStyleSheet("color: #F87171; font-weight: 600;")
            self.lbl_fp_msg.setText(msg)
