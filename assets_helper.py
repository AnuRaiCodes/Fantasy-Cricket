"""
Custom vector/pixmap generators for logos, team shields, player avatars,
and profile pictures (100% offline, rendered via PyQt5 QPainter).
"""

import os
from typing import Dict

from PyQt5 import QtCore, QtGui

TEAM_COLORS: Dict[str, tuple] = {
    "IND": ("#1D4ED8", "#F59E0B"),  # Blue & Gold
    "AUS": ("#CA8A04", "#15803D"),  # Gold & Green
    "ENG": ("#DC2626", "#1E3A8A"),  # Crimson & Navy
    "SA": ("#15803D", "#FACC15"),   # Protea Green & Yellow
    "NZ": ("#111827", "#94A3B8"),   # Black & Silver
}


def create_app_logo(size: int = 44) -> QtGui.QPixmap:
    """Render the Fantasy Cricket shield & bat/ball emblem."""
    pm = QtGui.QPixmap(size, size)
    pm.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.Antialiasing)

    # Shield background
    grad = QtGui.QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QtGui.QColor("#10B981"))
    grad.setColorAt(1.0, QtGui.QColor("#047857"))
    p.setBrush(grad)
    p.setPen(QtGui.QPen(QtGui.QColor("#6EE7B7"), 1.8))

    path = QtGui.QPainterPath()
    path.moveTo(size * 0.5, size * 0.06)
    path.lineTo(size * 0.9, size * 0.22)
    path.lineTo(size * 0.84, size * 0.68)
    path.lineTo(size * 0.5, size * 0.94)
    path.lineTo(size * 0.16, size * 0.68)
    path.lineTo(size * 0.1, size * 0.22)
    path.closeSubpath()
    p.drawPath(path)

    # Cricket ball circle
    p.setBrush(QtGui.QColor("#0F172A"))
    p.setPen(QtGui.QPen(QtGui.QColor("#F8FAFC"), 1.5))
    p.drawEllipse(QtCore.QRectF(size * 0.28, size * 0.28, size * 0.44, size * 0.44))

    # Seam line
    p.setPen(QtGui.QPen(QtGui.QColor("#10B981"), 1.6))
    p.drawArc(
        QtCore.QRectF(size * 0.34, size * 0.31, size * 0.32, size * 0.38),
        30 * 16,
        120 * 16,
    )
    p.end()
    return pm


def create_team_logo(team_code: str, size: int = 40) -> QtGui.QPixmap:
    """Render a crisp circular team crest for IND, AUS, ENG, SA, NZ."""
    primary, accent = TEAM_COLORS.get(team_code, ("#1E293B", "#10B981"))
    pm = QtGui.QPixmap(size, size)
    pm.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.Antialiasing)

    p.setBrush(QtGui.QColor(primary))
    p.setPen(QtGui.QPen(QtGui.QColor(accent), 2.2))
    p.drawEllipse(2, 2, size - 4, size - 4)

    font = QtGui.QFont("Segoe UI", max(8, int(size * 0.27)), QtGui.QFont.Bold)
    p.setFont(font)
    p.setPen(QtGui.QColor("#FFFFFF"))
    p.drawText(pm.rect(), QtCore.Qt.AlignCenter, team_code[:3])
    p.end()
    return pm


