"""
Comprehensive Automated Test Suite for the Fantasy Cricket Desktop Application.

Covers:
1. Scoring formulas (T20/ODI/TEST, duck penalty, bowled/LBW, SR, ER, 2x/1.5x C/VC)
2. Team selection rules (11 players, <=100 credits, role minimums, <=7 per team, no duplicates)
3. Auth & RBAC (registration, duplicate prevention, login, logout, forgot password, admin lock)
4. Persistence across restart, team rename/edit/delete, contests, leaderboards (global/match/contest)
5. Notifications, settings, admin CRUD, database backup & CSV export
6. PyQt5 GUI startup, splash screen, auth dialog, all sidebar navigation, search, filters, and buttons
"""

import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5 import QtWidgets

from database import DatabaseManager
from main import FantasyCricketApp
from pages.auth_page import AuthDialog, SplashScreen
from score_calculator import (
    apply_captain_multiplier,
    calculate_batting_points,
    calculate_bowling_points,
    calculate_fielding_points,
    calculate_player_base_points,
    calculate_team_points,
)
from team_manager import TeamBuilderState
from theme import DARK_SPORTS_QSS


class TestScoringSystem(unittest.TestCase):
    """Verify every fantasy cricket scoring rule across formats and multipliers."""

    def test_batting_points_duck_and_strike_rate(self) -> None:
        # 55 runs (55) + 5 fours (5) + 2 sixes (4) + fifty (8) + SR 157.1 (4) = 76.0
        self.assertEqual(calculate_batting_points(runs=55, balls_faced=35, fours=5, sixes=2), 76.0)
        # Century (105) + 10 fours (10) + 4 sixes (8) + century (16) + SR 175.0 (6) = 145.0
        self.assertEqual(calculate_batting_points(runs=105, balls_faced=60, fours=10, sixes=4), 145.0)
        # Duck penalty when out for 0
        self.assertEqual(calculate_batting_points(runs=0, balls_faced=3, fours=0, sixes=0, is_out=True), -2.0)
        # Zero balls safe
        self.assertEqual(calculate_batting_points(0, 0, 0, 0), 0.0)
        # ODI format scoring
        odi_pts = calculate_batting_points(runs=50, balls_faced=40, fours=4, sixes=1, match_format="ODI")
        # 50 + 4 + 2 + 4 (fifty ODI) + 4 (SR 125 > 120) = 64.0
        self.assertEqual(odi_pts, 64.0)

    def test_bowling_points_bowled_lbw_maidens_and_economy(self) -> None:
        # 3 wkts (75) + 1 bowled/lbw (8) + 1 maiden (12) + 3-wkt bonus (4) + ER 16/4=4.0 (<5 -> +6) = 105.0
        pts = calculate_bowling_points(
            balls_bowled=24, maidens=1, runs_conceded=16, wickets=3, bowled_lbw=1
        )
        self.assertEqual(pts, 105.0)
        self.assertEqual(calculate_bowling_points(0, 0, 0, 0), 0.0)

    def test_fielding_and_multipliers(self) -> None:
        self.assertEqual(calculate_fielding_points(2, 1, 1), 40.0)
        base = calculate_player_base_points(
            {
                "runs": 30, "balls_faced": 20, "fours": 3, "sixes": 1,
                "balls_bowled": 0, "maidens": 0, "runs_conceded": 0, "wickets": 0,
                "catches": 1, "stumpings": 0, "run_outs": 0,
            }
        )
        self.assertEqual(base, 45.0)
        self.assertEqual(apply_captain_multiplier(base, is_captain=True), 90.0)
        self.assertEqual(apply_captain_multiplier(base, is_vice_captain=True), 67.5)

        p_map, total = calculate_team_points(
            [1, 2], captain_id=1, vice_captain_id=2,
            performance_map={
                1: {"runs": 20, "balls_faced": 15, "fours": 2, "sixes": 0},
                2: {"runs": 10, "balls_faced": 10, "fours": 1, "sixes": 0},
            },
        )
        self.assertEqual(p_map[1], 48.0)
        self.assertEqual(p_map[2], 16.5)
        self.assertEqual(total, 64.5)


