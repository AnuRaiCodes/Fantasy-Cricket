# Fantasy Cricket Arena — Desktop Application (Python + PyQt5 + SQLite)

A complete, database-driven **Fantasy Cricket Desktop Application** built for Windows using **Python**, **PyQt5**, **SQLite**, and **bcrypt** password hashing.

## Demo Login Credentials

- **Standard User Account**:
  - Username: `alex_cricket` (or `alex@fantasycricket.local`)
  - Password: `Demo@123`
  - Security Answer (for Forgot Password): `wankhede`
- **Administrator Account**:
  - Username: `admin` (or `admin@fantasycricket.local`)
  - Password: `Admin@123`
  - Security Answer (for Forgot Password): `cricket2026`

## Implemented Modules (All 21 Modules)

1. **Splash Screen** — Branded startup progress screen (`SplashScreen`).
2. **Login & Registration** — Sign in with username/email, show/hide password, remember login, registration with duplicate checks, forgot password security recovery, and logout.
3. **Home Dashboard** — Welcome summary, Upcoming/Live/Completed match cards, stats tiles, notifications strip, quick actions, and leaderboard preview.
4. **User Dashboard** — Personal career overview, global rank, recent teams, and joined contests.
5. **Admin Dashboard** — Role-protected admin panel with Analytics, User Management, Match Management, Cricket Team Management, Player Management, Contest Management, and Scoring/Stats Management.
6. **Match Management & Match Centre** — Upcoming, Live, and Completed matches with Match ID, format (`T20`/`ODI`/`TEST`), `SIMULATED` data source badge, live over simulator, and 22-player squad scorecard.
7. **Cricket Team Management** — Real cricket teams (`IND`, `AUS`, `ENG`, `SA`, `NZ`, plus admin CRUD).
8. **Player Database & Management** — 55 realistic sample players with search, role/team/availability filtering, batting/bowling styles, and admin CRUD.
9. **Player Selection** — Searchable squad cards enforcing 11 players, 100 credits max, min 1 WK, min 3 BAT, min 1 AR, min 3 BOWL, max 7 from one real team, and no duplicates.
10. **Create Fantasy Team** — Integrated step-by-step team creation & editing.
11. **Captain & Vice-Captain Selection** — Assign Captain (`2.0x`) and Vice-Captain (`1.5x`) with conflict prevention.
12. **My Teams** — View 11-player breakdown, Edit, Rename, Delete, and View Match with match-start lock.
13. **Fantasy Points Calculator** — Interactive points simulator, match breakdown viewer, and configurable scoring rules per format (including duck penalty and bowled/LBW bonus).
14. **Contests** — Join contests with virtual credits only, view contest details & participants, track joined contests, prevent duplicate entries.
15. **Leaderboard** — Global, Match-wise, and Contest-wise rankings highlighting the current user.
16. **User Profile** — Edit full name, username, display name, email, favorite team, avatar photo/color, change password, and logout.
17. **Notifications** — Persistent in-app notifications with unread badge, mark read, and clear.
18. **Settings** — Live theme switcher (3 dark sports themes), default format, notification preferences, and countdown toggle.
19. **Help & About** — Team rules, scoring guide, and demonstration notes.
20. **Database Management** — Admin SQLite diagnostics, table counts, integrity check, database backup (`.db`), CSV export, and demo reset.

## How to Run on Windows

```powershell
# Install dependencies (if not already installed)
pip install -r requirements.txt

# Launch the desktop application
python main.py
```

Or double-click **`Launch_Fantasy_Cricket.bat`** in the project folder.

## Running Automated Tests

```powershell
python test_app.py
```
