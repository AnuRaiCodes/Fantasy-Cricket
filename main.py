"""
Main Application Shell for the Fantasy Cricket Desktop Application.

Connects Splash Screen, Authentication (Login/Register/Forgot Password),
Sidebar Navigation across all 21 modules, Role-Based Access Control (Admin vs User),
Top Header Bar, Live Countdown Timer, and SQLite Persistence.
"""

import sys
from typing import Dict, List, Optional

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_app_logo, create_user_avatar
from database import DatabaseManager
from pages.admin_page import AdminDashboardPage
from pages.auth_page import AuthDialog, SplashScreen
from pages.contests_page import ContestsPage
from pages.dashboard_page import DashboardPage
from pages.database_page import DatabaseManagementPage
from pages.help_page import HelpAboutPage
from pages.leaderboard_page import LeaderboardPage
from pages.matches_page import MatchesPage
from pages.my_teams_page import MyTeamsPage
from pages.notifications_page import NotificationsPage
from pages.players_page import PlayersDatabasePage
from pages.points_calculator_page import PointsCalculatorPage
from pages.profile_page import ProfilePage
from pages.settings_page import SettingsPage
from pages.team_builder_page import TeamBuilderPage
from pages.user_dashboard_page import UserDashboardPage
from player_manager import PlayerManager
from theme import DARK_SPORTS_QSS, get_theme_stylesheet


