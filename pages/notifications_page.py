"""
Notifications Page: view, mark read, and manage persistent user notifications.
"""

from typing import Callable

from PyQt5 import QtCore, QtWidgets

from database import DatabaseManager


class NotificationsPage(QtWidgets.QWidget):
    """Displays user notifications for team creation, updates, contests, matches, and points."""

    def __init__(
        self, db: DatabaseManager, on_notifications_changed: Callable[[], None]
    ) -> None:
        super().__init__()
        self.db = db
        self.on_notifications_changed = on_notifications_changed
        self.show_unread_only = False
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)

        top = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("Notifications")
        title.setProperty("class", "PageTitle")
        top.addWidget(title)
        top.addStretch(1)

        self.btn_all = QtWidgets.QPushButton("All")
        self.btn_all.setCheckable(True)
        self.btn_all.setChecked(True)
        self.btn_all.setProperty("class", "FilterTab")
        self.btn_all.clicked.connect(lambda: self._set_filter(False))

        self.btn_unread = QtWidgets.QPushButton("Unread Only")
        self.btn_unread.setCheckable(True)
        self.btn_unread.setProperty("class", "FilterTab")
        self.btn_unread.clicked.connect(lambda: self._set_filter(True))

        grp = QtWidgets.QButtonGroup(self)
        grp.addButton(self.btn_all)
        grp.addButton(self.btn_unread)
        top.addWidget(self.btn_all)
        top.addWidget(self.btn_unread)

        self.btn_mark_all = QtWidgets.QPushButton("Mark All Read")
        self.btn_mark_all.setProperty("class", "SecondaryBtn")
        self.btn_mark_all.clicked.connect(self._mark_all_read)
        top.addWidget(self.btn_mark_all)

        self.btn_clear = QtWidgets.QPushButton("Clear All")
        self.btn_clear.setProperty("class", "DangerBtn")
        self.btn_clear.clicked.connect(self._clear_all)
        top.addWidget(self.btn_clear)
        lay.addLayout(top)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        self.container = QtWidgets.QWidget()
        self.cards_layout = QtWidgets.QVBoxLayout(self.container)
        self.cards_layout.setContentsMargins(0, 0, 6, 0)
        self.cards_layout.setSpacing(10)
        scroll.setWidget(self.container)
        lay.addWidget(scroll, 1)

    def _set_filter(self, unread_only: bool) -> None:
        self.show_unread_only = unread_only
        self.refresh_data()

    def refresh_data(self) -> None:
        while self.cards_layout.count():
            it = self.cards_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        user = self.db.get_current_user()
        items = self.db.get_notifications(user["id"], unread_only=self.show_unread_only)
        if not items:
            empty = QtWidgets.QLabel(
                "No unread notifications." if self.show_unread_only else "No notifications yet."
            )
            empty.setProperty("class", "Muted")
            self.cards_layout.addWidget(empty)
            self.cards_layout.addStretch(1)
            return

        for n in items:
            card = QtWidgets.QFrame()
            card.setProperty("class", "Card" if n["is_read"] else "HighlightCard")
            row = QtWidgets.QHBoxLayout(card)
            row.setContentsMargins(16, 12, 16, 12)
            row.setSpacing(12)

            cat_badge = QtWidgets.QLabel(n["category"])
            cat_badge.setProperty("class", "BadgeRole")
            row.addWidget(cat_badge)

            txt = QtWidgets.QLabel(
                f"<b style='color:#FFFFFF;'>{n['title']}</b> "
                f"<span style='color:#94A3B8;font-size:8.5pt;'>({n['created_at']})</span><br>"
                f"<span style='color:#CBD5E1;'>{n['message']}</span>"
            )
            txt.setWordWrap(True)
            row.addWidget(txt, 1)

            if not n["is_read"]:
                btn_read = QtWidgets.QPushButton("Mark Read")
                btn_read.setProperty("class", "PrimaryBtn")
                btn_read.clicked.connect(lambda _, nid=n["id"]: self._mark_one(nid))
                row.addWidget(btn_read)

            btn_del = QtWidgets.QPushButton("Delete")
            btn_del.setProperty("class", "DangerBtn")
            btn_del.clicked.connect(lambda _, nid=n["id"]: self._delete_one(nid))
            row.addWidget(btn_del)

            self.cards_layout.addWidget(card)
        self.cards_layout.addStretch(1)

    def _mark_one(self, notif_id: int) -> None:
        user = self.db.get_current_user()
        self.db.mark_notification_read(notif_id, user["id"])
        self.refresh_data()
        self.on_notifications_changed()

    def _mark_all_read(self) -> None:
        user = self.db.get_current_user()
        self.db.mark_all_notifications_read(user["id"])
        self.refresh_data()
        self.on_notifications_changed()

    def _delete_one(self, notif_id: int) -> None:
        user = self.db.get_current_user()
        self.db.delete_notification(notif_id, user["id"])
        self.refresh_data()
        self.on_notifications_changed()

    def _clear_all(self) -> None:
        user = self.db.get_current_user()
        self.db.clear_notifications(user["id"])
        self.refresh_data()
        self.on_notifications_changed()
