"""
Centralized Dark Navy & Green Sports Theme for the Fantasy Cricket Application.
"""

DARK_SPORTS_QSS = """
QMainWindow, QDialog, QWidget#CentralRoot {
    background-color: #0B1120;
    color: #F1F5F9;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 10pt;
}

QWidget {
    color: #E2E8F0;
    font-family: "Segoe UI", Arial, sans-serif;
}

/* Sidebar */
QFrame#Sidebar {
    background-color: #070B14;
    border-right: 1px solid #1E293B;
}

QPushButton.NavButton {
    background-color: transparent;
    color: #94A3B8;
    border: none;
    border-radius: 8px;
    padding: 11px 14px;
    text-align: left;
    font-size: 10.5pt;
    font-weight: 600;
}
QPushButton.NavButton:hover {
    background-color: #162033;
    color: #FFFFFF;
}
QPushButton.NavButton[active="true"] {
    background-color: #10B981;
    color: #04120C;
    font-weight: 700;
}

/* Header Bar */
QFrame#TopHeader {
    background-color: #0F172A;
    border-bottom: 1px solid #1E293B;
}

/* Cards & Panels */
QFrame.Card {
    background-color: #131C2E;
    border: 1px solid #243247;
    border-radius: 12px;
}
QFrame.Card:hover {
    border: 1px solid #334866;
}
QFrame.HighlightCard {
    background-color: #132524;
    border: 1px solid #10B981;
    border-radius: 12px;
}
QFrame.PanelBox {
    background-color: #11192B;
    border: 1px solid #1E293B;
    border-radius: 10px;
}

/* Typography */
QLabel.PageTitle {
    color: #FFFFFF;
    font-size: 17pt;
    font-weight: 700;
}
QLabel.SectionTitle {
    color: #F8FAFC;
    font-size: 12.5pt;
    font-weight: 700;
}
QLabel.Muted {
    color: #94A3B8;
    font-size: 9.5pt;
}
QLabel.StatValue {
    color: #10B981;
    font-size: 16pt;
    font-weight: 700;
}

/* Badges */
QLabel.BadgeLive {
    background-color: #7F1D1D;
    color: #FCA5A5;
    border: 1px solid #EF4444;
    border-radius: 5px;
    padding: 2px 8px;
    font-size: 8.5pt;
    font-weight: 700;
}
QLabel.BadgeUpcoming {
    background-color: #064E3B;
    color: #6EE7B7;
    border: 1px solid #10B981;
    border-radius: 5px;
    padding: 2px 8px;
    font-size: 8.5pt;
    font-weight: 700;
}
QLabel.BadgeCompleted {
    background-color: #1E293B;
    color: #94A3B8;
    border: 1px solid #475569;
    border-radius: 5px;
    padding: 2px 8px;
    font-size: 8.5pt;
    font-weight: 700;
}
QLabel.BadgeRole {
    background-color: #1E293B;
    color: #38BDF8;
    border: 1px solid #334155;
    border-radius: 4px;
    padding: 2px 6px;
    font-size: 8.5pt;
    font-weight: 700;
}
QLabel.BadgeCaptain {
    background-color: #78350F;
    color: #FCD34D;
    border: 1px solid #F59E0B;
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 8.5pt;
    font-weight: 700;
}
QLabel.BadgeVC {
    background-color: #0C4A6E;
    color: #7DD3FC;
    border: 1px solid #38BDF8;
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 8.5pt;
    font-weight: 700;
}

/* Buttons */
QPushButton.PrimaryBtn {
    background-color: #10B981;
    color: #03150E;
    border: none;
    border-radius: 7px;
    padding: 8px 16px;
    font-weight: 700;
    font-size: 9.5pt;
}
QPushButton.PrimaryBtn:hover {
    background-color: #22C55E;
}
QPushButton.PrimaryBtn:disabled {
    background-color: #1E293B;
    color: #64748B;
}

QPushButton.SecondaryBtn {
    background-color: #1E293B;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 8px 14px;
    font-weight: 600;
    font-size: 9.5pt;
}
QPushButton.SecondaryBtn:hover {
    background-color: #283548;
    border-color: #475569;
}

QPushButton.DangerBtn {
    background-color: #3F151B;
    color: #FCA5A5;
    border: 1px solid #991B1B;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
    font-size: 9.5pt;
}
QPushButton.DangerBtn:hover {
    background-color: #7F1D1D;
    color: #FFFFFF;
}

QPushButton.FilterTab {
    background-color: #131C2E;
    color: #94A3B8;
    border: 1px solid #243247;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: 600;
}
QPushButton.FilterTab:hover {
    color: #FFFFFF;
    border-color: #334866;
}
QPushButton.FilterTab:checked {
    background-color: #10B981;
    color: #03150E;
    border-color: #10B981;
    font-weight: 700;
}

/* Inputs & Dropdowns */
QLineEdit, QComboBox, QSpinBox {
    background-color: #0F172A;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 7px 10px;
    font-size: 10pt;
}
QLineEdit:focus, QComboBox:focus {
    border-color: #10B981;
}
QComboBox QAbstractItemView {
    background-color: #131C2E;
    color: #F1F5F9;
    selection-background-color: #10B981;
    selection-color: #03150E;
    border: 1px solid #334155;
}

/* Tables */
QTableWidget {
    background-color: #11192B;
    alternate-background-color: #152036;
    gridline-color: #1E293B;
    border: 1px solid #243247;
    border-radius: 8px;
    color: #E2E8F0;
    selection-background-color: #10B981;
    selection-color: #03150E;
}
QHeaderView::section {
    background-color: #0F172A;
    color: #94A3B8;
    border: none;
    border-bottom: 1px solid #243247;
    padding: 8px;
    font-weight: 700;
    font-size: 9pt;
}

/* ScrollAreas & Scrollbars */
QScrollArea {
    background-color: transparent;
    border: none;
}
QScrollBar:vertical {
    background-color: #0B1120;
    width: 9px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background-color: #334155;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background-color: #10B981;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* Progress Bar */
QProgressBar {
    background-color: #0F172A;
    border: 1px solid #243247;
    border-radius: 5px;
    text-align: center;
    color: #F8FAFC;
    font-size: 8.5pt;
    font-weight: 700;
    height: 14px;
}
QProgressBar::chunk {
    background-color: #10B981;
    border-radius: 4px;
}

/* MessageBox & Dialogs */
QMessageBox {
    background-color: #131C2E;
    color: #F1F5F9;
}
QMessageBox QPushButton {
    background-color: #10B981;
    color: #03150E;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: 700;
}
"""

THEMES = {
    "Dark Navy & Emerald": DARK_SPORTS_QSS,
    "Midnight Slate & Gold": DARK_SPORTS_QSS.replace("#10B981", "#F59E0B").replace("#047857", "#B45309").replace("#22C55E", "#FBBF24"),
    "Pitch Black & Neon Green": DARK_SPORTS_QSS.replace("#0B1120", "#05070B").replace("#070B14", "#020408").replace("#131C2E", "#0E141F").replace("#10B981", "#22C55E"),
}


def get_theme_stylesheet(theme_name: str = "Dark Navy & Emerald") -> str:
    """Return the QSS stylesheet for the chosen theme name."""
    return THEMES.get(theme_name, DARK_SPORTS_QSS)

