"""
SQLite Database Manager for the Fantasy Cricket Application.

Persists users (with bcrypt password hashing & RBAC), cricket teams, players,
matches, match squads, player statistics, fantasy points breakdowns,
fantasy teams, captain/vice-captain selections, contests, contest entries,
configurable scoring rules, notifications, app settings, and activity logs.
"""

import csv
import json
import os
import random
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Dict, Iterator, List, Optional, Tuple

import bcrypt

from score_calculator import (
    DEFAULT_SCORING_CONFIGS,
    calculate_player_breakdown,
    calculate_team_points,
    get_scoring_config,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "fantasy_cricket.db")

TEAM_FULL_NAMES: Dict[str, str] = {
    "IND": "India",
    "AUS": "Australia",
    "ENG": "England",
    "SA": "South Africa",
    "NZ": "New Zealand",
}

PLAYER_CATEGORIES = ("WK", "BAT", "AR", "BOWL")

CATEGORY_DISPLAY_NAMES: Dict[str, str] = {
    "WK": "Wicketkeeper",
    "BAT": "Batsman",
    "AR": "All-Rounder",
    "BOWL": "Bowler",
}


def normalize_player_category(raw_role: str) -> str:
    """Normalize any role/category string into one of WK, BAT, AR, BOWL."""
    val = (raw_role or "").strip().upper()
    if val in ("WK", "WICKETKEEPER", "WICKET-KEEPER", "KEEPER"):
        return "WK"
    if val in ("BAT", "BATSMAN", "BATTER", "BATTING"):
        return "BAT"
    if val in ("AR", "ALL-ROUNDER", "ALLROUNDER", "ALL ROUNDER"):
        return "AR"
    if val in ("BOWL", "BOWLER", "BOWLING"):
        return "BOWL"
    return "BAT"

SEED_CRICKET_TEAMS: List[Tuple[str, str, str, str, str]] = [
    ("IND", "India", "India", "#1D4ED8", "#F59E0B"),
    ("AUS", "Australia", "Australia", "#CA8A04", "#15803D"),
    ("ENG", "England", "England", "#DC2626", "#1E3A8A"),
    ("SA", "South Africa", "South Africa", "#15803D", "#FACC15"),
    ("NZ", "New Zealand", "New Zealand", "#111827", "#94A3B8"),
]

