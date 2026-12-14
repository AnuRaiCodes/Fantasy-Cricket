"""
Player filtering and search manager for the Fantasy Cricket Application.
"""

from typing import Dict, List, Optional

from database import DatabaseManager, PLAYER_CATEGORIES


class PlayerManager:
    """Provides squad retrieval, category filtering (WK/BAT/AR/BOWL), and live search."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def get_squad_for_match(self, match_id: int) -> List[Dict]:
        """Return all players assigned to the specified match."""
        return self.db.get_match_squad(match_id)

    def get_all_players(self) -> List[Dict]:
        """Return every player in the database."""
        return self.db.get_all_players()

    def get_players_by_category(
        self,
        role: str = "ALL",
        search_query: str = "",
        team_filter: str = "ALL",
        availability_filter: str = "ALL",
    ) -> List[Dict]:
        """Query the SQLite database directly by category, search query, and filters."""
        return self.db.get_players_by_category(
            role=role,
            search_query=search_query,
            team_filter=team_filter,
            availability_filter=availability_filter,
        )

    def get_category_counts(self, match_id: Optional[int] = None) -> Dict[str, int]:
        """Return category counts (ALL, WK, BAT, AR, BOWL) from SQLite."""
        return self.db.get_category_counts(match_id=match_id)

    def filter_players(
        self,
        squad: List[Dict],
        role: str = "ALL",
        search_query: str = "",
        team_filter: str = "ALL",
        availability_filter: str = "ALL",
    ) -> List[Dict]:
        """Filter players by category (WK/BAT/AR/BOWL), team, availability, and search query."""
        query = search_query.strip().lower()
        target_role = role.strip().upper() if role else "ALL"
        filtered: List[Dict] = []

        for player in squad:
            if target_role != "ALL" and target_role in PLAYER_CATEGORIES and player["role"] != target_role:
                continue
            if team_filter != "ALL" and player["country_team"] != team_filter:
                continue
            if (
                availability_filter != "ALL"
                and player.get("availability_status", "Available") != availability_filter
            ):
                continue
            if query:
                haystack = (
                    f"{player['name']} {player['country_team']} {player['country_full']} "
                    f"{player['role']} {player.get('batting_style', '')} {player.get('bowling_style', '')}"
                ).lower()
                if query not in haystack:
                    continue
            filtered.append(player)

        return filtered

    def find_player_in_squad(
        self, squad: List[Dict], player_id: int
    ) -> Optional[Dict]:
        """Return player dictionary from squad by ID, or None."""
        for player in squad:
            if player["id"] == player_id:
                return player
        return None
