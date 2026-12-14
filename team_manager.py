"""
Team builder state and validation rules for the Fantasy Cricket Application.

Enforces:
- Exactly 11 players
- Maximum 100.0 credits
- Minimum 1 Wicketkeeper (WK)
- Minimum 3 Batsmen (BAT)
- Minimum 1 All-rounder (AR)
- Minimum 3 Bowlers (BOWL)
- Maximum 7 players from one real cricket team
- Distinct Captain (2x) and Vice-Captain (1.5x)
"""

from typing import Dict, List, Optional, Tuple

MAX_CREDITS = 100.0
REQUIRED_PLAYERS = 11
MAX_FROM_ONE_TEAM = 7

MIN_ROLE_COUNTS: Dict[str, int] = {
    "WK": 1,
    "BAT": 3,
    "AR": 1,
    "BOWL": 3,
}

ROLE_LABELS: Dict[str, str] = {
    "WK": "Wicketkeeper",
    "BAT": "Batsman",
    "AR": "All-Rounder",
    "BOWL": "Bowler",
}


class TeamBuilderState:
    """Tracks the user's active team selection, credits, and C/VC assignments."""

    def __init__(self) -> None:
        self.editing_team_id: Optional[int] = None
        self.match_id: Optional[int] = None
        self.team_name: str = ""
        self.selected_players: List[Dict] = []
        self.captain_id: Optional[int] = None
        self.vice_captain_id: Optional[int] = None

    def reset(self, match_id: Optional[int] = None, team_name: str = "") -> None:
        """Reset builder state for creating a new team."""
        self.editing_team_id = None
        self.match_id = match_id
        self.team_name = team_name
        self.selected_players = []
        self.captain_id = None
        self.vice_captain_id = None

    def load_existing_team(self, team_details: Dict) -> None:
        """Load a saved team into the builder for editing."""
        self.editing_team_id = team_details["id"]
        self.match_id = team_details["match_id"]
        self.team_name = team_details["name"]
        self.selected_players = [dict(p) for p in team_details["players"]]
        self.captain_id = team_details["captain_id"]
        self.vice_captain_id = team_details["vice_captain_id"]

    @property
    def selected_ids(self) -> List[int]:
        return [p["id"] for p in self.selected_players]

    @property
    def credits_used(self) -> float:
        return round(sum(float(p["credits"]) for p in self.selected_players), 1)

    @property
    def credits_remaining(self) -> float:
        return round(MAX_CREDITS - self.credits_used, 1)

    def get_role_counts(self) -> Dict[str, int]:
        counts = {"WK": 0, "BAT": 0, "AR": 0, "BOWL": 0}
        for p in self.selected_players:
            counts[p["role"]] = counts.get(p["role"], 0) + 1
        return counts

    def get_real_team_counts(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for p in self.selected_players:
            t = p["country_team"]
            counts[t] = counts.get(t, 0) + 1
        return counts

    def is_selected(self, player_id: int) -> bool:
        return any(p["id"] == player_id for p in self.selected_players)

    def can_add_player(self, player: Dict) -> Tuple[bool, str]:
        """Validate whether adding `player` satisfies immediate and lookahead rules."""
        if player.get("availability_status", "Available") != "Available":
            return (
                False,
                f"{player['name']} is currently marked as {player.get('availability_status', 'Unavailable')} and cannot be selected.",
            )

        if self.is_selected(player["id"]):
            return False, f"{player['name']} is already in your team."

        if len(self.selected_players) >= REQUIRED_PLAYERS:
            return (
                False,
                f"You already have {REQUIRED_PLAYERS} players. Remove a player before adding another.",
            )

        credits = float(player["credits"])
        if credits > self.credits_remaining + 1e-6:
            return (
                False,
                f"Insufficient credits! {player['name']} costs {credits:.1f} credits, "
                f"but only {self.credits_remaining:.1f} credits remain.",
            )

        team_counts = self.get_real_team_counts()
        real_team = player["country_team"]
        if team_counts.get(real_team, 0) >= MAX_FROM_ONE_TEAM:
            return (
                False,
                f"Maximum {MAX_FROM_ONE_TEAM} players allowed from one real cricket team ({real_team}).",
            )

        # Lookahead check: ensure remaining slots after this pick can still satisfy role minimums
        role_counts = self.get_role_counts()
        role_counts[player["role"]] += 1
        slots_left_after = REQUIRED_PLAYERS - (len(self.selected_players) + 1)
        unmet_needed = sum(
            max(0, min_req - role_counts[r]) for r, min_req in MIN_ROLE_COUNTS.items()
        )
        if unmet_needed > slots_left_after:
            missing_roles = [
                f"{MIN_ROLE_COUNTS[r] - role_counts[r]} {ROLE_LABELS[r]}"
                for r in MIN_ROLE_COUNTS
                if role_counts[r] < MIN_ROLE_COUNTS[r]
            ]
            return (
                False,
                f"Cannot add {player['name']} ({player['role']}): "
                f"you must leave room for {', '.join(missing_roles)}.",
            )

        return True, ""

    def add_player(self, player: Dict) -> Tuple[bool, str]:
        """Add player if all checks pass."""
        ok, msg = self.can_add_player(player)
        if not ok:
            return False, msg
        self.selected_players.append(dict(player))
        return True, f"Added {player['name']}."

    def remove_player(self, player_id: int) -> Tuple[bool, str]:
        """Remove player by ID and clear C/VC if they held either role."""
        for idx, p in enumerate(self.selected_players):
            if p["id"] == player_id:
                removed = self.selected_players.pop(idx)
                if self.captain_id == player_id:
                    self.captain_id = None
                if self.vice_captain_id == player_id:
                    self.vice_captain_id = None
                return True, f"Removed {removed['name']}."
        return False, "Player not found in selected squad."

    def validate_squad_selection(self) -> Tuple[bool, str]:
        """Validate that the 11-player squad meets every team-building rule."""
        issues: List[str] = []

        if len(self.selected_players) != REQUIRED_PLAYERS:
            issues.append(
                f"Select exactly {REQUIRED_PLAYERS} players (currently {len(self.selected_players)})."
            )

        if self.credits_used > MAX_CREDITS + 1e-6:
            issues.append(
                f"Credits used ({self.credits_used:.1f}) exceed the {MAX_CREDITS:.0f} credit limit."
            )

        role_counts = self.get_role_counts()
        for role, min_req in MIN_ROLE_COUNTS.items():
            if role_counts[role] < min_req:
                issues.append(
                    f"Minimum {min_req} {ROLE_LABELS[role]} ({role}) required (currently {role_counts[role]})."
                )

        for team_code, cnt in self.get_real_team_counts().items():
            if cnt > MAX_FROM_ONE_TEAM:
                issues.append(
                    f"Maximum {MAX_FROM_ONE_TEAM} players allowed from {team_code} (currently {cnt})."
                )

        if issues:
            return False, "\n".join(f"• {item}" for item in issues)
        return True, "Squad is valid!"

    def set_captain(self, player_id: int) -> None:
        """Assign Captain (2x) and clear Vice-Captain if same player."""
        if self.is_selected(player_id):
            if self.vice_captain_id == player_id:
                self.vice_captain_id = None
            self.captain_id = player_id

    def set_vice_captain(self, player_id: int) -> None:
        """Assign Vice-Captain (1.5x) and clear Captain if same player."""
        if self.is_selected(player_id):
            if self.captain_id == player_id:
                self.captain_id = None
            self.vice_captain_id = player_id

    def validate_final_team(self, team_name: str) -> Tuple[bool, str]:
        """Validate squad rules, team name, and Captain/Vice-Captain before saving."""
        ok, squad_msg = self.validate_squad_selection()
        if not ok:
            return False, squad_msg

        if not team_name.strip():
            return False, "Please enter a Team Name before saving."

        if not self.captain_id or not self.is_selected(self.captain_id):
            return False, "Please select a Captain (2x points) from your 11 players."

        if not self.vice_captain_id or not self.is_selected(self.vice_captain_id):
            return False, "Please select a Vice-Captain (1.5x points) from your 11 players."

        if self.captain_id == self.vice_captain_id:
            return False, "Captain and Vice-Captain must be two different players."

        return True, "Ready to save!"