def create_player_avatar(
    name: str,
    team_code: str,
    jersey_number: int = 1,
    size: int = 48,
    photo_path: str = "",
) -> QtGui.QPixmap:
    """Render a player photograph if provided, or a stylized cricket jersey avatar."""
    if photo_path and os.path.exists(photo_path):
        loaded = QtGui.QPixmap(photo_path)
        if not loaded.isNull():
            scaled = loaded.scaled(
                size, size, QtCore.Qt.KeepAspectRatioByExpanding, QtCore.Qt.SmoothTransformation
            )
            pm = QtGui.QPixmap(size, size)
            pm.fill(QtCore.Qt.transparent)
            p = QtGui.QPainter(pm)
            p.setRenderHint(QtGui.QPainter.Antialiasing)
            clip = QtGui.QPainterPath()
            clip.addRoundedRect(2, 2, size - 4, size - 4, 10, 10)
            p.setClipPath(clip)
            x_off = (scaled.width() - size) // 2
            y_off = (scaled.height() - size) // 2
            p.drawPixmap(-x_off, -y_off, scaled)
            p.setClipping(False)
            p.setPen(QtGui.QPen(QtGui.QColor("#10B981"), 2.0))
            p.drawRoundedRect(2, 2, size - 4, size - 4, 10, 10)
            p.end()
            return pm

    primary, accent = TEAM_COLORS.get(team_code, ("#1E293B", "#10B981"))
    pm = QtGui.QPixmap(size, size)
    pm.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.Antialiasing)

    # Outer badge
    grad = QtGui.QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QtGui.QColor(primary))
    grad.setColorAt(1.0, QtGui.QColor("#0F172A"))
    p.setBrush(grad)
    p.setPen(QtGui.QPen(QtGui.QColor(accent), 2.0))
    p.drawRoundedRect(2, 2, size - 4, size - 4, 10, 10)

    # Player initials
    parts = [part for part in name.strip().split() if part]
    initials = (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()

    font = QtGui.QFont("Segoe UI", max(9, int(size * 0.30)), QtGui.QFont.Bold)
    p.setFont(font)
    p.setPen(QtGui.QColor("#FFFFFF"))
    p.drawText(
        QtCore.QRect(0, 0, size, int(size * 0.74)),
        QtCore.Qt.AlignCenter,
        initials,
    )

    # Tiny jersey tag at bottom
    tag_font = QtGui.QFont("Segoe UI", max(6, int(size * 0.17)), QtGui.QFont.Bold)
    p.setFont(tag_font)
    p.setPen(QtGui.QColor(accent))
    p.drawText(
        QtCore.QRect(0, int(size * 0.62), size, int(size * 0.34)),
        QtCore.Qt.AlignCenter,
        f"#{jersey_number}",
    )
    p.end()
    return pm


def create_user_avatar(
    display_name: str, color_hex: str = "#10B981", image_path: str = "", size: int = 64
) -> QtGui.QPixmap:
    """Render user profile picture from custom image file or colored initials circle."""
    if image_path and os.path.exists(image_path):
        loaded = QtGui.QPixmap(image_path)
        if not loaded.isNull():
            scaled = loaded.scaled(
                size, size, QtCore.Qt.KeepAspectRatioByExpanding, QtCore.Qt.SmoothTransformation
            )
            pm = QtGui.QPixmap(size, size)
            pm.fill(QtCore.Qt.transparent)
            p = QtGui.QPainter(pm)
            p.setRenderHint(QtGui.QPainter.Antialiasing)
            clip = QtGui.QPainterPath()
            clip.addEllipse(1, 1, size - 2, size - 2)
            p.setClipPath(clip)
            x_off = (scaled.width() - size) // 2
            y_off = (scaled.height() - size) // 2
            p.drawPixmap(-x_off, -y_off, scaled)
            p.setClipping(False)
            p.setPen(QtGui.QPen(QtGui.QColor("#10B981"), 2.2))
            p.drawEllipse(1, 1, size - 2, size - 2)
            p.end()
            return pm

    pm = QtGui.QPixmap(size, size)
    pm.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    p.setBrush(QtGui.QColor(color_hex or "#10B981"))
    p.setPen(QtGui.QPen(QtGui.QColor("#FFFFFF"), 2.0))
    p.drawEllipse(2, 2, size - 4, size - 4)

    parts = [part for part in display_name.strip().split() if part]
    initials = (
        (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()
        if parts
        else "FC"
    )
    font = QtGui.QFont("Segoe UI", max(10, int(size * 0.34)), QtGui.QFont.Bold)
    p.setFont(font)
    p.setPen(QtGui.QColor("#03150E"))
    p.drawText(pm.rect(), QtCore.Qt.AlignCenter, initials)
    p.end()
    return pm


def format_countdown(match_date_iso: str, status: str) -> str:
    """Return live countdown text for upcoming matches or status label."""
    if status == "LIVE":
        return "LIVE NOW"
    if status == "COMPLETED":
        return "Completed"

    from datetime import datetime

    try:
        target = datetime.fromisoformat(match_date_iso)
        delta = target - datetime.now()
        total_sec = int(delta.total_seconds())
        if total_sec <= 0:
            return "Starting soon"
        days = total_sec // 86400
        hours = (total_sec % 86400) // 3600
        mins = (total_sec % 3600) // 60
        secs = total_sec % 60
        if days > 0:
            return f"Starts in {days}d {hours:02d}h {mins:02d}m {secs:02d}s"
        return f"Starts in {hours:02d}h {mins:02d}m {secs:02d}s"
    except Exception:
        return match_date_iso