# 55 realistic cricket players across 5 teams (11 per team) with balanced credits (7.0 - 10.5)
# (name, team, role, credits, matches, runs, wickets, avg, sr, jersey, bat_style, bowl_style)
SEED_PLAYERS: List[Tuple[str, str, str, float, int, int, int, float, float, int, str, str]] = [
    # INDIA (11) - avg ~8.6 credits
    ("Rishabh Pant", "IND", "WK", 8.5, 76, 1209, 0, 23.2, 127.6, 17, "Left-hand bat", "None"),
    ("Sanju Samson", "IND", "WK", 8.0, 38, 810, 0, 25.3, 152.4, 9, "Right-hand bat", "None"),
    ("Virat Kohli", "IND", "BAT", 10.5, 125, 4188, 4, 48.7, 137.0, 18, "Right-hand bat", "Right-arm medium"),
    ("Rohit Sharma", "IND", "BAT", 9.5, 159, 4231, 1, 32.0, 140.9, 45, "Right-hand bat", "Right-arm offbreak"),
    ("Suryakumar Yadav", "IND", "BAT", 9.0, 78, 2570, 0, 40.8, 167.9, 63, "Right-hand bat", "Right-arm medium"),
    ("Shubman Gill", "IND", "BAT", 8.0, 48, 1540, 0, 34.2, 139.4, 77, "Right-hand bat", "Right-arm offbreak"),
    ("Hardik Pandya", "IND", "AR", 9.0, 109, 1700, 89, 27.8, 147.2, 33, "Right-hand bat", "Right-arm fast-medium"),
    ("Ravindra Jadeja", "IND", "AR", 8.5, 74, 515, 54, 21.5, 127.2, 8, "Left-hand bat", "Slow left-arm orthodox"),
    ("Axar Patel", "IND", "AR", 7.5, 66, 498, 65, 19.9, 141.8, 20, "Left-hand bat", "Slow left-arm orthodox"),
    ("Jasprit Bumrah", "IND", "BOWL", 9.5, 70, 8, 89, 4.0, 66.7, 93, "Right-hand bat", "Right-arm fast"),
    ("Arshdeep Singh", "IND", "BOWL", 7.5, 60, 72, 95, 9.0, 102.8, 2, "Left-hand bat", "Left-arm fast-medium"),
    # AUSTRALIA (11) - avg ~8.5 credits
    ("Josh Inglis", "AUS", "WK", 8.5, 29, 690, 0, 28.7, 156.2, 48, "Right-hand bat", "None"),
    ("Matthew Wade", "AUS", "WK", 7.5, 92, 1202, 0, 26.1, 134.1, 13, "Left-hand bat", "None"),
    ("Travis Head", "AUS", "BAT", 10.0, 38, 1093, 1, 33.1, 160.5, 62, "Left-hand bat", "Right-arm offbreak"),
    ("David Warner", "AUS", "BAT", 9.0, 110, 3277, 0, 33.4, 142.5, 31, "Left-hand bat", "Right-arm legbreak"),
    ("Mitchell Marsh", "AUS", "BAT", 8.5, 65, 1625, 17, 32.5, 136.8, 8, "Right-hand bat", "Right-arm medium"),
    ("Glenn Maxwell", "AUS", "AR", 9.5, 115, 2630, 45, 29.5, 155.8, 32, "Right-hand bat", "Right-arm offbreak"),
    ("Marcus Stoinis", "AUS", "AR", 8.5, 71, 1215, 44, 30.4, 148.5, 17, "Right-hand bat", "Right-arm medium"),
    ("Cameron Green", "AUS", "AR", 7.5, 16, 305, 14, 25.4, 158.0, 42, "Right-hand bat", "Right-arm fast-medium"),
    ("Pat Cummins", "AUS", "BOWL", 9.0, 57, 158, 66, 13.2, 123.4, 30, "Right-hand bat", "Right-arm fast"),
    ("Mitchell Starc", "AUS", "BOWL", 8.5, 65, 96, 79, 9.6, 110.3, 56, "Left-hand bat", "Left-arm fast"),
    ("Adam Zampa", "AUS", "BOWL", 7.5, 95, 69, 117, 6.3, 82.1, 88, "Right-hand bat", "Right-arm legbreak"),
    # ENGLAND (11) - avg ~8.5 credits
    ("Jos Buttler", "ENG", "WK", 10.0, 129, 3450, 0, 35.6, 146.4, 63, "Right-hand bat", "None"),
    ("Phil Salt", "ENG", "WK", 8.5, 38, 1104, 0, 34.5, 165.3, 61, "Right-hand bat", "None"),
    ("Harry Brook", "ENG", "BAT", 8.5, 44, 798, 0, 28.5, 146.2, 88, "Right-hand bat", "Right-arm medium"),
    ("Liam Livingstone", "ENG", "AR", 8.5, 55, 912, 32, 24.0, 149.3, 23, "Right-hand bat", "Right-arm legbreak"),
    ("Jonny Bairstow", "ENG", "BAT", 8.0, 80, 1671, 0, 29.8, 137.5, 51, "Right-hand bat", "None"),
    ("Will Jacks", "ENG", "BAT", 7.5, 22, 395, 2, 21.9, 143.1, 22, "Right-hand bat", "Right-arm offbreak"),
    ("Sam Curran", "ENG", "AR", 8.5, 58, 356, 54, 16.2, 129.9, 58, "Left-hand bat", "Left-arm medium-fast"),
    ("Moeen Ali", "ENG", "AR", 7.5, 92, 1229, 51, 21.2, 142.1, 18, "Left-hand bat", "Right-arm offbreak"),
    ("Jofra Archer", "ENG", "BOWL", 9.0, 31, 45, 39, 9.0, 115.4, 22, "Right-hand bat", "Right-arm fast"),
    ("Adil Rashid", "ENG", "BOWL", 8.0, 119, 126, 126, 7.4, 96.2, 95, "Right-hand bat", "Right-arm legbreak"),
    ("Mark Wood", "ENG", "BOWL", 7.5, 36, 28, 52, 7.0, 107.7, 33, "Right-hand bat", "Right-arm fast"),
    # SOUTH AFRICA (11) - avg ~8.5 credits
    ("Quinton de Kock", "SA", "WK", 9.5, 92, 2584, 0, 31.5, 138.3, 12, "Left-hand bat", "None"),
    ("Heinrich Klaasen", "SA", "WK", 9.0, 54, 1000, 0, 23.8, 142.4, 45, "Right-hand bat", "None"),
    ("Aiden Markram", "SA", "BAT", 8.5, 56, 1344, 12, 30.5, 145.6, 4, "Right-hand bat", "Right-arm offbreak"),
    ("David Miller", "SA", "BAT", 8.5, 130, 2591, 0, 33.6, 140.7, 10, "Left-hand bat", "None"),
    ("Reeza Hendricks", "SA", "BAT", 8.0, 76, 2210, 0, 29.9, 132.4, 17, "Right-hand bat", "Right-arm offbreak"),
    ("Tristan Stubbs", "SA", "BAT", 7.5, 35, 670, 0, 27.9, 144.8, 30, "Right-hand bat", "Right-arm offbreak"),
    ("Marco Jansen", "SA", "AR", 8.5, 17, 145, 16, 18.1, 135.5, 70, "Right-hand bat", "Left-arm fast"),
    ("Andile Phehlukwayo", "SA", "AR", 7.5, 42, 188, 50, 11.7, 121.3, 23, "Left-hand bat", "Right-arm fast-medium"),
    ("Kagiso Rabada", "SA", "BOWL", 9.0, 65, 145, 71, 10.4, 112.4, 25, "Left-hand bat", "Right-arm fast"),
    ("Anrich Nortje", "SA", "BOWL", 8.5, 42, 32, 53, 6.4, 88.9, 20, "Right-hand bat", "Right-arm fast"),
    ("Tabraiz Shamsi", "SA", "BOWL", 7.5, 70, 15, 89, 3.8, 62.5, 26, "Right-hand bat", "Left-arm wrist-spin"),
    # NEW ZEALAND (11) - avg ~8.4 credits
    ("Devon Conway", "NZ", "WK", 9.0, 50, 1408, 0, 38.1, 127.8, 88, "Left-hand bat", "None"),
    ("Finn Allen", "NZ", "WK", 8.0, 48, 1152, 0, 24.5, 162.7, 16, "Right-hand bat", "None"),
    ("Kane Williamson", "NZ", "BAT", 9.5, 93, 2575, 6, 33.4, 123.1, 22, "Right-hand bat", "Right-arm offbreak"),
    ("Daryl Mitchell", "NZ", "BAT", 8.5, 71, 1456, 9, 27.5, 140.2, 75, "Right-hand bat", "Right-arm medium"),
    ("Glenn Phillips", "NZ", "BAT", 8.5, 81, 1929, 6, 31.1, 141.5, 23, "Right-hand bat", "Right-arm offbreak"),
    ("Mark Chapman", "NZ", "BAT", 7.5, 56, 1185, 3, 27.6, 134.9, 80, "Left-hand bat", "Slow left-arm orthodox"),
    ("Mitchell Santner", "NZ", "AR", 8.5, 109, 718, 117, 17.5, 124.2, 74, "Left-hand bat", "Slow left-arm orthodox"),
    ("Rachin Ravindra", "NZ", "AR", 8.0, 27, 365, 13, 19.2, 132.7, 8, "Left-hand bat", "Slow left-arm orthodox"),
    ("Trent Boult", "NZ", "BOWL", 9.0, 61, 58, 83, 8.3, 105.4, 18, "Right-hand bat", "Left-arm fast-medium"),
    ("Lockie Ferguson", "NZ", "BOWL", 8.0, 43, 35, 64, 7.0, 102.9, 69, "Right-hand bat", "Right-arm fast"),
    ("Tim Southee", "NZ", "BOWL", 7.5, 126, 303, 164, 10.8, 131.7, 38, "Right-hand bat", "Right-arm medium-fast"),
]


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt with a random salt."""
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not plain_password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except Exception:
        return False


class DatabaseManager:
    """Manages SQLite database schema, seeding, queries, auth, and transactions."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path
        self.initialize_database()

    def get_connection(self) -> sqlite3.Connection:
        """Create a SQLite connection with foreign keys and dict-like rows."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def _connection_scope(self) -> Iterator[sqlite3.Connection]:
        """Commit on success, rollback on error, and close connection cleanly."""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize_database(self) -> None:
        """Create/migrate schema and seed initial data if empty."""
        with self._connection_scope() as conn:
            self._migrate_legacy_schema_if_needed(conn)
            self._create_tables(conn)
            self._migrate_existing_columns(conn)
            count = conn.execute("SELECT COUNT(*) FROM players").fetchone()[0]
            if count == 0:
                self._seed_all_data(conn)
            else:
                self._ensure_admin_and_defaults(conn)
            self._ensure_valid_player_categories(conn)

    def _ensure_valid_player_categories(self, conn: sqlite3.Connection) -> None:
        """Safely normalize any legacy/missing player role without deleting existing data."""
        rows = conn.execute("SELECT id, role FROM players").fetchall()
        for r in rows:
            normalized = normalize_player_category(r["role"])
            if r["role"] != normalized:
                conn.execute("UPDATE players SET role = ? WHERE id = ?", (normalized, r["id"]))

    def _migrate_legacy_schema_if_needed(self, conn: sqlite3.Connection) -> None:
        """Upgrade legacy 3-table schema (match/stats/teams) cleanly if detected."""
        existing = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "teams" in existing and "users" not in existing:
            for legacy_table in ("teams", "stats", "match"):
                if legacy_table in existing:
                    conn.execute(f'DROP TABLE IF EXISTS "{legacy_table}"')

    def _create_tables(self, conn: sqlite3.Connection) -> None:
        """Create all relational tables for the Fantasy Cricket application."""
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL DEFAULT '',
                display_name TEXT NOT NULL,
                email TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL DEFAULT '',
                role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user', 'admin')),
                status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('ACTIVE', 'SUSPENDED')),
                security_question TEXT NOT NULL DEFAULT 'What is your favorite cricket stadium?',
                security_answer_hash TEXT NOT NULL DEFAULT '',
                favorite_team TEXT NOT NULL DEFAULT 'IND',
                avatar_color TEXT NOT NULL DEFAULT '#10B981',
                avatar_path TEXT NOT NULL DEFAULT '',
                virtual_credits INTEGER NOT NULL DEFAULT 500,
                is_current INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS cricket_teams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                primary_color TEXT NOT NULL DEFAULT '#1D4ED8',
                accent_color TEXT NOT NULL DEFAULT '#F59E0B',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                team_a TEXT NOT NULL,
                team_a_full TEXT NOT NULL,
                team_b TEXT NOT NULL,
                team_b_full TEXT NOT NULL,
                venue TEXT NOT NULL,
                match_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('UPCOMING', 'LIVE', 'COMPLETED')),
                match_format TEXT NOT NULL DEFAULT 'T20' CHECK(match_format IN ('T20', 'ODI', 'TEST')),
                data_source TEXT NOT NULL DEFAULT 'SIMULATED',
                team_a_score TEXT NOT NULL DEFAULT '',
                team_b_score TEXT NOT NULL DEFAULT '',
                summary TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                country_team TEXT NOT NULL,
                country_full TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('WK', 'BAT', 'AR', 'BOWL')),
                credits REAL NOT NULL,
                matches_played INTEGER NOT NULL DEFAULT 0,
                total_runs INTEGER NOT NULL DEFAULT 0,
                total_wickets INTEGER NOT NULL DEFAULT 0,
                batting_avg REAL NOT NULL DEFAULT 0.0,
                strike_rate REAL NOT NULL DEFAULT 0.0,
                jersey_number INTEGER NOT NULL DEFAULT 1,
                batting_style TEXT NOT NULL DEFAULT 'Right-hand bat',
                bowling_style TEXT NOT NULL DEFAULT 'Right-arm medium',
                availability_status TEXT NOT NULL DEFAULT 'Available'
                    CHECK(availability_status IN ('Available', 'Injured', 'Unavailable')),
                photo_path TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS match_squads (
                match_id INTEGER NOT NULL,
                player_id INTEGER NOT NULL,
                PRIMARY KEY (match_id, player_id),
                FOREIGN KEY (match_id) REFERENCES matches(id) ON DELETE CASCADE,
                FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS match_performances (
                match_id INTEGER NOT NULL,
                player_id INTEGER NOT NULL,
                runs INTEGER NOT NULL DEFAULT 0,
                balls_faced INTEGER NOT NULL DEFAULT 0,
                fours INTEGER NOT NULL DEFAULT 0,
                sixes INTEGER NOT NULL DEFAULT 0,
                is_out INTEGER NOT NULL DEFAULT 0,
                balls_bowled INTEGER NOT NULL DEFAULT 0,
                maidens INTEGER NOT NULL DEFAULT 0,
                runs_conceded INTEGER NOT NULL DEFAULT 0,
                wickets INTEGER NOT NULL DEFAULT 0,
                bowled_lbw INTEGER NOT NULL DEFAULT 0,
                catches INTEGER NOT NULL DEFAULT 0,
                run_outs INTEGER NOT NULL DEFAULT 0,
                stumpings INTEGER NOT NULL DEFAULT 0,
                fantasy_points REAL NOT NULL DEFAULT 0.0,
                PRIMARY KEY (match_id, player_id),
                FOREIGN KEY (match_id) REFERENCES matches(id) ON DELETE CASCADE,
                FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS fantasy_points_breakdown (
                match_id INTEGER NOT NULL,
                player_id INTEGER NOT NULL,
                batting_points REAL NOT NULL DEFAULT 0.0,
                bowling_points REAL NOT NULL DEFAULT 0.0,
                fielding_points REAL NOT NULL DEFAULT 0.0,
                total_points REAL NOT NULL DEFAULT 0.0,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (match_id, player_id),
                FOREIGN KEY (match_id) REFERENCES matches(id) ON DELETE CASCADE,
                FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS teams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                match_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                captain_id INTEGER NOT NULL,
                vice_captain_id INTEGER NOT NULL,
                total_credits REAL NOT NULL,
                total_points REAL NOT NULL DEFAULT 0.0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (match_id) REFERENCES matches(id) ON DELETE CASCADE,
                FOREIGN KEY (captain_id) REFERENCES players(id),
                FOREIGN KEY (vice_captain_id) REFERENCES players(id)
            );

            CREATE TABLE IF NOT EXISTS team_players (
                team_id INTEGER NOT NULL,
                player_id INTEGER NOT NULL,
                PRIMARY KEY (team_id, player_id),
                FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
                FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS captain_selections (
                team_id INTEGER PRIMARY KEY,
                captain_id INTEGER NOT NULL,
                vice_captain_id INTEGER NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
                FOREIGN KEY (captain_id) REFERENCES players(id),
                FOREIGN KEY (vice_captain_id) REFERENCES players(id)
            );

            CREATE TABLE IF NOT EXISTS contests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                match_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                entry_credits INTEGER NOT NULL,
                prize_points INTEGER NOT NULL,
                max_spots INTEGER NOT NULL,
                contest_type TEXT NOT NULL DEFAULT 'Virtual League',
                status TEXT NOT NULL DEFAULT 'OPEN' CHECK(status IN ('OPEN', 'LOCKED', 'COMPLETED')),
                description TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (match_id) REFERENCES matches(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS contest_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contest_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                team_id INTEGER NOT NULL,
                joined_at TEXT NOT NULL,
                UNIQUE (contest_id, user_id),
                FOREIGN KEY (contest_id) REFERENCES contests(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS scoring_rules (
                format TEXT PRIMARY KEY CHECK(format IN ('T20', 'ODI', 'TEST')),
                config_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'INFO',
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                user_id INTEGER NOT NULL,
                setting_key TEXT NOT NULL,
                setting_value TEXT NOT NULL,
                PRIMARY KEY (user_id, setting_key)
            );

            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT NOT NULL DEFAULT 'system',
                action TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )

    def _migrate_existing_columns(self, conn: sqlite3.Connection) -> None:
        """Safely add newly introduced columns if opening an older v1 SQLite database."""
        migrations = {
            "users": [
                ("full_name", "TEXT NOT NULL DEFAULT ''"),
                ("password_hash", "TEXT NOT NULL DEFAULT ''"),
                ("role", "TEXT NOT NULL DEFAULT 'user'"),
                ("status", "TEXT NOT NULL DEFAULT 'ACTIVE'"),
                ("security_question", "TEXT NOT NULL DEFAULT 'What is your favorite cricket stadium?'"),
                ("security_answer_hash", "TEXT NOT NULL DEFAULT ''"),
            ],
            "matches": [
                ("match_format", "TEXT NOT NULL DEFAULT 'T20'"),
                ("data_source", "TEXT NOT NULL DEFAULT 'SIMULATED'"),
                ("team_a_score", "TEXT NOT NULL DEFAULT ''"),
                ("team_b_score", "TEXT NOT NULL DEFAULT ''"),
            ],
            "players": [
                ("batting_style", "TEXT NOT NULL DEFAULT 'Right-hand bat'"),
                ("bowling_style", "TEXT NOT NULL DEFAULT 'Right-arm medium'"),
                ("availability_status", "TEXT NOT NULL DEFAULT 'Available'"),
                ("photo_path", "TEXT NOT NULL DEFAULT ''"),
            ],
            "match_performances": [
                ("is_out", "INTEGER NOT NULL DEFAULT 0"),
                ("bowled_lbw", "INTEGER NOT NULL DEFAULT 0"),
            ],
            "contests": [
                ("contest_type", "TEXT NOT NULL DEFAULT 'Virtual League'"),
                ("status", "TEXT NOT NULL DEFAULT 'OPEN'"),
            ],
        }
        for table, cols in migrations.items():
            existing_cols = {
                row["name"]
                for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
            }
            for col_name, col_def in cols:
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")

    def _ensure_admin_and_defaults(self, conn: sqlite3.Connection) -> None:
        """Ensure cricket_teams, scoring_rules, passwords, and admin user exist on upgraded DBs."""
        now_iso = datetime.now().isoformat(timespec="seconds")
        if conn.execute("SELECT COUNT(*) FROM cricket_teams").fetchone()[0] == 0:
            for code, name, country, p_col, a_col in SEED_CRICKET_TEAMS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO cricket_teams (code, name, country, primary_color, accent_color, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, 1, ?)
                    """,
                    (code, name, country, p_col, a_col, now_iso),
                )

        if conn.execute("SELECT COUNT(*) FROM scoring_rules").fetchone()[0] == 0:
            for fmt, cfg in DEFAULT_SCORING_CONFIGS.items():
                conn.execute(
                    "INSERT OR IGNORE INTO scoring_rules (format, config_json, updated_at) VALUES (?, ?, ?)",
                    (fmt, json.dumps(cfg), now_iso),
                )

        # Ensure existing seeded users have password hashes & full_name
        default_pw_hash = hash_password("Demo@123")
        default_ans_hash = hash_password("wankhede")
        rows = conn.execute("SELECT id, display_name, password_hash, full_name FROM users").fetchall()
        for r in rows:
            if not r["password_hash"]:
                conn.execute(
                    "UPDATE users SET password_hash = ?, security_answer_hash = ?, full_name = COALESCE(NULLIF(full_name, ''), ?) WHERE id = ?",
                    (default_pw_hash, default_ans_hash, r["display_name"], r["id"]),
                )

        admin_row = conn.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1").fetchone()
        if not admin_row:
            conn.execute(
                """
                INSERT INTO users (
                    username, full_name, display_name, email, password_hash, role, status,
                    security_question, security_answer_hash, favorite_team,
                    avatar_color, avatar_path, virtual_credits, is_current, created_at
                ) VALUES (?, ?, ?, ?, ?, 'admin', 'ACTIVE', ?, ?, 'IND', '#F59E0B', '', 1000, 0, ?)
                """,
                (
                    "admin",
                    "System Administrator",
                    "Admin Manager",
                    "admin@fantasycricket.local",
                    hash_password("Admin@123"),
                    "What is your admin recovery code?",
                    hash_password("cricket2026"),
                    now_iso,
                ),
            )

    def _seed_all_data(self, conn: sqlite3.Connection) -> None:
        """Populate realistic users, admin, teams, players, matches, squads, performances, contests, rules, notifications."""
        now = datetime.now()
        now_iso = now.isoformat(timespec="seconds")

        # 1. Seed cricket teams
        for code, name, country, p_col, a_col in SEED_CRICKET_TEAMS:
            conn.execute(
                """
                INSERT INTO cricket_teams (code, name, country, primary_color, accent_color, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, 1, ?)
                """,
                (code, name, country, p_col, a_col, now_iso),
            )

        # 2. Seed scoring rules for T20, ODI, TEST
        for fmt, cfg in DEFAULT_SCORING_CONFIGS.items():
            conn.execute(
                "INSERT INTO scoring_rules (format, config_json, updated_at) VALUES (?, ?, ?)",
                (fmt, json.dumps(cfg), now_iso),
            )

        # 3. Seed users (user 1 = default demo user, users 2-6 = rivals, user 7 = admin)
        demo_hash = hash_password("Demo@123")
        demo_ans = hash_password("wankhede")
        admin_hash = hash_password("Admin@123")
        admin_ans = hash_password("cricket2026")

        users = [
            ("alex_cricket", "Alex Sharma", "Alex Sharma", "alex@fantasycricket.local", demo_hash, "user", "ACTIVE", "What is your favorite cricket stadium?", demo_ans, "IND", "#10B981", "", 500, 1, now_iso),
            ("CricketMaster99", "Rohan Verma", "Rohan Verma", "rohan@demo.local", demo_hash, "user", "ACTIVE", "What is your favorite cricket stadium?", demo_ans, "IND", "#3B82F6", "", 600, 0, now_iso),
            ("YorkerKing", "Liam Carter", "Liam Carter", "liam@demo.local", demo_hash, "user", "ACTIVE", "What is your favorite cricket stadium?", demo_ans, "AUS", "#F59E0B", "", 550, 0, now_iso),
            ("SixerPro", "Priya Nair", "Priya Nair", "priya@demo.local", demo_hash, "user", "ACTIVE", "What is your favorite cricket stadium?", demo_ans, "IND", "#EC4899", "", 700, 0, now_iso),
            ("SpinWizard", "Sam Patel", "Sam Patel", "sam@demo.local", demo_hash, "user", "ACTIVE", "What is your favorite cricket stadium?", demo_ans, "NZ", "#8B5CF6", "", 480, 0, now_iso),
            ("BoundaryBoss", "Mia Clarke", "Mia Clarke", "mia@demo.local", demo_hash, "user", "ACTIVE", "What is your favorite cricket stadium?", demo_ans, "ENG", "#06B6D4", "", 520, 0, now_iso),
            ("admin", "System Administrator", "Admin Manager", "admin@fantasycricket.local", admin_hash, "admin", "ACTIVE", "What is your admin recovery code?", admin_ans, "IND", "#F59E0B", "", 1000, 0, now_iso),
        ]
        conn.executemany(
            """
            INSERT INTO users (
                username, full_name, display_name, email, password_hash, role, status,
                security_question, security_answer_hash, favorite_team,
                avatar_color, avatar_path, virtual_credits, is_current, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            users,
        )

        # 4. Seed 55 players
        for name, team, role, credits, matches_p, runs, wkts, avg, sr, jersey, bat_s, bowl_s in SEED_PLAYERS:
            conn.execute(
                """
                INSERT INTO players (
                    name, country_team, country_full, role, credits,
                    matches_played, total_runs, total_wickets, batting_avg, strike_rate,
                    jersey_number, batting_style, bowling_style, availability_status, photo_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Available', '')
                """,
                (
                    name,
                    team,
                    TEAM_FULL_NAMES[team],
                    role,
                    credits,
                    matches_p,
                    runs,
                    wkts,
                    avg,
                    sr,
                    jersey,
                    bat_s,
                    bowl_s,
                ),
            )

        player_rows = conn.execute("SELECT id, name, country_team, role, credits FROM players").fetchall()
        players_by_team: Dict[str, List[sqlite3.Row]] = {}
        for row in player_rows:
            players_by_team.setdefault(row["country_team"], []).append(row)

        # 5. Seed 6 realistic matches (2 UPCOMING, 1 LIVE, 3 COMPLETED across T20 & ODI)
        matches_data = [
            (
                "T20 Super Series - Match 1",
                "IND", "India", "AUS", "Australia",
                "Wankhede Stadium, Mumbai",
                (now + timedelta(days=1, hours=4)).isoformat(timespec="seconds"),
                "UPCOMING", "T20", "SIMULATED", "", "",
                "Starts soon — Build your 11-player XI!",
            ),
            (
                "Champions Cup - Match 2",
                "ENG", "England", "SA", "South Africa",
                "Lord's Cricket Ground, London",
                (now + timedelta(days=2, hours=7)).isoformat(timespec="seconds"),
                "UPCOMING", "ODI", "SIMULATED", "", "",
                "Upcoming ODI Clash — Contests open",
            ),
            (
                "World Clash - Match 3",
                "IND", "India", "NZ", "New Zealand",
                "Eden Gardens, Kolkata",
                (now - timedelta(hours=1, minutes=20)).isoformat(timespec="seconds"),
                "LIVE", "T20", "SIMULATED", "IND 168/4 (17.0)", "NZ Yet to bat",
                "IND 168/4 (17.0 ov) vs NZ — Simulated Live Match",
            ),
            (
                "Ashes T20 Showdown",
                "AUS", "Australia", "ENG", "England",
                "MCG, Melbourne",
                (now - timedelta(days=2)).isoformat(timespec="seconds"),
                "COMPLETED", "T20", "SIMULATED", "AUS 192/5 (20.0)", "ENG 174/8 (20.0)",
                "AUS won by 18 runs (AUS 192/5 | ENG 174/8)",
            ),
            (
                "Southern Hemisphere Cup",
                "SA", "South Africa", "NZ", "New Zealand",
                "Newlands, Cape Town",
                (now - timedelta(days=4)).isoformat(timespec="seconds"),
                "COMPLETED", "T20", "SIMULATED", "SA 158/7 (20.0)", "NZ 161/5 (18.4)",
                "NZ won by 5 wickets (SA 158/7 | NZ 161/5)",
            ),
        ]
        conn.executemany(
            """
            INSERT INTO matches (
                title, team_a, team_a_full, team_b, team_b_full,
                venue, match_date, status, match_format, data_source,
                team_a_score, team_b_score, summary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            matches_data,
        )

        # 6. Populate 22-player squads and realistic performances
        rng = random.Random(42)
        match_rows = conn.execute("SELECT id, team_a, team_b, status, match_format FROM matches").fetchall()
        for m in match_rows:
            squad = players_by_team[m["team_a"]] + players_by_team[m["team_b"]]
            fmt = m["match_format"]
            for p in squad:
                conn.execute(
                    "INSERT INTO match_squads (match_id, player_id) VALUES (?, ?)",
                    (m["id"], p["id"]),
                )
                perf = self._generate_initial_performance(rng, p["role"], m["status"])
                bd = calculate_player_breakdown(perf, match_format=fmt)
                conn.execute(
                    """
                    INSERT INTO match_performances (
                        match_id, player_id, runs, balls_faced, fours, sixes, is_out,
                        balls_bowled, maidens, runs_conceded, wickets, bowled_lbw,
                        catches, run_outs, stumpings, fantasy_points
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        m["id"], p["id"],
                        perf["runs"], perf["balls_faced"], perf["fours"], perf["sixes"], int(perf["is_out"]),
                        perf["balls_bowled"], perf["maidens"], perf["runs_conceded"], perf["wickets"], perf["bowled_lbw"],
                        perf["catches"], perf["run_outs"], perf["stumpings"], bd["base_points"],
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO fantasy_points_breakdown (
                        match_id, player_id, batting_points, bowling_points, fielding_points, total_points, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (m["id"], p["id"], bd["batting_points"], bd["bowling_points"], bd["fielding_points"], bd["base_points"], now_iso),
                )

        # 7. Seed contests for all matches
        contest_templates = [
            ("Mega Virtual League", 50, 500, 50, "Grand Virtual League", "Top fantasy managers battle for 500 virtual prize points"),
            ("Pro Head-to-Head", 25, 200, 10, "Small League", "Small-group virtual points contest"),
            ("Beginner Practice Cup", 0, 100, 100, "Practice Free", "Free entry contest using virtual points only"),
        ]
        for m in match_rows:
            c_status = "OPEN" if m["status"] == "UPCOMING" else ("LOCKED" if m["status"] == "LIVE" else "COMPLETED")
            for c_name, entry_cr, prize_pts, max_sp, c_type, desc in contest_templates:
                conn.execute(
                    """
                    INSERT INTO contests (match_id, name, entry_credits, prize_points, max_spots, contest_type, status, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (m["id"], c_name, entry_cr, prize_pts, max_sp, c_type, c_status, desc),
                )

        # 8. Seed sample teams & entries
        self._seed_sample_teams_and_entries(conn, rng, players_by_team, now_iso)

        # 9. Seed welcome notifications & activity log
        conn.execute(
            """
            INSERT INTO notifications (user_id, title, message, category, is_read, created_at)
            VALUES (?, ?, ?, ?, 0, ?)
            """,
            (
                1,
                "Welcome to Fantasy Cricket!",
                "You have 500 virtual credits ready. Pick your 11-player XI for IND vs AUS!",
                "SYSTEM",
                now_iso,
            ),
        )
        conn.execute(
            """
            INSERT INTO notifications (user_id, title, message, category, is_read, created_at)
            VALUES (?, ?, ?, ?, 0, ?)
            """,
            (
                1,
                "Live Match In Progress",
                "World Clash - Match 3 (IND vs NZ) is currently LIVE. Check the Match Centre & Leaderboard!",
                "MATCH",
                now_iso,
            ),
        )
        conn.execute(
            "INSERT INTO activity_logs (user_id, username, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
            (1, "system", "DATABASE_SEEDED", "Initialized 55 players, 5 matches, 15 contests, and demo accounts.", now_iso),
        )

    def _generate_initial_performance(
        self, rng: random.Random, role: str, status: str
    ) -> Dict:
        """Generate realistic T20 batting, bowling, and fielding numbers for a player."""
        if status == "UPCOMING":
            return {
                "runs": 0, "balls_faced": 0, "fours": 0, "sixes": 0, "is_out": 0,
                "balls_bowled": 0, "maidens": 0, "runs_conceded": 0, "wickets": 0, "bowled_lbw": 0,
                "catches": 0, "run_outs": 0, "stumpings": 0,
            }

        scale = 0.75 if status == "LIVE" else 1.0
        runs = balls_faced = fours = sixes = is_out = 0
        balls_bowled = maidens = runs_conceded = wickets = bowled_lbw = 0

        if role in ("BAT", "WK"):
            runs = int(rng.randint(8, 88) * scale)
            balls_faced = max(int(runs > 0), int(runs / rng.uniform(1.05, 1.65)))
            fours = min(runs // 4, rng.randint(0, max(1, runs // 8)))
            sixes = min((runs - fours * 4) // 6, rng.randint(0, max(0, runs // 18)))
            is_out = 1 if (runs > 0 and rng.random() < 0.7) else 0
        elif role == "AR":
            runs = int(rng.randint(5, 52) * scale)
            balls_faced = max(int(runs > 0), int(runs / rng.uniform(1.1, 1.6)))
            fours = min(runs // 4, rng.randint(0, max(1, runs // 10)))
            sixes = min((runs - fours * 4) // 6, rng.randint(0, max(0, runs // 20)))
            is_out = 1 if (runs > 0 and rng.random() < 0.7) else 0
            balls_bowled = rng.choice([12, 18, 24]) if status == "COMPLETED" else rng.choice([6, 12, 18])
            wickets = rng.choices([0, 1, 2, 3], weights=[35, 35, 22, 8])[0]
            bowled_lbw = 1 if (wickets > 0 and rng.random() < 0.35) else 0
            runs_conceded = int((balls_bowled / 6.0) * rng.uniform(5.2, 9.8))
            maidens = 1 if rng.random() < 0.15 else 0
        else:
            runs = rng.randint(0, 14)
            balls_faced = rng.randint(0, 10) if runs > 0 else 0
            fours = 1 if runs >= 6 else 0
            balls_bowled = rng.choice([18, 24]) if status == "COMPLETED" else rng.choice([12, 18])
            wickets = rng.choices([0, 1, 2, 3, 4], weights=[20, 35, 25, 15, 5])[0]
            bowled_lbw = min(wickets, 1 if (wickets > 0 and rng.random() < 0.4) else 0)
            runs_conceded = int((balls_bowled / 6.0) * rng.uniform(4.5, 9.5))
            maidens = 1 if rng.random() < 0.25 else 0

        catches = rng.choices([0, 1, 2], weights=[55, 35, 10])[0]
        stumpings = 1 if (role == "WK" and rng.random() < 0.22) else 0
        run_outs = 1 if rng.random() < 0.12 else 0

        return {
            "runs": runs, "balls_faced": balls_faced, "fours": fours, "sixes": sixes, "is_out": is_out,
            "balls_bowled": balls_bowled, "maidens": maidens, "runs_conceded": runs_conceded,
            "wickets": wickets, "bowled_lbw": bowled_lbw,
            "catches": catches, "run_outs": run_outs, "stumpings": stumpings,
        }

    def _pick_valid_11(
        self, rng: random.Random, squad: List[sqlite3.Row], team_a: str
    ) -> List[sqlite3.Row]:
        """Pick a valid 11-player team (<=100 credits, >=1 WK, >=3 BAT, >=1 AR, >=3 BOWL, <=7 per side)."""
        for _ in range(250):
            wk = [p for p in squad if p["role"] == "WK"]
            bat = [p for p in squad if p["role"] == "BAT"]
            ar = [p for p in squad if p["role"] == "AR"]
            bowl = [p for p in squad if p["role"] == "BOWL"]

            chosen = [rng.choice(wk)]
            chosen += rng.sample(bat, 3)
            chosen += [rng.choice(ar)]
            chosen += rng.sample(bowl, 3)

            chosen_ids = {p["id"] for p in chosen}
            remaining = [p for p in squad if p["id"] not in chosen_ids]
            chosen += rng.sample(remaining, 3)

            total_cr = sum(p["credits"] for p in chosen)
            team_a_cnt = sum(1 for p in chosen if p["country_team"] == team_a)
            if total_cr <= 100.0 and 4 <= team_a_cnt <= 7:
                return chosen

        wk = sorted([p for p in squad if p["role"] == "WK"], key=lambda r: r["credits"])[:1]
        bat = sorted([p for p in squad if p["role"] == "BAT"], key=lambda r: r["credits"])[:4]
        ar = sorted([p for p in squad if p["role"] == "AR"], key=lambda r: r["credits"])[:2]
        bowl = sorted([p for p in squad if p["role"] == "BOWL"], key=lambda r: r["credits"])[:4]
        return wk + bat + ar + bowl

    def _seed_sample_teams_and_entries(
        self,
        conn: sqlite3.Connection,
        rng: random.Random,
        players_by_team: Dict[str, List[sqlite3.Row]],
        now_iso: str,
    ) -> None:
        target_matches = conn.execute(
            "SELECT id, team_a, team_b, status, match_format FROM matches ORDER BY id"
        ).fetchall()

        user_team_labels = {
            1: "Alex Strikers XI",
            2: "Master Blasters",
            3: "Yorker Express",
            4: "Powerplay Sixers",
            5: "Spin Attackers",
            6: "Royal Challengers",
        }

        for m in target_matches:
            squad = players_by_team[m["team_a"]] + players_by_team[m["team_b"]]
            perf_rows = conn.execute(
                "SELECT * FROM match_performances WHERE match_id = ?", (m["id"],)
            ).fetchall()
            perf_map = {r["player_id"]: dict(r) for r in perf_rows}

            if m["status"] == "UPCOMING" and m["id"] == 1:
                user_ids = [2, 3]
            elif m["status"] in ("LIVE", "COMPLETED"):
                user_ids = [1, 2, 3, 4, 5, 6]
            else:
                user_ids = [2, 4]

            contests = conn.execute(
                "SELECT id FROM contests WHERE match_id = ? ORDER BY id", (m["id"],)
            ).fetchall()

            for uid in user_ids:
                chosen = self._pick_valid_11(rng, squad, m["team_a"])
                chosen_ids = [p["id"] for p in chosen]
                cap, vc = rng.sample(chosen_ids, 2)
                total_cr = round(sum(p["credits"] for p in chosen), 1)
                _, total_pts = calculate_team_points(
                    chosen_ids, cap, vc, perf_map, match_format=m["match_format"]
                )
                t_name = f"{user_team_labels[uid]} ({m['team_a']}v{m['team_b']})"

                cur = conn.execute(
                    """
                    INSERT INTO teams (
                        user_id, match_id, name, captain_id, vice_captain_id,
                        total_credits, total_points, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (uid, m["id"], t_name, cap, vc, total_cr, total_pts, now_iso, now_iso),
                )
                team_id = cur.lastrowid
                conn.executemany(
                    "INSERT INTO team_players (team_id, player_id) VALUES (?, ?)",
                    [(team_id, pid) for pid in chosen_ids],
                )
                conn.execute(
                    "INSERT INTO captain_selections (team_id, captain_id, vice_captain_id, updated_at) VALUES (?, ?, ?, ?)",
                    (team_id, cap, vc, now_iso),
                )

                if contests and (m["status"] in ("LIVE", "COMPLETED") or uid != 1):
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO contest_entries (contest_id, user_id, team_id, joined_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        (contests[0]["id"], uid, team_id, now_iso),
                    )

    # ------------------------------------------------------------------
    # Authentication & Session Management
    # ------------------------------------------------------------------
    def register_user(
        self,
        full_name: str,
        username: str,
        email: str,
        password: str,
        confirm_password: str,
        security_question: str = "What is your favorite cricket stadium?",
        security_answer: str = "mumbai",
        favorite_team: str = "IND",
    ) -> Tuple[bool, str, Optional[Dict]]:
        """Register a new standard user with validation, duplicate checks, and bcrypt hashing."""
        full_name = full_name.strip()
        username = username.strip()
        email = email.strip().lower()
        security_answer = security_answer.strip().lower()

        if len(full_name) < 2:
            return False, "Full name must be at least 2 characters.", None
        if len(username) < 3 or " " in username:
            return False, "Username must be at least 3 characters without spaces.", None
        if "@" not in email or "." not in email.split("@")[-1]:
            return False, "Please enter a valid email address.", None
        if len(password) < 6:
            return False, "Password must be at least 6 characters long.", None
        if password != confirm_password:
            return False, "Passwords do not match.", None
        if not security_answer:
            return False, "Please provide a security answer for password recovery.", None

        with self._connection_scope() as conn:
            dup_u = conn.execute(
                "SELECT 1 FROM users WHERE LOWER(username) = LOWER(?)", (username,)
            ).fetchone()
            if dup_u:
                return False, f"Username '{username}' is already registered.", None

            dup_e = conn.execute(
                "SELECT 1 FROM users WHERE LOWER(email) = LOWER(?)", (email,)
            ).fetchone()
            if dup_e:
                return False, f"Email '{email}' is already registered.", None

            now_iso = datetime.now().isoformat(timespec="seconds")
            pw_hash = hash_password(password)
            ans_hash = hash_password(security_answer)

            conn.execute("UPDATE users SET is_current = 0")
            cur = conn.execute(
                """
                INSERT INTO users (
                    username, full_name, display_name, email, password_hash,
                    role, status, security_question, security_answer_hash,
                    favorite_team, avatar_color, avatar_path, virtual_credits, is_current, created_at
                ) VALUES (?, ?, ?, ?, ?, 'user', 'ACTIVE', ?, ?, ?, '#10B981', '', 500, 1, ?)
                """,
                (
                    username, full_name, full_name, email, pw_hash,
                    security_question.strip() or "What is your favorite cricket stadium?",
                    ans_hash, favorite_team, now_iso,
                ),
            )
            uid = cur.lastrowid
            conn.execute(
                """
                INSERT INTO notifications (user_id, title, message, category, is_read, created_at)
                VALUES (?, ?, ?, 'SYSTEM', 0, ?)
                """,
                (
                    uid,
                    "Account Created!",
                    f"Welcome {full_name}! You received 500 virtual credits to start building teams.",
                    now_iso,
                ),
            )
            conn.execute(
                "INSERT INTO activity_logs (user_id, username, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
                (uid, username, "USER_REGISTERED", f"New user registered: {email}", now_iso),
            )
            user = dict(conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone())
            return True, f"Account '{username}' created successfully!", user

    def authenticate_user(
        self, identifier: str, password: str, remember_me: bool = False
    ) -> Tuple[bool, str, Optional[Dict]]:
        """Authenticate by username or email, enforce active status, and persist session."""
        ident = identifier.strip()
        if not ident or not password:
            return False, "Please enter both username/email and password.", None

        with self._connection_scope() as conn:
            row = conn.execute(
                """
                SELECT * FROM users
                WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)
                LIMIT 1
                """,
                (ident, ident),
            ).fetchone()
            if not row:
                return False, "Invalid username/email or password.", None
            if row["status"] != "ACTIVE":
                return False, "Your account is currently suspended. Contact an administrator.", None
            if not verify_password(password, row["password_hash"]):
                return False, "Invalid username/email or password.", None

            conn.execute("UPDATE users SET is_current = 0")
            conn.execute("UPDATE users SET is_current = 1 WHERE id = ?", (row["id"],))

            # Persist remember me preference globally (user_id=0)
            conn.execute(
                "INSERT OR REPLACE INTO app_settings (user_id, setting_key, setting_value) VALUES (0, 'last_username', ?)",
                (row["username"],),
            )
            conn.execute(
                "INSERT OR REPLACE INTO app_settings (user_id, setting_key, setting_value) VALUES (0, 'remember_user_id', ?)",
                (str(row["id"]) if remember_me else "",),
            )
            now_iso = datetime.now().isoformat(timespec="seconds")
            conn.execute(
                "INSERT INTO activity_logs (user_id, username, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
                (row["id"], row["username"], "USER_LOGIN", f"Role: {row['role']}", now_iso),
            )
            updated = dict(conn.execute("SELECT * FROM users WHERE id = ?", (row["id"],)).fetchone())
            return True, f"Welcome back, {updated['display_name']}!", updated

    def logout_current_user(self) -> None:
        """Clear remembered auto-login session and log user logout."""
        with self._connection_scope() as conn:
            row = conn.execute("SELECT id, username FROM users WHERE is_current = 1 LIMIT 1").fetchone()
            conn.execute(
                "INSERT OR REPLACE INTO app_settings (user_id, setting_key, setting_value) VALUES (0, 'remember_user_id', '')"
            )
            if row:
                now_iso = datetime.now().isoformat(timespec="seconds")
                conn.execute(
                    "INSERT INTO activity_logs (user_id, username, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
                    (row["id"], row["username"], "USER_LOGOUT", "User logged out", now_iso),
                )

    def get_remembered_login(self) -> Tuple[Optional[Dict], str]:
        """Return (auto_login_user_dict_or_None, last_username)."""
        with self._connection_scope() as conn:
            last_row = conn.execute(
                "SELECT setting_value FROM app_settings WHERE user_id = 0 AND setting_key = 'last_username'"
            ).fetchone()
            rem_row = conn.execute(
                "SELECT setting_value FROM app_settings WHERE user_id = 0 AND setting_key = 'remember_user_id'"
            ).fetchone()
            last_uname = last_row["setting_value"] if last_row else ""
            rem_uid = rem_row["setting_value"] if rem_row else ""
            if rem_uid and rem_uid.isdigit():
                user = conn.execute(
                    "SELECT * FROM users WHERE id = ? AND status = 'ACTIVE'",
                    (int(rem_uid),),
                ).fetchone()
                if user:
                    conn.execute("UPDATE users SET is_current = 0")
                    conn.execute("UPDATE users SET is_current = 1 WHERE id = ?", (user["id"],))
                    return dict(user), last_uname
            return None, last_uname

    def set_current_user(self, user_id: int) -> None:
        with self._connection_scope() as conn:
            conn.execute("UPDATE users SET is_current = 0")
            conn.execute("UPDATE users SET is_current = 1 WHERE id = ?", (user_id,))

    def get_forgot_password_question(self, identifier: str) -> Tuple[bool, str, Optional[Dict]]:
        """Look up account by username or email and return its security question."""
        ident = identifier.strip()
        if not ident:
            return False, "Enter your username or email.", None
        with self._connection_scope() as conn:
            row = conn.execute(
                "SELECT id, username, email, security_question FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)",
                (ident, ident),
            ).fetchone()
            if not row:
                return False, "No account found matching that username or email.", None
            return True, "Account located.", dict(row)

    def reset_password_with_security_answer(
        self,
        identifier: str,
        security_answer: str,
        new_password: str,
        confirm_password: str,
    ) -> Tuple[bool, str]:
        """Verify security answer and reset password securely."""
        if len(new_password) < 6:
            return False, "New password must be at least 6 characters long."
        if new_password != confirm_password:
            return False, "Passwords do not match."
        ident = identifier.strip()
        ans = security_answer.strip().lower()
        with self._connection_scope() as conn:
            row = conn.execute(
                "SELECT id, username, security_answer_hash FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)",
                (ident, ident),
            ).fetchone()
            if not row:
                return False, "Account not found."
            if not verify_password(ans, row["security_answer_hash"]):
                return False, "Security answer does not match our records."
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (hash_password(new_password), row["id"]),
            )
            now_iso = datetime.now().isoformat(timespec="seconds")
            conn.execute(
                "INSERT INTO activity_logs (user_id, username, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
                (row["id"], row["username"], "PASSWORD_RESET", "Password reset via security question", now_iso),
            )
            return True, "Password reset successfully! You can now log in."

    def change_password(
        self, user_id: int, current_password: str, new_password: str, confirm_password: str
    ) -> Tuple[bool, str]:
        """Change password after verifying current password."""
        if len(new_password) < 6:
            return False, "New password must be at least 6 characters."
        if new_password != confirm_password:
            return False, "New password and confirmation do not match."
        with self._connection_scope() as conn:
            row = conn.execute(
                "SELECT id, username, password_hash FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if not row:
                return False, "User not found."
            if not verify_password(current_password, row["password_hash"]):
                return False, "Current password is incorrect."
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (hash_password(new_password), user_id),
            )
            self._add_notification_conn(
                conn, user_id, "Password Changed", "Your account password was updated successfully.", "SECURITY"
            )
            return True, "Password changed successfully!"

    # ------------------------------------------------------------------
    # User & Profile Methods
    # ------------------------------------------------------------------
    def get_current_user(self) -> Dict:
        """Return the active user's profile dictionary."""
        with self._connection_scope() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE is_current = 1 ORDER BY id LIMIT 1"
            ).fetchone()
            if not row:
                row = conn.execute("SELECT * FROM users ORDER BY id LIMIT 1").fetchone()
            return dict(row)

    def update_user_profile(
        self,
        user_id: int,
        username: str,
        display_name: str,
        email: str,
        favorite_team: str,
        avatar_color: str,
        avatar_path: str = "",
        full_name: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """Update user profile fields in SQLite."""
        username = username.strip()
        display_name = display_name.strip()
        email = email.strip().lower()
        if not username or not display_name:
            return False, "Username and Display Name cannot be empty."
        if email and "@" not in email:
            return False, "Please enter a valid email address."
        try:
            with self._connection_scope() as conn:
                if email:
                    dup_e = conn.execute(
                        "SELECT 1 FROM users WHERE LOWER(email) = LOWER(?) AND id != ?",
                        (email, user_id),
                    ).fetchone()
                    if dup_e:
                        return False, f"Email '{email}' is already used by another account."
                resolved_full = (full_name or display_name).strip()
                conn.execute(
                    """
                    UPDATE users
                    SET username = ?, full_name = ?, display_name = ?, email = ?,
                        favorite_team = ?, avatar_color = ?, avatar_path = ?
                    WHERE id = ?
                    """,
                    (
                        username,
                        resolved_full,
                        display_name,
                        email,
                        favorite_team,
                        avatar_color,
                        avatar_path,
                        user_id,
                    ),
                )
                self._add_notification_conn(
                    conn, user_id, "Profile Updated", "Your profile details have been saved.", "PROFILE"
                )
            return True, "Profile updated successfully!"
        except sqlite3.IntegrityError:
            return False, f"Username '{username}' is already taken."

    def get_user_stats_summary(self, user_id: int) -> Dict:
        """Return aggregate stats for the user dashboard and profile page."""
        with self._connection_scope() as conn:
            teams_count = conn.execute(
                "SELECT COUNT(*) FROM teams WHERE user_id = ?", (user_id,)
            ).fetchone()[0]
            matches_played = conn.execute(
                """
                SELECT COUNT(DISTINCT m.id)
                FROM teams t
                JOIN matches m ON m.id = t.match_id
                WHERE t.user_id = ? AND m.status IN ('LIVE', 'COMPLETED')
                """,
                (user_id,),
            ).fetchone()[0]
            total_points = conn.execute(
                "SELECT COALESCE(SUM(total_points), 0.0) FROM teams WHERE user_id = ?",
                (user_id,),
            ).fetchone()[0]
            contests_joined = conn.execute(
                "SELECT COUNT(*) FROM contest_entries WHERE user_id = ?", (user_id,)
            ).fetchone()[0]
            return {
                "teams_created": teams_count,
                "matches_played": matches_played,
                "total_points": round(float(total_points), 1),
                "contests_joined": contests_joined,
            }

    # ------------------------------------------------------------------
    # Notifications & Settings
    # ------------------------------------------------------------------
    def _add_notification_conn(
        self, conn: sqlite3.Connection, user_id: int, title: str, message: str, category: str = "INFO"
    ) -> None:
        now_iso = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            """
            INSERT INTO notifications (user_id, title, message, category, is_read, created_at)
            VALUES (?, ?, ?, ?, 0, ?)
            """,
            (user_id, title, message, category, now_iso),
        )

    def add_notification(
        self, user_id: int, title: str, message: str, category: str = "INFO"
    ) -> None:
        with self._connection_scope() as conn:
            self._add_notification_conn(conn, user_id, title, message, category)

    def get_notifications(self, user_id: int, unread_only: bool = False) -> List[Dict]:
        with self._connection_scope() as conn:
            q = "SELECT * FROM notifications WHERE user_id = ?"
            if unread_only:
                q += " AND is_read = 0"
            q += " ORDER BY id DESC"
            return [dict(r) for r in conn.execute(q, (user_id,)).fetchall()]

    def get_unread_notification_count(self, user_id: int) -> int:
        with self._connection_scope() as conn:
            return conn.execute(
                "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0",
                (user_id,),
            ).fetchone()[0]

    def mark_notification_read(self, notif_id: int, user_id: int) -> None:
        with self._connection_scope() as conn:
            conn.execute(
                "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
                (notif_id, user_id),
            )

    def mark_all_notifications_read(self, user_id: int) -> None:
        with self._connection_scope() as conn:
            conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))

    def delete_notification(self, notif_id: int, user_id: int) -> None:
        with self._connection_scope() as conn:
            conn.execute(
                "DELETE FROM notifications WHERE id = ? AND user_id = ?", (notif_id, user_id)
            )

    def clear_notifications(self, user_id: int) -> None:
        with self._connection_scope() as conn:
            conn.execute("DELETE FROM notifications WHERE user_id = ?", (user_id,))

    def get_user_settings(self, user_id: int) -> Dict[str, str]:
        defaults = {
            "theme": "Dark Navy & Emerald",
            "default_format": "T20",
            "notify_team_events": "true",
            "notify_contest_events": "true",
            "notify_match_events": "true",
            "auto_tick_countdown": "true",
        }
        with self._connection_scope() as conn:
            rows = conn.execute(
                "SELECT setting_key, setting_value FROM app_settings WHERE user_id = ?",
                (user_id,),
            ).fetchall()
            for r in rows:
                defaults[r["setting_key"]] = r["setting_value"]
        return defaults

    def save_user_settings(self, user_id: int, settings: Dict[str, str]) -> None:
        with self._connection_scope() as conn:
            for k, v in settings.items():
                conn.execute(
                    "INSERT OR REPLACE INTO app_settings (user_id, setting_key, setting_value) VALUES (?, ?, ?)",
                    (user_id, str(k), str(v)),
                )

    # ------------------------------------------------------------------
    # Cricket Teams & Players Management
    # ------------------------------------------------------------------
    def get_cricket_teams(self, active_only: bool = False) -> List[Dict]:
        with self._connection_scope() as conn:
            q = "SELECT * FROM cricket_teams"
            if active_only:
                q += " WHERE is_active = 1"
            q += " ORDER BY code"
            return [dict(r) for r in conn.execute(q).fetchall()]

    def add_cricket_team(
        self, code: str, name: str, country: str, primary_color: str = "#1D4ED8", accent_color: str = "#F59E0B"
    ) -> Tuple[bool, str]:
        code = code.strip().upper()[:5]
        name = name.strip()
        country = country.strip()
        if not code or not name or not country:
            return False, "Team code, name, and country are required."
        now_iso = datetime.now().isoformat(timespec="seconds")
        try:
            with self._connection_scope() as conn:
                conn.execute(
                    """
                    INSERT INTO cricket_teams (code, name, country, primary_color, accent_color, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, 1, ?)
                    """,
                    (code, name, country, primary_color, accent_color, now_iso),
                )
                TEAM_FULL_NAMES[code] = name
            return True, f"Cricket team '{name} ({code})' added."
        except sqlite3.IntegrityError:
            return False, f"Team code '{code}' already exists."

    def update_cricket_team(
        self, team_id: int, code: str, name: str, country: str,
        primary_color: str, accent_color: str, is_active: int = 1
    ) -> Tuple[bool, str]:
        code = code.strip().upper()[:5]
        name = name.strip()
        country = country.strip()
        if not code or not name or not country:
            return False, "Team code, name, and country are required."
        try:
            with self._connection_scope() as conn:
                conn.execute(
                    """
                    UPDATE cricket_teams
                    SET code = ?, name = ?, country = ?, primary_color = ?, accent_color = ?, is_active = ?
                    WHERE id = ?
                    """,
                    (code, name, country, primary_color, accent_color, int(is_active), team_id),
                )
                TEAM_FULL_NAMES[code] = name
            return True, f"Cricket team '{name}' updated."
        except sqlite3.IntegrityError:
            return False, f"Team code '{code}' already exists."

    def delete_cricket_team(self, team_id: int) -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            row = conn.execute("SELECT code, name FROM cricket_teams WHERE id = ?", (team_id,)).fetchone()
            if not row:
                return False, "Cricket team not found."
            in_use = conn.execute(
                "SELECT COUNT(*) FROM matches WHERE team_a = ? OR team_b = ?",
                (row["code"], row["code"]),
            ).fetchone()[0]
            if in_use > 0:
                return False, f"Cannot delete '{row['code']}' because it is assigned to {in_use} match(es)."
            conn.execute("DELETE FROM cricket_teams WHERE id = ?", (team_id,))
            return True, f"Cricket team '{row['name']}' deleted."

    def get_all_players(self) -> List[Dict]:
        with self._connection_scope() as conn:
            rows = conn.execute(
                """
                SELECT * FROM players
                ORDER BY country_team,
                    CASE role WHEN 'WK' THEN 1 WHEN 'BAT' THEN 2 WHEN 'AR' THEN 3 ELSE 4 END,
                    credits DESC, name
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_players_by_category(
        self,
        role: str = "ALL",
        search_query: str = "",
        team_filter: str = "ALL",
        availability_filter: str = "ALL",
    ) -> List[Dict]:
        """Query players from SQLite filtered by category (WK/BAT/AR/BOWL), team, availability, and search."""
        query = """
            SELECT * FROM players
            WHERE 1=1
        """
        params: List = []
        if role and role.upper() != "ALL":
            query += " AND role = ?"
            params.append(normalize_player_category(role))
        if team_filter and team_filter.upper() != "ALL":
            query += " AND country_team = ?"
            params.append(team_filter.strip().upper())
        if availability_filter and availability_filter != "ALL":
            query += " AND availability_status = ?"
            params.append(availability_filter)
        if search_query and search_query.strip():
            like = f"%{search_query.strip().lower()}%"
            query += (
                " AND (LOWER(name) LIKE ? OR LOWER(country_team) LIKE ? "
                "OR LOWER(country_full) LIKE ? OR LOWER(role) LIKE ? "
                "OR LOWER(batting_style) LIKE ? OR LOWER(bowling_style) LIKE ?)"
            )
            params.extend([like] * 6)

        query += """
            ORDER BY CASE role WHEN 'WK' THEN 1 WHEN 'BAT' THEN 2 WHEN 'AR' THEN 3 ELSE 4 END,
                     credits DESC, name
        """
        with self._connection_scope() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def get_category_counts(self, match_id: Optional[int] = None) -> Dict[str, int]:
        """Return counts of players in WK, BAT, AR, BOWL (and ALL) in DB or for a specific match."""
        counts = {"ALL": 0, "WK": 0, "BAT": 0, "AR": 0, "BOWL": 0}
        with self._connection_scope() as conn:
            if match_id is not None:
                rows = conn.execute(
                    """
                    SELECT p.role, COUNT(*) AS cnt
                    FROM match_squads ms
                    JOIN players p ON p.id = ms.player_id
                    WHERE ms.match_id = ?
                    GROUP BY p.role
                    """,
                    (match_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT role, COUNT(*) AS cnt FROM players GROUP BY role"
                ).fetchall()
            for r in rows:
                role_key = normalize_player_category(r["role"])
                counts[role_key] = counts.get(role_key, 0) + int(r["cnt"])
                counts["ALL"] += int(r["cnt"])
        return counts

    def add_player(
        self,
        name: str,
        country_team: str,
        role: str,
        credits: float,
        matches_played: int = 0,
        total_runs: int = 0,
        total_wickets: int = 0,
        batting_avg: float = 0.0,
        strike_rate: float = 0.0,
        jersey_number: int = 1,
        batting_style: str = "Right-hand bat",
        bowling_style: str = "Right-arm medium",
        availability_status: str = "Available",
        photo_path: str = "",
    ) -> Tuple[bool, str, Optional[int]]:
        name = name.strip()
        country_team = country_team.strip().upper()
        role = normalize_player_category(role)
        if not name or not country_team:
            return False, "Player name and team code are required."
        if role not in PLAYER_CATEGORIES:
            return False, "Invalid playing category. Must be WK, BAT, AR, or BOWL.", None
        if role not in ("WK", "BAT", "AR", "BOWL"):
            return False, "Invalid playing role.", None
        if not (5.0 <= float(credits) <= 15.0):
            return False, "Credits must be between 5.0 and 15.0.", None

        try:
            with self._connection_scope() as conn:
                ct = conn.execute(
                    "SELECT name FROM cricket_teams WHERE code = ?", (country_team,)
                ).fetchone()
                country_full = ct["name"] if ct else TEAM_FULL_NAMES.get(country_team, country_team)
                cur = conn.execute(
                    """
                    INSERT INTO players (
                        name, country_team, country_full, role, credits,
                        matches_played, total_runs, total_wickets, batting_avg, strike_rate,
                        jersey_number, batting_style, bowling_style, availability_status, photo_path
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        name, country_team, country_full, role, round(float(credits), 1),
                        int(matches_played), int(total_runs), int(total_wickets),
                        round(float(batting_avg), 1), round(float(strike_rate), 1),
                        int(jersey_number), batting_style.strip() or "Right-hand bat",
                        bowling_style.strip() or "None", availability_status, photo_path,
                    ),
                )
                return True, f"Player '{name}' added successfully!", cur.lastrowid
        except sqlite3.IntegrityError:
            return False, f"Player '{name}' already exists.", None

    def update_player(
        self,
        player_id: int,
        name: str,
        country_team: str,
        role: str,
        credits: float,
        matches_played: int,
        total_runs: int,
        total_wickets: int,
        batting_avg: float,
        strike_rate: float,
        jersey_number: int,
        batting_style: str,
        bowling_style: str,
        availability_status: str,
        photo_path: str = "",
    ) -> Tuple[bool, str]:
        name = name.strip()
        country_team = country_team.strip().upper()
        role = normalize_player_category(role)
        if not name or not country_team:
            return False, "Player name and team code are required."
        if role not in PLAYER_CATEGORIES:
            return False, "Invalid playing category. Must be WK, BAT, AR, or BOWL."
        try:
            with self._connection_scope() as conn:
                ct = conn.execute(
                    "SELECT name FROM cricket_teams WHERE code = ?", (country_team,)
                ).fetchone()
                country_full = ct["name"] if ct else TEAM_FULL_NAMES.get(country_team, country_team)
                conn.execute(
                    """
                    UPDATE players
                    SET name = ?, country_team = ?, country_full = ?, role = ?, credits = ?,
                        matches_played = ?, total_runs = ?, total_wickets = ?,
                        batting_avg = ?, strike_rate = ?, jersey_number = ?,
                        batting_style = ?, bowling_style = ?, availability_status = ?, photo_path = ?
                    WHERE id = ?
                    """,
                    (
                        name, country_team, country_full, role, round(float(credits), 1),
                        int(matches_played), int(total_runs), int(total_wickets),
                        round(float(batting_avg), 1), round(float(strike_rate), 1),
                        int(jersey_number), batting_style, bowling_style, availability_status,
                        photo_path, player_id,
                    ),
                )
                return True, f"Player '{name}' updated."
        except sqlite3.IntegrityError:
            return False, f"Player '{name}' already exists."

    def delete_player(self, player_id: int) -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            row = conn.execute("SELECT name FROM players WHERE id = ?", (player_id,)).fetchone()
            if not row:
                return False, "Player not found."
            used_cap = conn.execute(
                "SELECT COUNT(*) FROM teams WHERE captain_id = ? OR vice_captain_id = ?",
                (player_id, player_id),
            ).fetchone()[0]
            if used_cap > 0:
                return False, f"Cannot delete '{row['name']}' because they are Captain/Vice-Captain of {used_cap} saved team(s)."
            conn.execute("DELETE FROM players WHERE id = ?", (player_id,))
            return True, f"Player '{row['name']}' deleted."

    # ------------------------------------------------------------------
    # Match & Squad Methods
    # ------------------------------------------------------------------
    def get_matches(self, status: Optional[str] = None) -> List[Dict]:
        """Return matches filtered by optional status ('UPCOMING', 'LIVE', 'COMPLETED')."""
        with self._connection_scope() as conn:
            if status and status != "ALL":
                rows = conn.execute(
                    "SELECT * FROM matches WHERE status = ? ORDER BY id", (status,)
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM matches
                    ORDER BY CASE status
                        WHEN 'LIVE' THEN 1
                        WHEN 'UPCOMING' THEN 2
                        ELSE 3
                    END, id
                    """
                ).fetchall()
            return [dict(r) for r in rows]

    def get_match(self, match_id: int) -> Optional[Dict]:
        with self._connection_scope() as conn:
            row = conn.execute(
                "SELECT * FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            return dict(row) if row else None

    def add_match(
        self,
        title: str,
        team_a: str,
        team_b: str,
        venue: str,
        match_date: str,
        status: str = "UPCOMING",
        match_format: str = "T20",
        data_source: str = "SIMULATED",
        summary: str = "",
        auto_assign_squad: bool = True,
    ) -> Tuple[bool, str, Optional[int]]:
        title = title.strip()
        team_a = team_a.strip().upper()
        team_b = team_b.strip().upper()
        venue = venue.strip()
        if not title or not venue or not team_a or not team_b:
            return False, "Match title, teams, and venue are required.", None
        if team_a == team_b:
            return False, "Team A and Team B must be different teams.", None

        with self._connection_scope() as conn:
            ta_row = conn.execute("SELECT name FROM cricket_teams WHERE code = ?", (team_a,)).fetchone()
            tb_row = conn.execute("SELECT name FROM cricket_teams WHERE code = ?", (team_b,)).fetchone()
            ta_full = ta_row["name"] if ta_row else TEAM_FULL_NAMES.get(team_a, team_a)
            tb_full = tb_row["name"] if tb_row else TEAM_FULL_NAMES.get(team_b, team_b)
            resolved_summary = summary.strip() or f"{status}: {team_a} vs {team_b} ({match_format})"

            cur = conn.execute(
                """
                INSERT INTO matches (
                    title, team_a, team_a_full, team_b, team_b_full,
                    venue, match_date, status, match_format, data_source, summary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (title, team_a, ta_full, team_b, tb_full, venue, match_date, status, match_format, data_source, resolved_summary),
            )
            mid = cur.lastrowid

            if auto_assign_squad:
                squad_players = conn.execute(
                    "SELECT id FROM players WHERE country_team IN (?, ?)", (team_a, team_b)
                ).fetchall()
                now_iso = datetime.now().isoformat(timespec="seconds")
                for p in squad_players:
                    conn.execute(
                        "INSERT OR IGNORE INTO match_squads (match_id, player_id) VALUES (?, ?)",
                        (mid, p["id"]),
                    )
                    conn.execute(
                        "INSERT OR IGNORE INTO match_performances (match_id, player_id) VALUES (?, ?)",
                        (mid, p["id"]),
                    )
                    conn.execute(
                        "INSERT OR IGNORE INTO fantasy_points_breakdown (match_id, player_id, updated_at) VALUES (?, ?, ?)",
                        (mid, p["id"], now_iso),
                    )
            return True, f"Match '{title}' created!", mid

    def update_match(
        self,
        match_id: int,
        title: str,
        team_a: str,
        team_b: str,
        venue: str,
        match_date: str,
        status: str,
        match_format: str,
        data_source: str,
        summary: str,
    ) -> Tuple[bool, str]:
        title = title.strip()
        team_a = team_a.strip().upper()
        team_b = team_b.strip().upper()
        venue = venue.strip()
        if not title or not venue or team_a == team_b:
            return False, "Valid title, venue, and two distinct teams are required."

        with self._connection_scope() as conn:
            ta_row = conn.execute("SELECT name FROM cricket_teams WHERE code = ?", (team_a,)).fetchone()
            tb_row = conn.execute("SELECT name FROM cricket_teams WHERE code = ?", (team_b,)).fetchone()
            ta_full = ta_row["name"] if ta_row else TEAM_FULL_NAMES.get(team_a, team_a)
            tb_full = tb_row["name"] if tb_row else TEAM_FULL_NAMES.get(team_b, team_b)

            conn.execute(
                """
                UPDATE matches
                SET title = ?, team_a = ?, team_a_full = ?, team_b = ?, team_b_full = ?,
                    venue = ?, match_date = ?, status = ?, match_format = ?, data_source = ?, summary = ?
                WHERE id = ?
                """,
                (title, team_a, ta_full, team_b, tb_full, venue, match_date, status, match_format, data_source, summary, match_id),
            )
            c_status = "OPEN" if status == "UPCOMING" else ("LOCKED" if status == "LIVE" else "COMPLETED")
            conn.execute("UPDATE contests SET status = ? WHERE match_id = ?", (c_status, match_id))
            self._recalculate_match_teams_conn(conn, match_id)
            return True, f"Match '{title}' updated!"

    def delete_match(self, match_id: int) -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            row = conn.execute("SELECT title FROM matches WHERE id = ?", (match_id,)).fetchone()
            if not row:
                return False, "Match not found."
            conn.execute("DELETE FROM matches WHERE id = ?", (match_id,))
            return True, f"Match '{row['title']}' deleted."

    def update_match_status(self, match_id: int, status: str, summary: str = "") -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            m = conn.execute("SELECT title FROM matches WHERE id = ?", (match_id,)).fetchone()
            if not m:
                return False, "Match not found."
            if summary:
                conn.execute("UPDATE matches SET status = ?, summary = ? WHERE id = ?", (status, summary, match_id))
            else:
                conn.execute("UPDATE matches SET status = ? WHERE id = ?", (status, match_id))
            c_status = "OPEN" if status == "UPCOMING" else ("LOCKED" if status == "LIVE" else "COMPLETED")
            conn.execute("UPDATE contests SET status = ? WHERE match_id = ?", (c_status, match_id))

            # Notify users who have teams in this match
            user_rows = conn.execute(
                "SELECT DISTINCT user_id FROM teams WHERE match_id = ?", (match_id,)
            ).fetchall()
            for ur in user_rows:
                self._add_notification_conn(
                    conn,
                    ur["user_id"],
                    "Match Status Updated",
                    f"{m['title']} is now {status}.",
                    "MATCH",
                )
            return True, f"Match status updated to {status}."

    def assign_player_to_match(self, match_id: int, player_id: int) -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            now_iso = datetime.now().isoformat(timespec="seconds")
            conn.execute(
                "INSERT OR IGNORE INTO match_squads (match_id, player_id) VALUES (?, ?)",
                (match_id, player_id),
            )
            conn.execute(
                "INSERT OR IGNORE INTO match_performances (match_id, player_id) VALUES (?, ?)",
                (match_id, player_id),
            )
            conn.execute(
                "INSERT OR IGNORE INTO fantasy_points_breakdown (match_id, player_id, updated_at) VALUES (?, ?, ?)",
                (match_id, player_id, now_iso),
            )
            return True, "Player assigned to match squad."

    def remove_player_from_match(self, match_id: int, player_id: int) -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            conn.execute(
                "DELETE FROM match_squads WHERE match_id = ? AND player_id = ?",
                (match_id, player_id),
            )
            return True, "Player removed from match squad."

    def get_match_squad(self, match_id: int) -> List[Dict]:
        """Return all players in a match squad joined with match performance stats."""
        with self._connection_scope() as conn:
            rows = conn.execute(
                """
                SELECT p.*,
                       COALESCE(mp.runs, 0) AS runs,
                       COALESCE(mp.balls_faced, 0) AS balls_faced,
                       COALESCE(mp.fours, 0) AS fours,
                       COALESCE(mp.sixes, 0) AS sixes,
                       COALESCE(mp.is_out, 0) AS is_out,
                       COALESCE(mp.balls_bowled, 0) AS balls_bowled,
                       COALESCE(mp.maidens, 0) AS maidens,
                       COALESCE(mp.runs_conceded, 0) AS runs_conceded,
                       COALESCE(mp.wickets, 0) AS wickets,
                       COALESCE(mp.bowled_lbw, 0) AS bowled_lbw,
                       COALESCE(mp.catches, 0) AS catches,
                       COALESCE(mp.run_outs, 0) AS run_outs,
                       COALESCE(mp.stumpings, 0) AS stumpings,
                       COALESCE(mp.fantasy_points, 0.0) AS fantasy_points
                FROM match_squads ms
                JOIN players p ON p.id = ms.player_id
                LEFT JOIN match_performances mp
                    ON mp.match_id = ms.match_id AND mp.player_id = ms.player_id
                WHERE ms.match_id = ?
                ORDER BY CASE p.role
                    WHEN 'WK' THEN 1
                    WHEN 'BAT' THEN 2
                    WHEN 'AR' THEN 3
                    ELSE 4
                END, p.credits DESC, p.name
                """,
                (match_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_match_performances_map(self, match_id: int) -> Dict[int, Dict]:
        with self._connection_scope() as conn:
            rows = conn.execute(
                "SELECT * FROM match_performances WHERE match_id = ?", (match_id,)
            ).fetchall()
            return {r["player_id"]: dict(r) for r in rows}

    # ------------------------------------------------------------------
    # Scoring Configuration & Live / Admin Point Recalculation
    # ------------------------------------------------------------------
    def get_scoring_config_for_format(self, match_format: str = "T20") -> Dict:
        fmt = (match_format or "T20").upper()
        with self._connection_scope() as conn:
            row = conn.execute(
                "SELECT config_json FROM scoring_rules WHERE format = ?", (fmt,)
            ).fetchone()
            custom = json.loads(row["config_json"]) if row else None
            return get_scoring_config(fmt, custom)

    def save_scoring_config_for_format(self, match_format: str, config: Dict) -> Tuple[bool, str]:
        fmt = (match_format or "T20").upper()
        if fmt not in ("T20", "ODI", "TEST"):
            return False, "Unsupported format."
        now_iso = datetime.now().isoformat(timespec="seconds")
        merged = get_scoring_config(fmt, config)
        with self._connection_scope() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO scoring_rules (format, config_json, updated_at) VALUES (?, ?, ?)",
                (fmt, json.dumps(merged), now_iso),
            )
            # Idempotently recalculate all matches of this format
            m_rows = conn.execute("SELECT id FROM matches WHERE match_format = ?", (fmt,)).fetchall()
            for mr in m_rows:
                self._recalculate_match_teams_conn(conn, mr["id"])
        return True, f"Scoring rules for {fmt} saved and all {fmt} match points recalculated!"

    def update_player_match_stats(
        self, match_id: int, player_id: int, stats: Dict
    ) -> Tuple[bool, str]:
        """Set exact stats for a player in a match and recalculate points idempotently."""
        with self._connection_scope() as conn:
            match = conn.execute(
                "SELECT id, title, match_format FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            if not match:
                return False, "Match not found."
            fmt = match["match_format"]
            cfg_row = conn.execute(
                "SELECT config_json FROM scoring_rules WHERE format = ?", (fmt,)
            ).fetchone()
            cfg = json.loads(cfg_row["config_json"]) if cfg_row else None

            bd = calculate_player_breakdown(stats, match_format=fmt, config=cfg)
            now_iso = datetime.now().isoformat(timespec="seconds")
            conn.execute(
                """
                INSERT OR REPLACE INTO match_performances (
                    match_id, player_id, runs, balls_faced, fours, sixes, is_out,
                    balls_bowled, maidens, runs_conceded, wickets, bowled_lbw,
                    catches, run_outs, stumpings, fantasy_points
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    match_id, player_id,
                    int(stats.get("runs", 0)), int(stats.get("balls_faced", 0)),
                    int(stats.get("fours", 0)), int(stats.get("sixes", 0)),
                    int(bool(stats.get("is_out", 0))),
                    int(stats.get("balls_bowled", 0)), int(stats.get("maidens", 0)),
                    int(stats.get("runs_conceded", 0)), int(stats.get("wickets", 0)),
                    int(stats.get("bowled_lbw", 0)),
                    int(stats.get("catches", 0)), int(stats.get("run_outs", 0)),
                    int(stats.get("stumpings", 0)), bd["base_points"],
                ),
            )
            conn.execute(
                """
                INSERT OR REPLACE INTO fantasy_points_breakdown (
                    match_id, player_id, batting_points, bowling_points, fielding_points, total_points, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    match_id, player_id,
                    bd["batting_points"], bd["bowling_points"], bd["fielding_points"],
                    bd["base_points"], now_iso,
                ),
            )
            self._recalculate_match_teams_conn(conn, match_id)
            return True, f"Updated stats & recalculated points ({bd['base_points']:.1f} base pts)."

    def recalculate_match_points(self, match_id: int) -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            self._recalculate_match_teams_conn(conn, match_id)
            return True, "All player and team fantasy points recalculated cleanly."

    def simulate_live_match_over(self, match_id: int) -> Tuple[bool, str]:
        """Simulate one live over update on a LIVE match and recalculate all fantasy points."""
        with self._connection_scope() as conn:
            match = conn.execute(
                "SELECT * FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            if not match or match["status"] != "LIVE":
                return False, "Live simulation is only available for LIVE matches."

            perfs = conn.execute(
                """
                SELECT mp.*, p.role, p.name
                FROM match_performances mp
                JOIN players p ON p.id = mp.player_id
                WHERE mp.match_id = ?
                """,
                (match_id,),
            ).fetchall()
            if not perfs:
                return False, "No squad performances found."

            rng = random.Random()
            batters = [r for r in perfs if r["role"] in ("BAT", "WK", "AR")]
            bowlers = [r for r in perfs if r["role"] in ("BOWL", "AR")]
            batter = rng.choice(batters)
            bowler = rng.choice(bowlers)
            fielder = rng.choice(perfs)

            runs_added = rng.choice([4, 6, 8, 10, 12])
            fours_added = 1 if runs_added >= 4 and rng.random() < 0.7 else 0
            sixes_added = 1 if runs_added >= 8 and rng.random() < 0.6 else 0
            wicket_added = 1 if rng.random() < 0.4 else 0
            catch_added = 1 if wicket_added else 0

            fmt = match["match_format"]
            cfg_row = conn.execute("SELECT config_json FROM scoring_rules WHERE format = ?", (fmt,)).fetchone()
            cfg = json.loads(cfg_row["config_json"]) if cfg_row else None
            now_iso = datetime.now().isoformat(timespec="seconds")

            b_perf = dict(batter)
            b_perf.update(
                runs=batter["runs"] + runs_added,
                balls_faced=batter["balls_faced"] + 6,
                fours=batter["fours"] + fours_added,
                sixes=batter["sixes"] + sixes_added,
            )
            b_bd = calculate_player_breakdown(b_perf, match_format=fmt, config=cfg)
            conn.execute(
                """
                UPDATE match_performances
                SET runs = ?, balls_faced = ?, fours = ?, sixes = ?, fantasy_points = ?
                WHERE match_id = ? AND player_id = ?
                """,
                (b_perf["runs"], b_perf["balls_faced"], b_perf["fours"], b_perf["sixes"], b_bd["base_points"], match_id, batter["player_id"]),
            )
            conn.execute(
                "INSERT OR REPLACE INTO fantasy_points_breakdown VALUES (?, ?, ?, ?, ?, ?, ?)",
                (match_id, batter["player_id"], b_bd["batting_points"], b_bd["bowling_points"], b_bd["fielding_points"], b_bd["base_points"], now_iso),
            )

            bw_perf = dict(bowler)
            bw_perf.update(
                balls_bowled=bowler["balls_bowled"] + 6,
                runs_conceded=bowler["runs_conceded"] + runs_added,
                wickets=bowler["wickets"] + wicket_added,
            )
            bw_bd = calculate_player_breakdown(bw_perf, match_format=fmt, config=cfg)
            conn.execute(
                """
                UPDATE match_performances
                SET balls_bowled = ?, runs_conceded = ?, wickets = ?, fantasy_points = ?
                WHERE match_id = ? AND player_id = ?
                """,
                (bw_perf["balls_bowled"], bw_perf["runs_conceded"], bw_perf["wickets"], bw_bd["base_points"], match_id, bowler["player_id"]),
            )
            conn.execute(
                "INSERT OR REPLACE INTO fantasy_points_breakdown VALUES (?, ?, ?, ?, ?, ?, ?)",
                (match_id, bowler["player_id"], bw_bd["batting_points"], bw_bd["bowling_points"], bw_bd["fielding_points"], bw_bd["base_points"], now_iso),
            )

            if catch_added:
                f_row = conn.execute(
                    "SELECT * FROM match_performances WHERE match_id = ? AND player_id = ?",
                    (match_id, fielder["player_id"]),
                ).fetchone()
                f_perf = dict(f_row)
                f_perf["catches"] = f_row["catches"] + 1
                f_bd = calculate_player_breakdown(f_perf, match_format=fmt, config=cfg)
                conn.execute(
                    "UPDATE match_performances SET catches = ?, fantasy_points = ? WHERE match_id = ? AND player_id = ?",
                    (f_perf["catches"], f_bd["base_points"], match_id, fielder["player_id"]),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO fantasy_points_breakdown VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (match_id, fielder["player_id"], f_bd["batting_points"], f_bd["bowling_points"], f_bd["fielding_points"], f_bd["base_points"], now_iso),
                )

            self._recalculate_match_teams_conn(conn, match_id)

            total_runs = conn.execute(
                "SELECT COALESCE(SUM(runs), 0) FROM match_performances WHERE match_id = ?", (match_id,)
            ).fetchone()[0]
            total_wkts = conn.execute(
                "SELECT COALESCE(SUM(wickets), 0) FROM match_performances WHERE match_id = ?", (match_id,)
            ).fetchone()[0]
            conn.execute(
                "UPDATE matches SET summary = ? WHERE id = ?",
                (
                    f"SIMULATED LIVE: {match['team_a']} vs {match['team_b']} — {total_runs} Total Runs, {total_wkts} Wkts",
                    match_id,
                ),
            )

            event_msg = (
                f"{batter['name']} scored +{runs_added} runs"
                + (f" | {bowler['name']} took a wicket!" if wicket_added else "")
            )
            return True, event_msg

    def _recalculate_match_teams_conn(
        self, conn: sqlite3.Connection, match_id: int
    ) -> None:
        """Recompute all player base points and team total_points for match_id."""
        m_row = conn.execute("SELECT match_format FROM matches WHERE id = ?", (match_id,)).fetchone()
        fmt = m_row["match_format"] if m_row else "T20"
        cfg_row = conn.execute("SELECT config_json FROM scoring_rules WHERE format = ?", (fmt,)).fetchone()
        cfg = json.loads(cfg_row["config_json"]) if cfg_row else None
        now_iso = datetime.now().isoformat(timespec="seconds")

        perf_rows = conn.execute(
            "SELECT * FROM match_performances WHERE match_id = ?", (match_id,)
        ).fetchall()
        perf_map: Dict[int, Dict] = {}
        for r in perf_rows:
            pd = dict(r)
            bd = calculate_player_breakdown(pd, match_format=fmt, config=cfg)
            pd["fantasy_points"] = bd["base_points"]
            perf_map[r["player_id"]] = pd
            conn.execute(
                "UPDATE match_performances SET fantasy_points = ? WHERE match_id = ? AND player_id = ?",
                (bd["base_points"], match_id, r["player_id"]),
            )
            conn.execute(
                "INSERT OR REPLACE INTO fantasy_points_breakdown VALUES (?, ?, ?, ?, ?, ?, ?)",
                (match_id, r["player_id"], bd["batting_points"], bd["bowling_points"], bd["fielding_points"], bd["base_points"], now_iso),
            )

        teams = conn.execute(
            "SELECT id, captain_id, vice_captain_id FROM teams WHERE match_id = ?",
            (match_id,),
        ).fetchall()
        for t in teams:
            pids = [
                r["player_id"]
                for r in conn.execute(
                    "SELECT player_id FROM team_players WHERE team_id = ?", (t["id"],)
                ).fetchall()
            ]
            _, total_pts = calculate_team_points(
                pids, t["captain_id"], t["vice_captain_id"], perf_map, match_format=fmt, config=cfg
            )
            conn.execute(
                "UPDATE teams SET total_points = ? WHERE id = ?", (total_pts, t["id"])
            )

    # ------------------------------------------------------------------
    # Team CRUD Methods
    # ------------------------------------------------------------------
    def _validate_team_payload(
        self,
        conn: sqlite3.Connection,
        match_id: int,
        player_ids: List[int],
        captain_id: int,
        vice_captain_id: int,
    ) -> Tuple[bool, str]:
        """Server-side validation of all 11-player, credit, role, real-team, and C/VC rules."""
        if len(player_ids) != 11 or len(set(player_ids)) != 11:
            return False, "Team must contain exactly 11 unique players."
        if captain_id not in player_ids or vice_captain_id not in player_ids:
            return False, "Captain and Vice-Captain must be part of the 11 selected players."
        if captain_id == vice_captain_id:
            return False, "Captain and Vice-Captain must be two different players."

        placeholders = ",".join("?" for _ in player_ids)
        rows = conn.execute(
            f"SELECT id, role, country_team, credits FROM players WHERE id IN ({placeholders})",
            player_ids,
        ).fetchall()
        if len(rows) != 11:
            return False, "One or more selected players do not exist."

        total_cr = round(sum(float(r["credits"]) for r in rows), 1)
        if total_cr > 100.0 + 1e-6:
            return False, f"Total credits ({total_cr:.1f}) exceed 100.0 limit."

        role_counts = {"WK": 0, "BAT": 0, "AR": 0, "BOWL": 0}
        team_counts: Dict[str, int] = {}
        for r in rows:
            role_counts[r["role"]] = role_counts.get(r["role"], 0) + 1
            team_counts[r["country_team"]] = team_counts.get(r["country_team"], 0) + 1

        if role_counts["WK"] < 1 or role_counts["BAT"] < 3 or role_counts["AR"] < 1 or role_counts["BOWL"] < 3:
            return False, "Role minimums not met (min 1 WK, 3 BAT, 1 AR, 3 BOWL)."
        if any(cnt > 7 for cnt in team_counts.values()):
            return False, "Maximum 7 players allowed from one real cricket team."
        return True, ""

    def create_team(
        self,
        user_id: int,
        match_id: int,
        name: str,
        player_ids: List[int],
        captain_id: int,
        vice_captain_id: int,
        total_credits: float,
    ) -> Tuple[bool, str, Optional[int]]:
        """Persist a new 11-player team with Captain and Vice-Captain."""
        name = name.strip()
        if not name:
            return False, "Team name cannot be empty.", None

        with self._connection_scope() as conn:
            match = conn.execute(
                "SELECT status, match_format FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            if not match:
                return False, "Selected match not found.", None
            if match["status"] != "UPCOMING":
                return False, "Cannot create a team after the match has started.", None

            ok_v, msg_v = self._validate_team_payload(conn, match_id, player_ids, captain_id, vice_captain_id)
            if not ok_v:
                return False, msg_v, None

            now_iso = datetime.now().isoformat(timespec="seconds")
            perf_rows = conn.execute(
                "SELECT * FROM match_performances WHERE match_id = ?", (match_id,)
            ).fetchall()
            perf_map = {r["player_id"]: dict(r) for r in perf_rows}
            _, total_pts = calculate_team_points(
                player_ids, captain_id, vice_captain_id, perf_map, match_format=match["match_format"]
            )

            cur = conn.execute(
                """
                INSERT INTO teams (
                    user_id, match_id, name, captain_id, vice_captain_id,
                    total_credits, total_points, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id, match_id, name, captain_id, vice_captain_id,
                    round(total_credits, 1), total_pts, now_iso, now_iso,
                ),
            )
            team_id = cur.lastrowid
            conn.executemany(
                "INSERT INTO team_players (team_id, player_id) VALUES (?, ?)",
                [(team_id, pid) for pid in player_ids],
            )
            conn.execute(
                "INSERT INTO captain_selections (team_id, captain_id, vice_captain_id, updated_at) VALUES (?, ?, ?, ?)",
                (team_id, captain_id, vice_captain_id, now_iso),
            )
            self._add_notification_conn(
                conn, user_id, "Team Created", f"Fantasy team '{name}' was created successfully.", "TEAM"
            )
            return True, f"Team '{name}' saved successfully!", team_id

    def update_team(
        self,
        team_id: int,
        name: str,
        player_ids: List[int],
        captain_id: int,
        vice_captain_id: int,
        total_credits: float,
    ) -> Tuple[bool, str]:
        """Update an existing team if its match has not started."""
        name = name.strip()
        if not name:
            return False, "Team name cannot be empty."

        with self._connection_scope() as conn:
            row = conn.execute(
                """
                SELECT t.user_id, t.match_id, m.status
                FROM teams t
                JOIN matches m ON m.id = t.match_id
                WHERE t.id = ?
                """,
                (team_id,),
            ).fetchone()
            if not row:
                return False, "Team not found."
            if row["status"] != "UPCOMING":
                return False, "Cannot edit team after the match has started."

            ok_v, msg_v = self._validate_team_payload(conn, row["match_id"], player_ids, captain_id, vice_captain_id)
            if not ok_v:
                return False, msg_v

            now_iso = datetime.now().isoformat(timespec="seconds")
            conn.execute(
                """
                UPDATE teams
                SET name = ?, captain_id = ?, vice_captain_id = ?,
                    total_credits = ?, updated_at = ?
                WHERE id = ?
                """,
                (name, captain_id, vice_captain_id, round(total_credits, 1), now_iso, team_id),
            )
            conn.execute("DELETE FROM team_players WHERE team_id = ?", (team_id,))
            conn.executemany(
                "INSERT INTO team_players (team_id, player_id) VALUES (?, ?)",
                [(team_id, pid) for pid in player_ids],
            )
            conn.execute(
                "INSERT OR REPLACE INTO captain_selections (team_id, captain_id, vice_captain_id, updated_at) VALUES (?, ?, ?, ?)",
                (team_id, captain_id, vice_captain_id, now_iso),
            )
            self._add_notification_conn(
                conn, row["user_id"], "Team Updated", f"Fantasy team '{name}' was updated.", "TEAM"
            )
            return True, f"Team '{name}' updated successfully!"

    def rename_team(self, team_id: int, new_name: str) -> Tuple[bool, str]:
        """Rename a fantasy team (enforces match-start editing restriction)."""
        new_name = new_name.strip()
        if not new_name:
            return False, "Team name cannot be empty."
        with self._connection_scope() as conn:
            row = conn.execute(
                """
                SELECT t.user_id, t.name, m.status
                FROM teams t
                JOIN matches m ON m.id = t.match_id
                WHERE t.id = ?
                """,
                (team_id,),
            ).fetchone()
            if not row:
                return False, "Team not found."
            if row["status"] != "UPCOMING":
                return False, "Cannot rename team after the match has started."
            now_iso = datetime.now().isoformat(timespec="seconds")
            conn.execute(
                "UPDATE teams SET name = ?, updated_at = ? WHERE id = ?",
                (new_name, now_iso, team_id),
            )
            self._add_notification_conn(
                conn, row["user_id"], "Team Renamed", f"Team '{row['name']}' renamed to '{new_name}'.", "TEAM"
            )
            return True, f"Team renamed to '{new_name}'!"

    def delete_team(self, team_id: int) -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            row = conn.execute("SELECT name, user_id FROM teams WHERE id = ?", (team_id,)).fetchone()
            if not row:
                return False, "Team not found."
            conn.execute("DELETE FROM teams WHERE id = ?", (team_id,))
            return True, f"Team '{row['name']}' deleted."

    def get_user_teams(
        self, user_id: int, match_id: Optional[int] = None
    ) -> List[Dict]:
        with self._connection_scope() as conn:
            query = """
                SELECT t.*,
                       m.title AS match_title,
                       m.team_a, m.team_b, m.status AS match_status, m.match_date, m.match_format,
                       cap.name AS captain_name,
                       vc.name AS vice_captain_name
                FROM teams t
                JOIN matches m ON m.id = t.match_id
                JOIN players cap ON cap.id = t.captain_id
                JOIN players vc ON vc.id = t.vice_captain_id
                WHERE t.user_id = ?
            """
            params: List = [user_id]
            if match_id is not None:
                query += " AND t.match_id = ?"
                params.append(match_id)
            query += " ORDER BY t.id DESC"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def get_team_details(self, team_id: int) -> Optional[Dict]:
        with self._connection_scope() as conn:
            team_row = conn.execute(
                """
                SELECT t.*,
                       m.title AS match_title,
                       m.team_a, m.team_b, m.status AS match_status, m.match_date, m.match_format,
                       u.username,
                       cap.name AS captain_name,
                       vc.name AS vice_captain_name
                FROM teams t
                JOIN matches m ON m.id = t.match_id
                JOIN users u ON u.id = t.user_id
                JOIN players cap ON cap.id = t.captain_id
                JOIN players vc ON vc.id = t.vice_captain_id
                WHERE t.id = ?
                """,
                (team_id,),
            ).fetchone()
            if not team_row:
                return None

            players = conn.execute(
                """
                SELECT p.*,
                       COALESCE(mp.fantasy_points, 0.0) AS base_points,
                       COALESCE(fpb.batting_points, 0.0) AS batting_points,
                       COALESCE(fpb.bowling_points, 0.0) AS bowling_points,
                       COALESCE(fpb.fielding_points, 0.0) AS fielding_points
                FROM team_players tp
                JOIN players p ON p.id = tp.player_id
                LEFT JOIN match_performances mp
                    ON mp.match_id = ? AND mp.player_id = p.id
                LEFT JOIN fantasy_points_breakdown fpb
                    ON fpb.match_id = ? AND fpb.player_id = p.id
                WHERE tp.team_id = ?
                ORDER BY CASE p.role
                    WHEN 'WK' THEN 1
                    WHEN 'BAT' THEN 2
                    WHEN 'AR' THEN 3
                    ELSE 4
                END, p.credits DESC, p.name
                """,
                (team_row["match_id"], team_row["match_id"], team_id),
            ).fetchall()

            result = dict(team_row)
            enriched_players = []
            for p in players:
                pd = dict(p)
                pd["is_captain"] = pd["id"] == team_row["captain_id"]
                pd["is_vice_captain"] = pd["id"] == team_row["vice_captain_id"]
                mult = 2.0 if pd["is_captain"] else (1.5 if pd["is_vice_captain"] else 1.0)
                pd["final_points"] = round(pd["base_points"] * mult, 1)
                enriched_players.append(pd)
            result["players"] = enriched_players
            return result

    # ------------------------------------------------------------------
    # Contests & Leaderboard Methods
    # ------------------------------------------------------------------
    def get_contests(
        self, match_id: Optional[int] = None, user_id: Optional[int] = None
    ) -> List[Dict]:
        with self._connection_scope() as conn:
            query = """
                SELECT c.*,
                       m.title AS match_title,
                       m.team_a, m.team_b, m.status AS match_status, m.match_format,
                       (SELECT COUNT(*) FROM contest_entries ce WHERE ce.contest_id = c.id) AS participants_count
                FROM contests c
                JOIN matches m ON m.id = c.match_id
            """
            params: List = []
            if match_id is not None:
                query += " WHERE c.match_id = ?"
                params.append(match_id)
            query += " ORDER BY CASE m.status WHEN 'UPCOMING' THEN 1 WHEN 'LIVE' THEN 2 ELSE 3 END, c.match_id, c.id"

            rows = conn.execute(query, params).fetchall()
            contests: List[Dict] = []
            for r in rows:
                item = dict(r)
                item["already_joined"] = False
                item["joined_team_name"] = ""
                if user_id is not None:
                    entry = conn.execute(
                        """
                        SELECT t.name AS team_name
                        FROM contest_entries ce
                        JOIN teams t ON t.id = ce.team_id
                        WHERE ce.contest_id = ? AND ce.user_id = ?
                        """,
                        (r["id"], user_id),
                    ).fetchone()
                    if entry:
                        item["already_joined"] = True
                        item["joined_team_name"] = entry["team_name"]
                contests.append(item)
            return contests

    def get_contest_details(self, contest_id: int) -> Optional[Dict]:
        """Return contest metadata plus full list of participants and their team scores."""
        with self._connection_scope() as conn:
            row = conn.execute(
                """
                SELECT c.*, m.title AS match_title, m.team_a, m.team_b, m.status AS match_status,
                       m.venue, m.match_date, m.match_format
                FROM contests c
                JOIN matches m ON m.id = c.match_id
                WHERE c.id = ?
                """,
                (contest_id,),
            ).fetchone()
            if not row:
                return None
            participants = conn.execute(
                """
                SELECT ce.joined_at, u.id AS user_id, u.username, u.display_name,
                       t.id AS team_id, t.name AS team_name, t.total_points
                FROM contest_entries ce
                JOIN users u ON u.id = ce.user_id
                JOIN teams t ON t.id = ce.team_id
                WHERE ce.contest_id = ?
                ORDER BY t.total_points DESC, ce.id ASC
                """,
                (contest_id,),
            ).fetchall()
            info = dict(row)
            info["participants"] = [dict(p) for p in participants]
            info["participants_count"] = len(participants)
            return info

    def create_contest(
        self,
        match_id: int,
        name: str,
        entry_credits: int,
        prize_points: int,
        max_spots: int,
        description: str = "",
        contest_type: str = "Virtual League",
    ) -> Tuple[bool, str]:
        name = name.strip()
        if not name or max_spots < 2:
            return False, "Contest name and max spots (>=2) are required."
        with self._connection_scope() as conn:
            m = conn.execute("SELECT status FROM matches WHERE id = ?", (match_id,)).fetchone()
            if not m:
                return False, "Match not found."
            c_status = "OPEN" if m["status"] == "UPCOMING" else ("LOCKED" if m["status"] == "LIVE" else "COMPLETED")
            conn.execute(
                """
                INSERT INTO contests (match_id, name, entry_credits, prize_points, max_spots, contest_type, status, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (match_id, name, max(0, int(entry_credits)), max(0, int(prize_points)), int(max_spots), contest_type, c_status, description.strip()),
            )
            return True, f"Contest '{name}' created!"

    def update_contest(
        self, contest_id: int, name: str, entry_credits: int, prize_points: int, max_spots: int, description: str
    ) -> Tuple[bool, str]:
        name = name.strip()
        if not name or max_spots < 2:
            return False, "Contest name and max spots (>=2) are required."
        with self._connection_scope() as conn:
            conn.execute(
                """
                UPDATE contests
                SET name = ?, entry_credits = ?, prize_points = ?, max_spots = ?, description = ?
                WHERE id = ?
                """,
                (name, max(0, int(entry_credits)), max(0, int(prize_points)), int(max_spots), description.strip(), contest_id),
            )
            return True, f"Contest '{name}' updated!"

    def delete_contest(self, contest_id: int) -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            row = conn.execute("SELECT name FROM contests WHERE id = ?", (contest_id,)).fetchone()
            if not row:
                return False, "Contest not found."
            conn.execute("DELETE FROM contests WHERE id = ?", (contest_id,))
            return True, f"Contest '{row['name']}' deleted."

    def get_user_contests(self, user_id: int) -> List[Dict]:
        with self._connection_scope() as conn:
            rows = conn.execute(
                """
                SELECT c.*,
                       m.title AS match_title, m.team_a, m.team_b, m.status AS match_status,
                       t.id AS team_id, t.name AS team_name, t.total_points,
                       ce.joined_at,
                       (SELECT COUNT(*) FROM contest_entries ce2 WHERE ce2.contest_id = c.id) AS participants_count
                FROM contest_entries ce
                JOIN contests c ON c.id = ce.contest_id
                JOIN matches m ON m.id = c.match_id
                JOIN teams t ON t.id = ce.team_id
                WHERE ce.user_id = ?
                ORDER BY ce.id DESC
                """,
                (user_id,),
            ).fetchall()

            results = []
            for r in rows:
                item = dict(r)
                rank = conn.execute(
                    """
                    SELECT COUNT(*) + 1
                    FROM contest_entries ce_other
                    JOIN teams t_other ON t_other.id = ce_other.team_id
                    WHERE ce_other.contest_id = ? AND t_other.total_points > ?
                    """,
                    (r["id"], r["total_points"]),
                ).fetchone()[0]
                item["current_rank"] = rank
                results.append(item)
            return results

    def join_contest(
        self, contest_id: int, user_id: int, team_id: int
    ) -> Tuple[bool, str]:
        """Register a user and their team into a contest using virtual credits."""
        with self._connection_scope() as conn:
            contest = conn.execute(
                """
                SELECT c.*, m.status AS match_status
                FROM contests c
                JOIN matches m ON m.id = c.match_id
                WHERE c.id = ?
                """,
                (contest_id,),
            ).fetchone()
            if not contest:
                return False, "Contest not found."

            if contest["match_status"] != "UPCOMING":
                return False, "Contest registration is closed because the match has already started."

            existing = conn.execute(
                "SELECT 1 FROM contest_entries WHERE contest_id = ? AND user_id = ?",
                (contest_id, user_id),
            ).fetchone()
            if existing:
                return False, "You have already joined this contest."

            current_count = conn.execute(
                "SELECT COUNT(*) FROM contest_entries WHERE contest_id = ?",
                (contest_id,),
            ).fetchone()[0]
            if current_count >= contest["max_spots"]:
                return False, "This contest is already full."

            team = conn.execute(
                "SELECT * FROM teams WHERE id = ? AND user_id = ? AND match_id = ?",
                (team_id, user_id, contest["match_id"]),
            ).fetchone()
            if not team:
                return False, "Selected team does not belong to this match."

            user = conn.execute(
                "SELECT virtual_credits FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if user["virtual_credits"] < contest["entry_credits"]:
                return (
                    False,
                    f"Insufficient virtual credits! Need {contest['entry_credits']} credits, "
                    f"you have {user['virtual_credits']}.",
                )

            now_iso = datetime.now().isoformat(timespec="seconds")
            conn.execute(
                "UPDATE users SET virtual_credits = virtual_credits - ? WHERE id = ?",
                (contest["entry_credits"], user_id),
            )
            conn.execute(
                """
                INSERT INTO contest_entries (contest_id, user_id, team_id, joined_at)
                VALUES (?, ?, ?, ?)
                """,
                (contest_id, user_id, team_id, now_iso),
            )
            self._add_notification_conn(
                conn,
                user_id,
                "Contest Joined",
                f"Joined '{contest['name']}' with team '{team['name']}'.",
                "CONTEST",
            )
            return True, f"Successfully joined '{contest['name']}' with team '{team['name']}'!"

    def get_leaderboard(
        self,
        match_id: Optional[int] = None,
        current_user_id: int = 1,
        contest_id: Optional[int] = None,
    ) -> List[Dict]:
        """
        Return ranked participants sorted by total fantasy points descending.
        Supports Global, Match-wise, and Contest-wise scopes.
        """
        with self._connection_scope() as conn:
            if contest_id is not None:
                rows = conn.execute(
                    """
                    SELECT u.id AS user_id,
                           u.username,
                           u.display_name,
                           t.id AS team_id,
                           t.name AS team_name,
                           m.title AS match_title,
                           m.team_a || ' vs ' || m.team_b AS match_teams,
                           m.status AS match_status,
                           t.total_points AS points
                    FROM contest_entries ce
                    JOIN teams t ON t.id = ce.team_id
                    JOIN users u ON u.id = ce.user_id
                    JOIN matches m ON m.id = t.match_id
                    WHERE ce.contest_id = ?
                    ORDER BY t.total_points DESC, t.id ASC
                    """,
                    (contest_id,),
                ).fetchall()
            elif match_id is not None:
                rows = conn.execute(
                    """
                    SELECT u.id AS user_id,
                           u.username,
                           u.display_name,
                           t.id AS team_id,
                           t.name AS team_name,
                           m.title AS match_title,
                           m.team_a || ' vs ' || m.team_b AS match_teams,
                           m.status AS match_status,
                           t.total_points AS points
                    FROM teams t
                    JOIN users u ON u.id = t.user_id
                    JOIN matches m ON m.id = t.match_id
                    WHERE t.match_id = ?
                    ORDER BY t.total_points DESC, t.id ASC
                    """,
                    (match_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT u.id AS user_id,
                           u.username,
                           u.display_name,
                           COALESCE((
                               SELECT t2.name FROM teams t2
                               WHERE t2.user_id = u.id
                               ORDER BY t2.total_points DESC LIMIT 1
                           ), 'No Team Yet') AS team_name,
                           COALESCE((
                               SELECT m2.title FROM teams t2
                               JOIN matches m2 ON m2.id = t2.match_id
                               WHERE t2.user_id = u.id
                               ORDER BY t2.total_points DESC LIMIT 1
                           ), 'All Matches') AS match_title,
                           COUNT(t.id) AS teams_count,
                           COALESCE(ROUND(SUM(t.total_points), 1), 0.0) AS points
                    FROM users u
                    LEFT JOIN teams t ON t.user_id = u.id
                    WHERE u.role != 'admin'
                    GROUP BY u.id
                    ORDER BY points DESC, u.id ASC
                    """
                ).fetchall()

            ranked: List[Dict] = []
            for idx, row in enumerate(rows, start=1):
                entry = dict(row)
                entry["rank"] = idx
                entry["is_current_user"] = entry["user_id"] == current_user_id
                ranked.append(entry)
            return ranked

    # ------------------------------------------------------------------
    # Admin Analytics, User Management & Database Management
    # ------------------------------------------------------------------
    def get_admin_analytics(self) -> Dict:
        with self._connection_scope() as conn:
            return {
                "total_users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "total_matches": conn.execute("SELECT COUNT(*) FROM matches").fetchone()[0],
                "total_players": conn.execute("SELECT COUNT(*) FROM players").fetchone()[0],
                "total_teams": conn.execute("SELECT COUNT(*) FROM teams").fetchone()[0],
                "total_contests": conn.execute("SELECT COUNT(*) FROM contests").fetchone()[0],
                "total_entries": conn.execute("SELECT COUNT(*) FROM contest_entries").fetchone()[0],
                "recent_logs": [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM activity_logs ORDER BY id DESC LIMIT 40"
                    ).fetchall()
                ],
            }

    def get_all_users(self) -> List[Dict]:
        with self._connection_scope() as conn:
            return [
                dict(r)
                for r in conn.execute(
                    "SELECT id, username, full_name, display_name, email, role, status, favorite_team, virtual_credits, created_at FROM users ORDER BY id"
                ).fetchall()
            ]

    def admin_add_user(
        self,
        full_name: str,
        username: str,
        email: str,
        password: str,
        role: str = "user",
        status: str = "ACTIVE",
        virtual_credits: int = 500,
    ) -> Tuple[bool, str]:
        full_name = full_name.strip()
        username = username.strip()
        email = email.strip().lower()
        if not full_name or len(username) < 3 or "@" not in email or len(password) < 6:
            return False, "Valid name, username (>=3), email, and password (>=6) required."
        if role not in ("user", "admin") or status not in ("ACTIVE", "SUSPENDED"):
            return False, "Invalid role or status."
        now_iso = datetime.now().isoformat(timespec="seconds")
        try:
            with self._connection_scope() as conn:
                conn.execute(
                    """
                    INSERT INTO users (
                        username, full_name, display_name, email, password_hash, role, status,
                        security_answer_hash, virtual_credits, is_current, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                    """,
                    (
                        username, full_name, full_name, email, hash_password(password),
                        role, status, hash_password("cricket"), int(virtual_credits), now_iso,
                    ),
                )
            return True, f"User '{username}' created."
        except sqlite3.IntegrityError:
            return False, f"Username '{username}' already exists."

    def admin_update_user(
        self,
        user_id: int,
        full_name: str,
        username: str,
        email: str,
        role: str,
        status: str,
        virtual_credits: int,
    ) -> Tuple[bool, str]:
        if not full_name.strip() or not username.strip():
            return False, "Name and username are required."
        try:
            with self._connection_scope() as conn:
                conn.execute(
                    """
                    UPDATE users
                    SET full_name = ?, display_name = ?, username = ?, email = ?,
                        role = ?, status = ?, virtual_credits = ?
                    WHERE id = ?
                    """,
                    (full_name.strip(), full_name.strip(), username.strip(), email.strip().lower(), role, status, int(virtual_credits), user_id),
                )
            return True, f"User '{username}' updated."
        except sqlite3.IntegrityError:
            return False, f"Username '{username}' already exists."

    def admin_delete_user(self, user_id: int, acting_admin_id: int) -> Tuple[bool, str]:
        if user_id == acting_admin_id:
            return False, "You cannot delete the currently signed-in admin account."
        with self._connection_scope() as conn:
            row = conn.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
            if not row:
                return False, "User not found."
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            return True, f"User '{row['username']}' deleted."

    def get_database_overview(self) -> Dict:
        """Return database file path, size, integrity status, and per-table row counts."""
        with self._connection_scope() as conn:
            tables = [
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
                ).fetchall()
            ]
            counts = {}
            for tbl in tables:
                counts[tbl] = conn.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0]
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        size_bytes = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
        return {
            "db_path": self.db_path,
            "size_kb": round(size_bytes / 1024.0, 1),
            "integrity": integrity,
            "table_counts": counts,
        }

    def backup_database(self, dest_path: str) -> Tuple[bool, str]:
        try:
            with self._connection_scope() as src:
                dst = sqlite3.connect(dest_path)
                try:
                    src.backup(dst)
                finally:
                    dst.close()
            return True, f"Database backed up to {dest_path}"
        except Exception as exc:
            return False, f"Backup failed: {exc}"

    def export_table_csv(self, table_name: str, dest_path: str) -> Tuple[bool, str]:
        with self._connection_scope() as conn:
            valid = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if table_name not in valid:
                return False, f"Invalid table '{table_name}'."
            cur = conn.execute(f'SELECT * FROM "{table_name}"')
            headers = [d[0] for d in cur.description]
            rows = cur.fetchall()
            with open(dest_path, "w", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh)
                writer.writerow(headers)
                for r in rows:
                    writer.writerow([r[h] for h in headers])
            return True, f"Exported {len(rows)} rows from '{table_name}' to {dest_path}"

    def reset_demo_data(self) -> None:
        """Reset database tables and re-seed fresh demo data."""
        with self._connection_scope() as conn:
            for tbl in (
                "activity_logs",
                "app_settings",
                "notifications",
                "contest_entries",
                "contests",
                "captain_selections",
                "team_players",
                "teams",
                "fantasy_points_breakdown",
                "match_performances",
                "match_squads",
                "matches",
                "players",
                "cricket_teams",
                "scoring_rules",
                "users",
            ):
                conn.execute(f"DELETE FROM {tbl}")
            self._seed_all_data(conn)
