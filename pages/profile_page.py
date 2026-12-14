"""
User Profile Page (Edit Profile, Change Password, Career Stats, Logout).
"""

from typing import Callable, Optional

from PyQt5 import QtCore, QtWidgets

from assets_helper import create_user_avatar
from database import DatabaseManager, TEAM_FULL_NAMES
from score_calculator import get_scoring_rules_text

AVATAR_COLORS = [
    ("Emerald Green", "#10B981"),
    ("Royal Blue", "#3B82F6"),
    ("Gold", "#F59E0B"),
    ("Crimson Red", "#EF4444"),
    ("Violet", "#8B5CF6"),
    ("Cyan", "#06B6D4"),
]


class ProfilePage(QtWidgets.QWidget):
    """Displays user profile, career fantasy stats, edit form, password change, and logout."""

    def __init__(
        self,
        db: DatabaseManager,
        on_profile_updated: Callable[[], None],
        on_data_reset: Callable[[], None],
        on_logout: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__()
        self.db = db
        self.on_profile_updated = on_profile_updated
        self.on_data_reset = on_data_reset
        self.on_logout = on_logout
        self.selected_avatar_path = ""
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        container = QtWidgets.QWidget()
        scroll.setWidget(container)
        layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(16)

        top_bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("User Profile")
        title.setProperty("class", "PageTitle")
        top_bar.addWidget(title)
        top_bar.addStretch(1)

        self.btn_logout = QtWidgets.QPushButton("Logout")
        self.btn_logout.setProperty("class", "DangerBtn")
        self.btn_logout.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_logout.clicked.connect(self._handle_logout)
        top_bar.addWidget(self.btn_logout)
        layout.addLayout(top_bar)

        # Profile Banner
        banner = QtWidgets.QFrame()
        banner.setProperty("class", "HighlightCard")
        b_lay = QtWidgets.QHBoxLayout(banner)
        b_lay.setContentsMargins(20, 16, 20, 16)
        b_lay.setSpacing(16)

        self.lbl_avatar = QtWidgets.QLabel()
        b_lay.addWidget(self.lbl_avatar)

        self.lbl_profile_summary = QtWidgets.QLabel()
        self.lbl_profile_summary.setWordWrap(True)
        b_lay.addWidget(self.lbl_profile_summary, 1)
        layout.addWidget(banner)

        # Career Stat Tiles
        stats_row = QtWidgets.QHBoxLayout()
        stats_row.setSpacing(12)
        self.tile_teams = self._make_tile("Teams Created")
        self.tile_matches = self._make_tile("Matches Played")
        self.tile_points = self._make_tile("Total Fantasy Points")
        self.tile_contests = self._make_tile("Joined Contests")
        self.tile_credits = self._make_tile("Virtual Credits")
        for t in (
            self.tile_teams[0],
            self.tile_matches[0],
            self.tile_points[0],
            self.tile_contests[0],
            self.tile_credits[0],
        ):
            stats_row.addWidget(t)
        layout.addLayout(stats_row)

        # Edit Profile Form Card
        form_card = QtWidgets.QFrame()
        form_card.setProperty("class", "Card")
        fc_lay = QtWidgets.QVBoxLayout(form_card)
        fc_lay.setContentsMargins(18, 16, 18, 16)
        fc_lay.setSpacing(12)

        fc_title = QtWidgets.QLabel("Edit Profile Details")
        fc_title.setProperty("class", "SectionTitle")
        fc_lay.addWidget(fc_title)

        grid = QtWidgets.QGridLayout()
        grid.setSpacing(10)

        self.input_full_name = QtWidgets.QLineEdit()
        self.input_username = QtWidgets.QLineEdit()
        self.input_display_name = QtWidgets.QLineEdit()
        self.input_email = QtWidgets.QLineEdit()

        self.combo_fav_team = QtWidgets.QComboBox()
        self.combo_color = QtWidgets.QComboBox()
        for cname, chex in AVATAR_COLORS:
            self.combo_color.addItem(cname, chex)

        grid.addWidget(QtWidgets.QLabel("Full Name:"), 0, 0)
        grid.addWidget(self.input_full_name, 0, 1)
        grid.addWidget(QtWidgets.QLabel("Username:"), 0, 2)
        grid.addWidget(self.input_username, 0, 3)

        grid.addWidget(QtWidgets.QLabel("Display Name:"), 1, 0)
        grid.addWidget(self.input_display_name, 1, 1)
        grid.addWidget(QtWidgets.QLabel("Email:"), 1, 2)
        grid.addWidget(self.input_email, 1, 3)

        grid.addWidget(QtWidgets.QLabel("Favorite Team:"), 2, 0)
        grid.addWidget(self.combo_fav_team, 2, 1)
        grid.addWidget(QtWidgets.QLabel("Avatar Color:"), 2, 2)
        grid.addWidget(self.combo_color, 2, 3)

        pic_row = QtWidgets.QHBoxLayout()
        self.btn_choose_pic = QtWidgets.QPushButton("Choose Photo...")
        self.btn_choose_pic.setProperty("class", "SecondaryBtn")
        self.btn_choose_pic.clicked.connect(self._choose_picture)
        self.btn_clear_pic = QtWidgets.QPushButton("Reset Avatar")
        self.btn_clear_pic.setProperty("class", "SecondaryBtn")
        self.btn_clear_pic.clicked.connect(self._clear_picture)
        pic_row.addWidget(self.btn_choose_pic)
        pic_row.addWidget(self.btn_clear_pic)
        grid.addWidget(QtWidgets.QLabel("Profile Photo:"), 3, 0)
        grid.addLayout(pic_row, 3, 1, 1, 3)

        fc_lay.addLayout(grid)

        save_row = QtWidgets.QHBoxLayout()
        save_row.addStretch(1)
        self.btn_save_profile = QtWidgets.QPushButton("Save Profile")
        self.btn_save_profile.setProperty("class", "PrimaryBtn")
        self.btn_save_profile.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_save_profile.clicked.connect(self.save_profile)
        save_row.addWidget(self.btn_save_profile)
        fc_lay.addLayout(save_row)
        layout.addWidget(form_card)

        # Change Password Card
        pw_card = QtWidgets.QFrame()
        pw_card.setProperty("class", "Card")
        pw_lay = QtWidgets.QVBoxLayout(pw_card)
        pw_lay.setContentsMargins(18, 16, 18, 16)
        pw_lay.setSpacing(10)

        pw_title = QtWidgets.QLabel("Change Password")
        pw_title.setProperty("class", "SectionTitle")
        pw_lay.addWidget(pw_title)

        pw_grid = QtWidgets.QGridLayout()
        pw_grid.setSpacing(10)
        self.input_cur_pw = QtWidgets.QLineEdit()
        self.input_cur_pw.setEchoMode(QtWidgets.QLineEdit.Password)
        self.input_new_pw = QtWidgets.QLineEdit()
        self.input_new_pw.setEchoMode(QtWidgets.QLineEdit.Password)
        self.input_conf_pw = QtWidgets.QLineEdit()
        self.input_conf_pw.setEchoMode(QtWidgets.QLineEdit.Password)

        pw_grid.addWidget(QtWidgets.QLabel("Current Password:"), 0, 0)
        pw_grid.addWidget(self.input_cur_pw, 0, 1)
        pw_grid.addWidget(QtWidgets.QLabel("New Password:"), 0, 2)
        pw_grid.addWidget(self.input_new_pw, 0, 3)
        pw_grid.addWidget(QtWidgets.QLabel("Confirm New Password:"), 1, 0)
        pw_grid.addWidget(self.input_conf_pw, 1, 1)

        self.btn_change_pw = QtWidgets.QPushButton("Update Password")
        self.btn_change_pw.setProperty("class", "PrimaryBtn")
        self.btn_change_pw.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_change_pw.clicked.connect(self.change_password)
        pw_grid.addWidget(self.btn_change_pw, 1, 3, alignment=QtCore.Qt.AlignRight)
        pw_lay.addLayout(pw_grid)
        layout.addWidget(pw_card)

        # Quick Links Card
        settings_card = QtWidgets.QFrame()
        settings_card.setProperty("class", "Card")
        sc_lay = QtWidgets.QHBoxLayout(settings_card)
        sc_lay.setContentsMargins(18, 14, 18, 14)
        self.btn_scoring_guide = QtWidgets.QPushButton("View Fantasy Points Rules")
        self.btn_scoring_guide.setProperty("class", "SecondaryBtn")
        self.btn_scoring_guide.clicked.connect(self._show_scoring_guide)
        sc_lay.addWidget(self.btn_scoring_guide)
        sc_lay.addStretch(1)
        layout.addWidget(settings_card)
        layout.addStretch(1)

    def _make_tile(self, title: str):
        frame = QtWidgets.QFrame()
        frame.setProperty("class", "Card")
        lay = QtWidgets.QVBoxLayout(frame)
        lay.setContentsMargins(14, 12, 14, 12)
        lbl = QtWidgets.QLabel(title)
        lbl.setProperty("class", "Muted")
        val = QtWidgets.QLabel("0")
        val.setProperty("class", "StatValue")
        lay.addWidget(lbl)
        lay.addWidget(val)
        return frame, val

    def refresh_data(self) -> None:
        user = self.db.get_current_user()
        summary = self.db.get_user_stats_summary(user["id"])
        self.selected_avatar_path = user.get("avatar_path", "")

        self.combo_fav_team.blockSignals(True)
        self.combo_fav_team.clear()
        for t in self.db.get_cricket_teams():
            self.combo_fav_team.addItem(f"{t['name']} ({t['code']})", t["code"])
        if self.combo_fav_team.count() == 0:
            for code, full in TEAM_FULL_NAMES.items():
                self.combo_fav_team.addItem(f"{full} ({code})", code)
        self.combo_fav_team.blockSignals(False)

        self.lbl_avatar.setPixmap(
            create_user_avatar(
                user["display_name"],
                user.get("avatar_color", "#10B981"),
                self.selected_avatar_path,
                72,
            )
        )
        role_label = "Administrator" if user.get("role") == "admin" else "Standard Manager"
        self.lbl_profile_summary.setText(
            f"<b style='font-size:14pt;color:#FFFFFF;'>{user.get('full_name') or user['display_name']}</b> "
            f"<span style='color:#10B981;font-weight:700;'>@{user['username']}</span> "
            f"<span style='color:#38BDF8;'>[{role_label}]</span><br>"
            f"<span style='color:#CBD5E1;'>Email: {user.get('email', 'N/A')}  •  "
            f"Favorite Team: {TEAM_FULL_NAMES.get(user['favorite_team'], user['favorite_team'])}</span>"
        )

        self.tile_teams[1].setText(str(summary["teams_created"]))
        self.tile_matches[1].setText(str(summary["matches_played"]))
        self.tile_points[1].setText(f"{summary['total_points']:.1f}")
        self.tile_contests[1].setText(str(summary["contests_joined"]))
        self.tile_credits[1].setText(str(user["virtual_credits"]))

        self.input_full_name.setText(user.get("full_name") or user["display_name"])
        self.input_username.setText(user["username"])
        self.input_display_name.setText(user["display_name"])
        self.input_email.setText(user.get("email", ""))

        fav_idx = self.combo_fav_team.findData(user["favorite_team"])
        if fav_idx >= 0:
            self.combo_fav_team.setCurrentIndex(fav_idx)

        col_idx = self.combo_color.findData(user.get("avatar_color", "#10B981"))
        if col_idx >= 0:
            self.combo_color.setCurrentIndex(col_idx)

    def _choose_picture(self) -> None:
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Select Profile Picture",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        if file_path:
            self.selected_avatar_path = file_path
            self.lbl_avatar.setPixmap(
                create_user_avatar(
                    self.input_display_name.text() or "User",
                    self.combo_color.currentData(),
                    self.selected_avatar_path,
                    72,
                )
            )

    def _clear_picture(self) -> None:
        self.selected_avatar_path = ""
        self.lbl_avatar.setPixmap(
            create_user_avatar(
                self.input_display_name.text() or "User",
                self.combo_color.currentData(),
                "",
                72,
            )
        )

    def save_profile(self) -> None:
        user = self.db.get_current_user()
        ok, msg = self.db.update_user_profile(
            user_id=user["id"],
            username=self.input_username.text(),
            display_name=self.input_display_name.text(),
            email=self.input_email.text(),
            favorite_team=self.combo_fav_team.currentData() or "IND",
            avatar_color=self.combo_color.currentData(),
            avatar_path=self.selected_avatar_path,
            full_name=self.input_full_name.text(),
        )
        if ok:
            self.refresh_data()
            self.on_profile_updated()
            QtWidgets.QMessageBox.information(self, "Profile Saved", msg)
        else:
            QtWidgets.QMessageBox.warning(self, "Invalid Profile", msg)

    def change_password(self) -> None:
        user = self.db.get_current_user()
        ok, msg = self.db.change_password(
            user["id"],
            self.input_cur_pw.text(),
            self.input_new_pw.text(),
            self.input_conf_pw.text(),
        )
        if ok:
            self.input_cur_pw.clear()
            self.input_new_pw.clear()
            self.input_conf_pw.clear()
            self.on_profile_updated()
            QtWidgets.QMessageBox.information(self, "Password Updated", msg)
        else:
            QtWidgets.QMessageBox.warning(self, "Password Error", msg)

    def _show_scoring_guide(self) -> None:
        QtWidgets.QMessageBox.information(
            self, "Fantasy Cricket Points System (T20)", get_scoring_rules_text("T20")
        )

    def _handle_logout(self) -> None:
        if self.on_logout:
            self.on_logout()