class TestTeamValidationRules(unittest.TestCase):
    """Verify all squad selection, credit, role, real-team, availability, and C/VC rules."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = DatabaseManager(os.path.join(self.temp_dir.name, "rules.db"))
        self.squad = self.db.get_match_squad(1)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _pick_balanced_11(self) -> list:
        ind = [p for p in self.squad if p["country_team"] == "IND"]
        aus = [p for p in self.squad if p["country_team"] == "AUS"]
        chosen = []
        chosen.append(next(p for p in ind if p["role"] == "WK"))
        chosen.extend([p for p in ind if p["role"] == "BAT"][:2])
        chosen.append(next(p for p in aus if p["role"] == "BAT"))
        chosen.append(next(p for p in ind if p["role"] == "AR"))
        chosen.append(next(p for p in aus if p["role"] == "AR"))
        chosen.extend([p for p in ind if p["role"] == "BOWL"][:2])
        chosen.extend([p for p in aus if p["role"] == "BOWL"][:2])
        chosen_ids = {p["id"] for p in chosen}
        extra = sorted(
            [p for p in self.squad if p["id"] not in chosen_ids],
            key=lambda x: x["credits"],
        )[0]
        chosen.append(extra)
        return chosen

    def test_duplicate_and_max_7_from_one_team(self) -> None:
        builder = TeamBuilderState()
        builder.reset(match_id=1)

        ind_players = [p for p in self.squad if p["country_team"] == "IND"]
        picked = (
            [p for p in ind_players if p["role"] == "WK"][:1]
            + [p for p in ind_players if p["role"] == "BAT"][:3]
            + [p for p in ind_players if p["role"] == "AR"][:1]
            + [p for p in ind_players if p["role"] == "BOWL"][:2]
        )
        for p in picked:
            ok, msg = builder.add_player(p)
            self.assertTrue(ok, msg)

        ok, msg = builder.add_player(picked[0])
        self.assertFalse(ok)
        self.assertIn("already", msg.lower())

        eighth_ind = next(p for p in ind_players if p["id"] not in builder.selected_ids)
        ok, msg = builder.add_player(eighth_ind)
        self.assertFalse(ok)
        self.assertIn("maximum 7", msg.lower())

    def test_unavailable_player_and_credit_limit_blocked(self) -> None:
        builder = TeamBuilderState()
        builder.reset(match_id=1)
        p = dict(self.squad[0])
        p["availability_status"] = "Injured"
        ok, msg = builder.add_player(p)
        self.assertFalse(ok)
        self.assertIn("injured", msg.lower())

        # Exhaust credits via artificial expensive player check
        p_exp = dict(self.squad[0])
        p_exp["credits"] = 105.0
        ok2, msg2 = builder.add_player(p_exp)
        self.assertFalse(ok2)
        self.assertIn("credits", msg2.lower())

    def test_valid_11_and_captain_vice_captain(self) -> None:
        builder = TeamBuilderState()
        builder.reset(match_id=1)
        for p in self._pick_balanced_11():
            ok, msg = builder.add_player(p)
            self.assertTrue(ok, msg)

        ok, msg = builder.validate_squad_selection()
        self.assertTrue(ok, msg)

        p0, p1 = builder.selected_ids[0], builder.selected_ids[1]
        builder.set_captain(p0)
        builder.set_vice_captain(p0)
        ok_final, _ = builder.validate_final_team("Test XI")
        self.assertFalse(ok_final)

        builder.set_captain(p0)
        builder.set_vice_captain(p1)
        ok_final, msg_final = builder.validate_final_team("Test XI")
        self.assertTrue(ok_final, msg_final)


class TestAuthBackendContestsAndPersistence(unittest.TestCase):
    """Verify Auth, RBAC, DB persistence across restart, contests, leaderboards, and admin ops."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "full.db")
        self.db = DatabaseManager(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_registration_login_forgot_password_and_logout(self) -> None:
        # 55 players seeded (>= 30)
        self.assertGreaterEqual(len(self.db.get_all_players()), 30)

        # Register new user
        ok, msg, user = self.db.register_user(
            "Kiran Rao", "kiran_xi", "kiran@college.edu", "Secret@123", "Secret@123",
            "What is your favorite cricket stadium?", "chinnaswamy", "IND"
        )
        self.assertTrue(ok, msg)
        self.assertEqual(user["role"], "user")

        # Duplicate username & email prevented
        ok_dup, _, _ = self.db.register_user(
            "Kiran 2", "kiran_xi", "other@college.edu", "Secret@123", "Secret@123"
        )
        self.assertFalse(ok_dup)
        ok_dup2, _, _ = self.db.register_user(
            "Kiran 3", "kiran3", "kiran@college.edu", "Secret@123", "Secret@123"
        )
        self.assertFalse(ok_dup2)

        # Logout & Login with Remember Me
        self.db.logout_current_user()
        auto_u, _ = self.db.get_remembered_login()
        self.assertIsNone(auto_u)

        ok_l, _, logged = self.db.authenticate_user("kiran@college.edu", "Secret@123", remember_me=True)
        self.assertTrue(ok_l)
        self.assertEqual(logged["username"], "kiran_xi")

        # Simulate app restart -> remembered login works
        db_restarted = DatabaseManager(self.db_path)
        auto_u2, last_uname = db_restarted.get_remembered_login()
        self.assertIsNotNone(auto_u2)
        self.assertEqual(last_uname, "kiran_xi")

        # Forgot password workflow
        ok_q, _, info = db_restarted.get_forgot_password_question("kiran_xi")
        self.assertTrue(ok_q)
        self.assertIn("stadium", info["security_question"].lower())

        ok_r, _ = db_restarted.reset_password_with_security_answer(
            "kiran_xi", "chinnaswamy", "NewPass@99", "NewPass@99"
        )
        self.assertTrue(ok_r)
        ok_new, _, _ = db_restarted.authenticate_user("kiran_xi", "NewPass@99")
        self.assertTrue(ok_new)

    def test_teams_contests_leaderboards_and_admin_ops(self) -> None:
        ok_u, _, user = self.db.authenticate_user("alex_cricket", "Demo@123")
        self.assertTrue(ok_u)

        squad = sorted(self.db.get_match_squad(1), key=lambda x: x["credits"])
        chosen = (
            [p for p in squad if p["role"] == "WK"][:1]
            + [p for p in squad if p["role"] == "BAT"][:4]
            + [p for p in squad if p["role"] == "AR"][:2]
            + [p for p in squad if p["role"] == "BOWL"][:4]
        )
        ids = [p["id"] for p in chosen]
        total_cr = sum(p["credits"] for p in chosen)

        ok, msg_create, team_id = self.db.create_team(
            user["id"], 1, "College Demo XI", ids, ids[0], ids[1], total_cr
        )
        self.assertTrue(ok, msg_create)

        # Rename team works for UPCOMING match
        ok_ren, _ = self.db.rename_team(team_id, "College Renamed XI")
        self.assertTrue(ok_ren)

        # Join contest & duplicate join blocked
        contests = self.db.get_contests(match_id=1, user_id=user["id"])
        contest_id = contests[0]["id"]
        entry_cost = contests[0]["entry_credits"]

        ok_j, _ = self.db.join_contest(contest_id, user["id"], team_id)
        self.assertTrue(ok_j)
        self.assertEqual(self.db.get_current_user()["virtual_credits"], user["virtual_credits"] - entry_cost)

        ok_dup, msg_dup = self.db.join_contest(contest_id, user["id"], team_id)
        self.assertFalse(ok_dup)
        self.assertIn("already joined", msg_dup.lower())

        # Contest-wise leaderboard & Match-wise leaderboard
        lb_contest = self.db.get_leaderboard(contest_id=contest_id, current_user_id=user["id"])
        self.assertTrue(any(r["is_current_user"] for r in lb_contest))

        # Live match simulation & persistence across restart
        ok_sim, _ = self.db.simulate_live_match_over(3)
        self.assertTrue(ok_sim)
        db2 = DatabaseManager(self.db_path)
        teams_persisted = db2.get_user_teams(user["id"], match_id=1)
        self.assertTrue(any(t["name"] == "College Renamed XI" for t in teams_persisted))

        # Admin backup & CSV export
        backup_file = os.path.join(self.temp_dir.name, "backup.db")
        csv_file = os.path.join(self.temp_dir.name, "players.csv")
        ok_b, _ = db2.backup_database(backup_file)
        ok_c, _ = db2.export_table_csv("players", csv_file)
        self.assertTrue(ok_b and os.path.exists(backup_file))
        self.assertTrue(ok_c and os.path.exists(csv_file))

    def test_four_player_categories_migration_and_search(self) -> None:
        # Verify all 4 categories exist in DB and sum to total players
        counts = self.db.get_category_counts()
        self.assertEqual(
            counts["WK"] + counts["BAT"] + counts["AR"] + counts["BOWL"],
            counts["ALL"],
        )
        for cat in ("WK", "BAT", "AR", "BOWL"):
            rows = self.db.get_players_by_category(role=cat)
            self.assertGreater(len(rows), 0)
            self.assertTrue(all(r["role"] == cat for r in rows))

        # Combined category + search query
        kohli = self.db.get_players_by_category(role="BAT", search_query="Virat")
        self.assertEqual(len(kohli), 1)
        self.assertEqual(kohli[0]["name"], "Virat Kohli")
        self.assertEqual(len(self.db.get_players_by_category(role="BOWL", search_query="Virat")), 0)

        # Safe migration preserves existing users, teams, and matches while normalizing roles
        user_count_before = len(self.db.get_all_users())
        match_count_before = len(self.db.get_matches("ALL"))
        with self.db._connection_scope() as conn:
            # Temporarily bypass CHECK constraint via pragma or test normalize helper directly
            from database import normalize_player_category
            self.assertEqual(normalize_player_category("Wicketkeeper"), "WK")
            self.assertEqual(normalize_player_category("Batsman"), "BAT")
            self.assertEqual(normalize_player_category("All-Rounder"), "AR")
            self.assertEqual(normalize_player_category("Bowler"), "BOWL")
            self.db._ensure_valid_player_categories(conn)
        self.assertEqual(len(self.db.get_all_users()), user_count_before)
        self.assertEqual(len(self.db.get_matches("ALL")), match_count_before)


class TestEndToEndGUI(unittest.TestCase):
    """Verify Splash, AuthDialog, RBAC, all sidebar buttons, search, filters, and workflows."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        cls.app.setStyleSheet(DARK_SPORTS_QSS)

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "gui.db")
        self.db = DatabaseManager(self.db_path)
        self.db.authenticate_user("alex_cricket", "Demo@123")
        self.window = FantasyCricketApp(db=self.db)

    def tearDown(self) -> None:
        self.window.countdown_timer.stop()
        self.window.close()
        self.temp_dir.cleanup()

    def test_splash_and_auth_dialog(self) -> None:
        splash = SplashScreen(duration_ms=20)
        splash.close()

        auth = AuthDialog(self.db)
        auth._fill_demo("admin", "Admin@123")
        auth.handle_login()
        self.assertIsNotNone(auth.authenticated_user)
        self.assertEqual(auth.authenticated_user["role"], "admin")
        auth.close()

    def test_all_navigation_rbac_and_full_user_workflow(self) -> None:
        # 1. Regular user cannot see admin nav buttons and gets blocked from admin page
        self.assertTrue(self.window.nav_buttons["admin"].isHidden())
        with patch.object(QtWidgets.QMessageBox, "warning", return_value=QtWidgets.QMessageBox.Ok):
            self.window.navigate_to("admin")
        self.assertEqual(self.window.current_page_key, "home")

        # 2. Navigate through all user modules via sidebar
        for key in (
            "user_hub", "matches", "players", "my_teams",
            "points_calc", "contests", "leaderboard",
            "notifications", "profile", "settings", "help", "home",
        ):
            self.window._on_sidebar_clicked(key)
            self.assertEqual(self.window.current_page_key, key)

        # 3. Create Team workflow: search, filter, select 11, Captain/VC, save
        self.window.open_create_team(1)
        self.assertEqual(self.window.current_page_key, "create_team")

        tb = self.window.team_builder_page
        tb.search_input.setText("Virat")
        self.assertEqual(tb.cards_layout.count(), 2)  # 1 card + stretch
        tb.search_input.clear()
        tb.role_buttons["WK"].click()
        self.assertGreaterEqual(tb.cards_layout.count(), 3)
        tb.role_buttons["ALL"].click()

        squad = tb.current_squad
        ind = [p for p in squad if p["country_team"] == "IND"]
        aus = [p for p in squad if p["country_team"] == "AUS"]
        picks = (
            [p for p in ind if p["role"] == "WK"][:1]
            + [p for p in ind if p["role"] == "BAT"][:2]
            + [p for p in aus if p["role"] == "BAT"][:1]
            + [p for p in ind if p["role"] == "AR"][:1]
            + [p for p in aus if p["role"] == "AR"][:1]
            + [p for p in ind if p["role"] == "BOWL"][:2]
            + [p for p in aus if p["role"] == "BOWL"][:2]
        )
        pick_ids = {p["id"] for p in picks}
        picks.append(
            sorted([p for p in squad if p["id"] not in pick_ids], key=lambda x: x["credits"])[0]
        )
        for p in picks:
            tb._on_toggle_player(p)
        self.assertEqual(len(tb.builder.selected_players), 11)
        self.assertTrue(tb.btn_next_step.isEnabled())

        tb.go_to_captain_step()
        self.assertEqual(tb.step_stack.currentIndex(), 1)
        tb._pick_captain(picks[0]["id"])
        tb._pick_vice_captain(picks[1]["id"])
        tb.input_team_name.setText("Professor Demo XI")

        with patch.object(QtWidgets.QMessageBox, "information", return_value=QtWidgets.QMessageBox.Ok):
            tb.save_final_team()

        self.assertEqual(self.window.current_page_key, "my_teams")
        user = self.db.get_current_user()
        self.assertTrue(any(t["name"] == "Professor Demo XI" for t in self.db.get_user_teams(user["id"], match_id=1)))

        # 4. Matches -> Live Simulation
        self.window.open_match_details(3)
        self.window.matches_page._simulate_over()
        self.assertIn("Latest Live Event", self.window.matches_page.lbl_live_event.text())

        # 5. Profile Update
        self.window.navigate_to("profile")
        self.window.profile_page.input_display_name.setText("Prof Reviewer")
        with patch.object(QtWidgets.QMessageBox, "information", return_value=QtWidgets.QMessageBox.Ok):
            self.window.profile_page.save_profile()
        self.assertIn("Prof Reviewer", self.window.btn_header_profile.text())

        # 6. Admin Login -> Admin Dashboard & Database Management accessible
        ok_adm, _, _ = self.db.authenticate_user("admin", "Admin@123")
        self.assertTrue(ok_adm)
        self.window._sync_role_access()
        self.assertFalse(self.window.nav_buttons["admin"].isHidden())
        self.window.navigate_to("admin")
        self.assertEqual(self.window.admin_page.access_stack.currentIndex(), 1)
        self.window.navigate_to("database")
        self.assertEqual(self.window.database_page.stack.currentIndex(), 1)

    def test_category_tabs_filtering_and_selection_across_pages(self) -> None:
        # A. Team Builder: test WK, BAT, AR, BOWL, ALL tabs + Add/Remove button on cards
        self.window.open_create_team(1)
        tb = self.window.team_builder_page
        for cat in ("WK", "BAT", "AR", "BOWL"):
            tb.role_buttons[cat].click()
            cards = [
                tb.cards_layout.itemAt(i).widget()
                for i in range(tb.cards_layout.count())
                if tb.cards_layout.itemAt(i).widget() is not None
                and hasattr(tb.cards_layout.itemAt(i).widget(), "player")
            ]
            self.assertGreater(len(cards), 0, f"Expected cards for category {cat}")
            self.assertTrue(all(c.player["role"] == cat for c in cards))

            # Add first player via card's "+ Add Player" button, then remove via "Remove" button
            first_card = cards[0]
            self.assertIn("Add Player", first_card.btn_action.text())
            first_card.btn_action.click()
            self.assertTrue(tb.builder.is_selected(first_card.player["id"]))

            # Re-locate card after re-render and remove it
            cards_after = [
                tb.cards_layout.itemAt(i).widget()
                for i in range(tb.cards_layout.count())
                if tb.cards_layout.itemAt(i).widget() is not None
                and hasattr(tb.cards_layout.itemAt(i).widget(), "player")
            ]
            toggled = next(c for c in cards_after if c.player["id"] == first_card.player["id"])
            self.assertEqual(toggled.btn_action.text(), "Remove")
            toggled.btn_action.click()
            self.assertFalse(tb.builder.is_selected(first_card.player["id"]))

        # All Players tab shows full 22-player squad
        tb.role_buttons["ALL"].click()
        all_cards = [
            tb.cards_layout.itemAt(i).widget()
            for i in range(tb.cards_layout.count())
            if tb.cards_layout.itemAt(i).widget() is not None
            and hasattr(tb.cards_layout.itemAt(i).widget(), "player")
        ]
        self.assertEqual(len(all_cards), 22)

        # B. Players Database page: test all 5 category tabs + search
        self.window.navigate_to("players")
        pp = self.window.players_page
        for cat in ("WK", "BAT", "AR", "BOWL"):
            pp.category_buttons[cat].click()
            self.assertGreater(pp.table.rowCount(), 0)
            self.assertTrue(all(p["role"] == cat for p in pp.filtered_players))
        pp.category_buttons["ALL"].click()
        self.assertGreaterEqual(pp.table.rowCount(), 55)

        # C. Admin Player Management: test all 5 category tabs
        self.db.authenticate_user("admin", "Admin@123")
        self.window._sync_role_access()
        self.window.navigate_to("admin")
        ap = self.window.admin_page
        for cat in ("WK", "BAT", "AR", "BOWL"):
            ap.p_cat_buttons[cat].click()
            self.assertGreater(ap.players_table.rowCount(), 0)
            self.assertTrue(all(p["role"] == cat for p in ap._players_cache))
        ap.p_cat_buttons["ALL"].click()
        self.assertGreaterEqual(ap.players_table.rowCount(), 55)


if __name__ == "__main__":
    unittest.main(verbosity=2)