class FantasyCricketApp(QtWidgets.QMainWindow):
    """Main window hosting sidebar navigation, header bar, RBAC, and stacked pages."""

    PAGE_TITLES: Dict[str, str] = {
        "home": "Home Dashboard",
        "user_hub": "User Dashboard",
        "matches": "Match Centre",
        "players": "Players Database",
        "create_team": "Create Fantasy Team",
        "my_teams": "My Teams",
        "points_calc": "Fantasy Points Calculator",
        "contests": "Contests",
        "leaderboard": "Leaderboard",
        "notifications": "Notifications",
        "profile": "User Profile",
        "settings": "Settings",
        "help": "Help & About",
        "admin": "Admin Dashboard",
        "database": "Database Management",
    }

    def __init__(
        self,
        db_path: str = "",
        db: Optional[DatabaseManager] = None,
        on_logout_requested=None,
    ) -> None:
        super().__init__()
        self.db = db if db is not None else (DatabaseManager(db_path) if db_path else DatabaseManager())
        self.player_manager = PlayerManager(self.db)
        self.on_logout_requested = on_logout_requested

        self.setWindowTitle("Fantasy Cricket Arena")
        self.resize(1320, 840)
        self.setMinimumSize(1024, 680)

        self.nav_history: List[str] = []
        self.current_page_key: str = "home"
        self.nav_buttons: Dict[str, QtWidgets.QPushButton] = {}
        self.admin_nav_keys = ("admin", "database")

        self._build_ui()
        self._apply_user_theme()
        self._refresh_header_user()
        self._sync_role_access()
        self.navigate_to("home", record_history=False)

        # Live countdown timer (ticks every 1 second for upcoming matches)
        self.countdown_timer = QtCore.QTimer(self)
        self.countdown_timer.timeout.connect(self._on_tick)
        self.countdown_timer.start(1000)

    def _build_ui(self) -> None:
        central = QtWidgets.QWidget()
        central.setObjectName("CentralRoot")
        self.setCentralWidget(central)

        root_layout = QtWidgets.QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ---------------- LEFT NAVIGATION SIDEBAR ----------------
        sidebar = QtWidgets.QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)
        sb_lay = QtWidgets.QVBoxLayout(sidebar)
        sb_lay.setContentsMargins(12, 16, 12, 14)
        sb_lay.setSpacing(6)

        # Brand Header
        brand_row = QtWidgets.QHBoxLayout()
        brand_row.setSpacing(10)
        logo = QtWidgets.QLabel()
        logo.setPixmap(create_app_logo(40))
        brand_txt = QtWidgets.QLabel(
            "<b style='font-size:12pt;color:#FFFFFF;'>FANTASY</b><br>"
            "<span style='color:#10B981;font-weight:800;font-size:10pt;'>CRICKET</span>"
        )
        brand_row.addWidget(logo)
        brand_row.addWidget(brand_txt, 1)
        sb_lay.addLayout(brand_row)
        sb_lay.addSpacing(8)

        # Scrollable Sidebar Nav Container so all buttons always fit cleanly
        nav_scroll = QtWidgets.QScrollArea()
        nav_scroll.setWidgetResizable(True)
        nav_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        nav_inner = QtWidgets.QWidget()
        nav_inner_lay = QtWidgets.QVBoxLayout(nav_inner)
        nav_inner_lay.setContentsMargins(0, 0, 2, 0)
        nav_inner_lay.setSpacing(4)

        nav_items = [
            ("home", "Home Dashboard"),
            ("user_hub", "User Dashboard"),
            ("matches", "Match Centre"),
            ("players", "Players Database"),
            ("create_team", "Create Team"),
            ("my_teams", "My Teams"),
            ("points_calc", "Points Calculator"),
            ("contests", "Contests"),
            ("leaderboard", "Leaderboard"),
            ("notifications", "Notifications"),
            ("profile", "User Profile"),
            ("settings", "Settings"),
            ("help", "Help & About"),
        ]
        for key, label in nav_items:
            btn = QtWidgets.QPushButton(label)
            btn.setProperty("class", "NavButton")
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, k=key: self._on_sidebar_clicked(k))
            self.nav_buttons[key] = btn
            nav_inner_lay.addWidget(btn)

        self.lbl_admin_section = QtWidgets.QLabel("ADMINISTRATION")
        self.lbl_admin_section.setStyleSheet(
            "color: #F59E0B; font-size: 8pt; font-weight: 800; padding: 10px 8px 2px 8px;"
        )
        nav_inner_lay.addWidget(self.lbl_admin_section)

        for key, label in (
            ("admin", "Admin Dashboard"),
            ("database", "Database Mgmt"),
        ):
            btn = QtWidgets.QPushButton(label)
            btn.setProperty("class", "NavButton")
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, k=key: self._on_sidebar_clicked(k))
            self.nav_buttons[key] = btn
            nav_inner_lay.addWidget(btn)

        nav_inner_lay.addStretch(1)
        nav_scroll.setWidget(nav_inner)
        sb_lay.addWidget(nav_scroll, 1)

        self.btn_sidebar_logout = QtWidgets.QPushButton("Logout")
        self.btn_sidebar_logout.setProperty("class", "DangerBtn")
        self.btn_sidebar_logout.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_sidebar_logout.clicked.connect(self.handle_logout)
        sb_lay.addWidget(self.btn_sidebar_logout)

        footer = QtWidgets.QLabel("Virtual Points Only • SQLite")
        footer.setProperty("class", "Muted")
        footer.setStyleSheet(
            "color: #64748B; font-size: 8.5pt; padding: 6px; border-top: 1px solid #1E293B;"
        )
        sb_lay.addWidget(footer)
        root_layout.addWidget(sidebar)

        # ---------------- RIGHT CONTENT AREA ----------------
        right_panel = QtWidgets.QVBoxLayout()
        right_panel.setContentsMargins(0, 0, 0, 0)
        right_panel.setSpacing(0)

        # Top Header Bar
        header = QtWidgets.QFrame()
        header.setObjectName("TopHeader")
        header.setFixedHeight(60)
        h_lay = QtWidgets.QHBoxLayout(header)
        h_lay.setContentsMargins(20, 8, 20, 8)
        h_lay.setSpacing(10)

        self.btn_global_back = QtWidgets.QPushButton("← Back")
        self.btn_global_back.setProperty("class", "SecondaryBtn")
        self.btn_global_back.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_global_back.setEnabled(False)
        self.btn_global_back.clicked.connect(self.go_back)
        h_lay.addWidget(self.btn_global_back)

        self.lbl_page_breadcrumb = QtWidgets.QLabel("Home Dashboard")
        self.lbl_page_breadcrumb.setStyleSheet(
            "color: #F8FAFC; font-size: 11.5pt; font-weight: 700;"
        )
        h_lay.addWidget(self.lbl_page_breadcrumb)
        h_lay.addStretch(1)

        self.btn_header_notifs = QtWidgets.QPushButton("🔔 0")
        self.btn_header_notifs.setProperty("class", "SecondaryBtn")
        self.btn_header_notifs.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_header_notifs.clicked.connect(lambda: self.navigate_to("notifications"))
        h_lay.addWidget(self.btn_header_notifs)

        self.lbl_header_credits = QtWidgets.QLabel("Credits: 500")
        self.lbl_header_credits.setStyleSheet(
            "background-color: #064E3B; color: #6EE7B7; border: 1px solid #10B981; "
            "border-radius: 6px; padding: 5px 12px; font-weight: 700;"
        )
        h_lay.addWidget(self.lbl_header_credits)

        self.btn_header_profile = QtWidgets.QPushButton("Alex Sharma")
        self.btn_header_profile.setProperty("class", "SecondaryBtn")
        self.btn_header_profile.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_header_profile.clicked.connect(lambda: self.navigate_to("profile"))
        h_lay.addWidget(self.btn_header_profile)

        self.lbl_header_avatar = QtWidgets.QLabel()
        h_lay.addWidget(self.lbl_header_avatar)

        right_panel.addWidget(header)

        # Stacked Pages
        self.stack = QtWidgets.QStackedWidget()
        self.dashboard_page = DashboardPage(
            db=self.db,
            navigate_to=self.navigate_to,
            on_view_match=self.open_match_details,
            on_create_team=self.open_create_team,
            on_view_players=self.open_match_details,
            on_view_leaderboard=self.open_match_leaderboard,
        )
        self.user_dashboard_page = UserDashboardPage(
            db=self.db,
            navigate_to=self.navigate_to,
            on_create_team=self.open_create_team,
            on_view_match=self.open_match_details,
        )
        self.matches_page = MatchesPage(
            db=self.db,
            on_create_team=self.open_create_team,
            on_live_updated=self._on_data_changed,
            on_view_leaderboard=self.open_match_leaderboard,
            on_view_players_filter=self.open_players_filtered,
        )
        self.players_page = PlayersDatabasePage(
            db=self.db,
            player_manager=self.player_manager,
        )
        self.team_builder_page = TeamBuilderPage(
            db=self.db,
            player_manager=self.player_manager,
            on_back=self.go_back,
            on_team_saved=self._on_team_saved,
        )
        self.my_teams_page = MyTeamsPage(
            db=self.db,
            on_create_team=self.open_create_team,
            on_edit_team=self.open_edit_team,
            on_view_match=self.open_match_details,
            on_teams_changed=self._on_data_changed,
        )
        self.points_calc_page = PointsCalculatorPage(db=self.db)
        self.contests_page = ContestsPage(
            db=self.db,
            on_create_team=self.open_create_team,
            on_contest_joined=self._on_data_changed,
            on_view_contest_leaderboard=self.open_contest_leaderboard,
        )
        self.leaderboard_page = LeaderboardPage(db=self.db)
        self.notifications_page = NotificationsPage(
            db=self.db,
            on_notifications_changed=self._refresh_header_user,
        )
        self.profile_page = ProfilePage(
            db=self.db,
            on_profile_updated=self._on_data_changed,
            on_data_reset=self._on_data_changed,
            on_logout=self.handle_logout,
        )
        self.settings_page = SettingsPage(
            db=self.db,
            on_theme_changed=self.apply_theme,
            on_settings_saved=self._on_data_changed,
            on_logout=self.handle_logout,
        )
        self.help_page = HelpAboutPage(db=self.db)
        self.admin_page = AdminDashboardPage(
            db=self.db,
            on_data_changed=self._on_data_changed,
        )
        self.database_page = DatabaseManagementPage(
            db=self.db,
            on_data_reset=self._on_data_changed,
        )

        self.pages: Dict[str, QtWidgets.QWidget] = {
            "home": self.dashboard_page,
            "user_hub": self.user_dashboard_page,
            "matches": self.matches_page,
            "players": self.players_page,
            "create_team": self.team_builder_page,
            "my_teams": self.my_teams_page,
            "points_calc": self.points_calc_page,
            "contests": self.contests_page,
            "leaderboard": self.leaderboard_page,
            "notifications": self.notifications_page,
            "profile": self.profile_page,
            "settings": self.settings_page,
            "help": self.help_page,
            "admin": self.admin_page,
            "database": self.database_page,
        }
        for page in self.pages.values():
            self.stack.addWidget(page)

        right_panel.addWidget(self.stack, 1)
        root_layout.addLayout(right_panel, 1)

    def _sync_role_access(self) -> None:
        """Show/hide admin sidebar navigation based on active user's role."""
        user = self.db.get_current_user()
        is_admin = user.get("role") == "admin"
        self.lbl_admin_section.setVisible(is_admin)
        for k in self.admin_nav_keys:
            if k in self.nav_buttons:
                self.nav_buttons[k].setVisible(is_admin)

    def _on_sidebar_clicked(self, key: str) -> None:
        if key in self.admin_nav_keys and self.db.get_current_user().get("role") != "admin":
            QtWidgets.QMessageBox.warning(
                self, "Access Denied", "Administrator role is required to open this module."
            )
            return
        if key == "create_team":
            self.open_create_team(0)
        elif key == "matches":
            self.matches_page.stack.setCurrentIndex(0)
            self.navigate_to("matches")
        else:
            self.navigate_to(key)

    def navigate_to(self, key: str, record_history: bool = True) -> None:
        """Switch active page, enforce RBAC, update sidebar active highlight, and refresh data."""
        if key not in self.pages:
            return
        if key in self.admin_nav_keys and self.db.get_current_user().get("role") != "admin":
            QtWidgets.QMessageBox.warning(
                self, "Unauthorized", "You do not have administrator privileges."
            )
            return

        if record_history and key != self.current_page_key:
            self.nav_history.append(self.current_page_key)

        self.current_page_key = key
        self.stack.setCurrentWidget(self.pages[key])
        self.lbl_page_breadcrumb.setText(self.PAGE_TITLES.get(key, "Fantasy Cricket"))
        self.btn_global_back.setEnabled(len(self.nav_history) > 0)

        for btn_key, btn in self.nav_buttons.items():
            btn.setProperty("active", "true" if btn_key == key else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        page = self.pages[key]
        if hasattr(page, "refresh_data"):
            page.refresh_data()
        self._refresh_header_user()

    def go_back(self) -> None:
        if self.nav_history:
            prev = self.nav_history.pop()
            self.navigate_to(prev, record_history=False)
        else:
            self.navigate_to("home", record_history=False)

    def open_match_details(self, match_id: int) -> None:
        self.navigate_to("matches")
        self.matches_page.open_match_details(match_id)

    def open_match_leaderboard(self, match_id: int) -> None:
        self.navigate_to("leaderboard")
        self.leaderboard_page.select_match(match_id)

    def open_contest_leaderboard(self, contest_id: int) -> None:
        self.navigate_to("leaderboard")
        self.leaderboard_page.select_contest(contest_id)

    def open_players_filtered(self, role: str = "ALL", team_code: str = "ALL") -> None:
        self.navigate_to("players")
        self.players_page.apply_preset_filter(role, team_code)

    def open_create_team(self, match_id: int = 0) -> None:
        self.navigate_to("create_team")
        self.team_builder_page.start_new_team(match_id)

    def open_edit_team(self, team_details: Dict) -> None:
        self.navigate_to("create_team")
        self.team_builder_page.start_edit_team(team_details)

    def _on_team_saved(self) -> None:
        self._on_data_changed()
        self.navigate_to("my_teams")

    def _on_data_changed(self) -> None:
        self._sync_role_access()
        self._refresh_header_user()
        active_page = self.pages.get(self.current_page_key)
        if active_page and hasattr(active_page, "refresh_data"):
            active_page.refresh_data()

    def _refresh_header_user(self) -> None:
        user = self.db.get_current_user()
        unread = self.db.get_unread_notification_count(user["id"])
        self.btn_header_notifs.setText(f"🔔 {unread}")
        if "notifications" in self.nav_buttons:
            self.nav_buttons["notifications"].setText(
                f"Notifications ({unread})" if unread > 0 else "Notifications"
            )
        self.lbl_header_credits.setText(f"Virtual Credits: {user['virtual_credits']}")
        role_tag = " [ADMIN]" if user.get("role") == "admin" else ""
        self.btn_header_profile.setText(f"{user['display_name']} (@{user['username']}){role_tag}")
        self.lbl_header_avatar.setPixmap(
            create_user_avatar(
                user["display_name"],
                user.get("avatar_color", "#10B981"),
                user.get("avatar_path", ""),
                36,
            )
        )

    def _apply_user_theme(self) -> None:
        user = self.db.get_current_user()
        settings = self.db.get_user_settings(user["id"])
        self.apply_theme(settings.get("theme", "Dark Navy & Emerald"))

    def apply_theme(self, theme_name: str) -> None:
        app = QtWidgets.QApplication.instance()
        if app:
            app.setStyleSheet(get_theme_stylesheet(theme_name))

    def handle_logout(self) -> None:
        """Log out current user and re-open Authentication dialog."""
        self.db.logout_current_user()
        if self.on_logout_requested:
            self.on_logout_requested()
        else:
            self.hide()
            _, last_u = self.db.get_remembered_login()
            auth = AuthDialog(self.db, prefill_username=last_u)
            if auth.exec_() == QtWidgets.QDialog.Accepted:
                self.nav_history.clear()
                self._apply_user_theme()
                self._sync_role_access()
                self.navigate_to("home", record_history=False)
                self.show()
                self.raise_()
                self.activateWindow()
            else:
                self.close()

    def _on_tick(self) -> None:
        user = self.db.get_current_user()
        if self.db.get_user_settings(user["id"]).get("auto_tick_countdown", "true") != "true":
            return
        if self.current_page_key == "home":
            self.dashboard_page.tick_countdowns()
        elif self.current_page_key == "matches":
            self.matches_page.tick_countdowns()


def _center_and_show(widget: QtWidgets.QWidget) -> None:
    """Center widget on the primary screen and bring it cleanly to the foreground."""
    screen = QtWidgets.QApplication.primaryScreen()
    if screen:
        avail = screen.availableGeometry()
        geo = widget.frameGeometry()
        geo.moveCenter(avail.center())
        widget.move(geo.topLeft())
    widget.show()
    widget.setWindowState(
        (widget.windowState() & ~QtCore.Qt.WindowMinimized) | QtCore.Qt.WindowActive
    )
    widget.raise_()
    widget.activateWindow()


def main() -> None:
    """Start the Fantasy Cricket desktop application with Splash Screen and Auth."""
    app = QtWidgets.QApplication(sys.argv)
    app.setStyleSheet(DARK_SPORTS_QSS)
    app.setQuitOnLastWindowClosed(False)

    db = DatabaseManager()
    splash = SplashScreen(duration_ms=1100)
    _center_and_show(splash)

    state: Dict[str, Optional[FantasyCricketApp]] = {"window": None}

    def start_session() -> None:
        auto_user, last_username = db.get_remembered_login()
        if auto_user is None:
            auth = AuthDialog(db, prefill_username=last_username)
            if auth.exec_() != QtWidgets.QDialog.Accepted:
                app.quit()
                return

        win = FantasyCricketApp(db=db, on_logout_requested=re_auth)
        state["window"] = win
        app.setQuitOnLastWindowClosed(True)
        _center_and_show(win)

    def re_auth() -> None:
        win = state.get("window")
        if win:
            win.hide()
        app.setQuitOnLastWindowClosed(False)
        _, last_username = db.get_remembered_login()
        auth = AuthDialog(db, prefill_username=last_username)
        if auth.exec_() == QtWidgets.QDialog.Accepted and win:
            win.nav_history.clear()
            win._apply_user_theme()
            win._sync_role_access()
            win.navigate_to("home", record_history=False)
            app.setQuitOnLastWindowClosed(True)
            _center_and_show(win)
        else:
            if win:
                win.close()
            app.quit()

    splash.finished.connect(start_session)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
