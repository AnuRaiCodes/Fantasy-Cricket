"""
Fantasy Cricket Points Engine.

Supports configurable scoring rules per match format (T20, ODI, TEST) for:
- Batting: runs, 4s, 6s, 50/100 milestones, duck penalty, strike rate
- Bowling: wickets, bowled/LBW bonus, maidens, wicket hauls, economy rate
- Fielding: catches, stumpings, run-outs
- Multipliers: Captain (2.0x) and Vice-Captain (1.5x)
"""

import copy
from typing import Dict, List, Optional, Tuple

DEFAULT_SCORING_CONFIGS: Dict[str, Dict] = {
    "T20": {
        "run_points": 1.0,
        "four_bonus": 1.0,
        "six_bonus": 2.0,
        "fifty_bonus": 8.0,
        "century_bonus": 16.0,
        "duck_penalty": -2.0,
        "sr_min_balls": 10,
        "sr_gt_170": 6.0,
        "sr_gt_150": 4.0,
        "sr_ge_130": 2.0,
        "sr_lt_70": -2.0,
        "wicket_points": 25.0,
        "bowled_lbw_bonus": 8.0,
        "maiden_points": 12.0,
        "three_wkt_bonus": 4.0,
        "four_wkt_bonus": 8.0,
        "five_wkt_bonus": 16.0,
        "er_min_balls": 12,
        "er_lt_5": 6.0,
        "er_lt_6": 4.0,
        "er_le_7": 2.0,
        "er_gt_10": -2.0,
        "catch_points": 8.0,
        "stumping_points": 12.0,
        "run_out_points": 12.0,
        "captain_multiplier": 2.0,
        "vice_captain_multiplier": 1.5,
    },
    "ODI": {
        "run_points": 1.0,
        "four_bonus": 1.0,
        "six_bonus": 2.0,
        "fifty_bonus": 4.0,
        "century_bonus": 8.0,
        "duck_penalty": -3.0,
        "sr_min_balls": 20,
        "sr_gt_170": 6.0,   # >140 in ODI mapped cleanly via thresholds below
        "sr_gt_150": 4.0,
        "sr_ge_130": 2.0,
        "sr_lt_70": -2.0,
        "sr_odi_high": 140.0,
        "sr_odi_mid": 120.0,
        "sr_odi_low": 100.0,
        "sr_odi_pen": 50.0,
        "wicket_points": 25.0,
        "bowled_lbw_bonus": 8.0,
        "maiden_points": 4.0,
        "three_wkt_bonus": 0.0,
        "four_wkt_bonus": 4.0,
        "five_wkt_bonus": 8.0,
        "er_min_balls": 30,
        "er_lt_5": 6.0,
        "er_lt_6": 4.0,
        "er_le_7": 2.0,
        "er_gt_10": -2.0,
        "er_odi_low1": 2.5,
        "er_odi_low2": 3.5,
        "er_odi_low3": 4.5,
        "er_odi_high": 7.0,
        "catch_points": 8.0,
        "stumping_points": 12.0,
        "run_out_points": 12.0,
        "captain_multiplier": 2.0,
        "vice_captain_multiplier": 1.5,
    },
    "TEST": {
        "run_points": 1.0,
        "four_bonus": 1.0,
        "six_bonus": 2.0,
        "fifty_bonus": 4.0,
        "century_bonus": 8.0,
        "duck_penalty": -4.0,
        "sr_min_balls": 9999,
        "sr_gt_170": 0.0,
        "sr_gt_150": 0.0,
        "sr_ge_130": 0.0,
        "sr_lt_70": 0.0,
        "wicket_points": 16.0,
        "bowled_lbw_bonus": 8.0,
        "maiden_points": 0.0,
        "three_wkt_bonus": 0.0,
        "four_wkt_bonus": 4.0,
        "five_wkt_bonus": 8.0,
        "er_min_balls": 9999,
        "er_lt_5": 0.0,
        "er_lt_6": 0.0,
        "er_le_7": 0.0,
        "er_gt_10": 0.0,
        "catch_points": 8.0,
        "stumping_points": 12.0,
        "run_out_points": 12.0,
        "captain_multiplier": 2.0,
        "vice_captain_multiplier": 1.5,
    },
}


def get_scoring_config(
    match_format: str = "T20", custom_config: Optional[Dict] = None
) -> Dict:
    """Return merged scoring configuration for the given match format."""
    fmt = (match_format or "T20").upper()
    base = copy.deepcopy(DEFAULT_SCORING_CONFIGS.get(fmt, DEFAULT_SCORING_CONFIGS["T20"]))
    if custom_config:
        base.update(custom_config)
    return base


def calculate_batting_points(
    runs: int,
    balls_faced: int,
    fours: int,
    sixes: int,
    is_out: bool = False,
    match_format: str = "T20",
    config: Optional[Dict] = None,
) -> float:
    """Calculate batting fantasy points for a player's innings."""
    cfg = get_scoring_config(match_format, config)
    points = 0.0

    points += runs * float(cfg["run_points"])
    points += fours * float(cfg["four_bonus"])
    points += sixes * float(cfg["six_bonus"])

    if runs >= 100:
        points += float(cfg["century_bonus"])
    elif runs >= 50:
        points += float(cfg["fifty_bonus"])

    if is_out and runs == 0:
        points += float(cfg["duck_penalty"])

    min_balls = int(cfg["sr_min_balls"])
    if balls_faced >= min_balls:
        strike_rate = (runs / balls_faced) * 100.0
        fmt = (match_format or "T20").upper()
        if fmt == "ODI":
            t_high = float(cfg.get("sr_odi_high", 140.0))
            t_mid = float(cfg.get("sr_odi_mid", 120.0))
            t_low = float(cfg.get("sr_odi_low", 100.0))
            t_pen = float(cfg.get("sr_odi_pen", 50.0))
        else:
            t_high, t_mid, t_low, t_pen = 170.0, 150.0, 130.0, 70.0

        if strike_rate > t_high:
            points += float(cfg["sr_gt_170"])
        elif strike_rate > t_mid:
            points += float(cfg["sr_gt_150"])
        elif strike_rate >= t_low:
            points += float(cfg["sr_ge_130"])
        elif strike_rate < t_pen:
            points += float(cfg["sr_lt_70"])

    return round(points, 1)


def calculate_bowling_points(
    balls_bowled: int,
    maidens: int,
    runs_conceded: int,
    wickets: int,
    bowled_lbw: int = 0,
    match_format: str = "T20",
    config: Optional[Dict] = None,
) -> float:
    """Calculate bowling fantasy points for a player's spell."""
    cfg = get_scoring_config(match_format, config)
    points = 0.0

    points += wickets * float(cfg["wicket_points"])
    points += min(wickets, max(0, bowled_lbw)) * float(cfg.get("bowled_lbw_bonus", 8.0))
    points += maidens * float(cfg["maiden_points"])

    if wickets >= 5:
        points += float(cfg["five_wkt_bonus"])
    elif wickets == 4:
        points += float(cfg["four_wkt_bonus"])
    elif wickets == 3:
        points += float(cfg["three_wkt_bonus"])

    min_balls = int(cfg["er_min_balls"])
    if balls_bowled >= min_balls:
        overs = balls_bowled / 6.0
        economy_rate = runs_conceded / overs
        fmt = (match_format or "T20").upper()
        if fmt == "ODI":
            e1 = float(cfg.get("er_odi_low1", 2.5))
            e2 = float(cfg.get("er_odi_low2", 3.5))
            e3 = float(cfg.get("er_odi_low3", 4.5))
            eh = float(cfg.get("er_odi_high", 7.0))
        else:
            e1, e2, e3, eh = 5.0, 6.0, 7.0, 10.0

        if economy_rate < e1:
            points += float(cfg["er_lt_5"])
        elif economy_rate < e2:
            points += float(cfg["er_lt_6"])
        elif economy_rate <= e3:
            points += float(cfg["er_le_7"])
        elif economy_rate > eh:
            points += float(cfg["er_gt_10"])

    return round(points, 1)


def calculate_fielding_points(
    catches: int,
    stumpings: int,
    run_outs: int,
    match_format: str = "T20",
    config: Optional[Dict] = None,
) -> float:
    """Calculate fielding fantasy points."""
    cfg = get_scoring_config(match_format, config)
    points = (
        (catches * float(cfg["catch_points"]))
        + (stumpings * float(cfg["stumping_points"]))
        + (run_outs * float(cfg["run_out_points"]))
    )
    return round(points, 1)


def calculate_player_breakdown(
    perf: Dict,
    match_format: str = "T20",
    config: Optional[Dict] = None,
) -> Dict[str, float]:
    """Return detailed category-wise and total base (1x) fantasy points."""
    if not perf:
        return {
            "batting_points": 0.0,
            "bowling_points": 0.0,
            "fielding_points": 0.0,
            "base_points": 0.0,
        }

    batting = calculate_batting_points(
        runs=int(perf.get("runs", 0)),
        balls_faced=int(perf.get("balls_faced", 0)),
        fours=int(perf.get("fours", 0)),
        sixes=int(perf.get("sixes", 0)),
        is_out=bool(perf.get("is_out", False)),
        match_format=match_format,
        config=config,
    )
    bowling = calculate_bowling_points(
        balls_bowled=int(perf.get("balls_bowled", 0)),
        maidens=int(perf.get("maidens", 0)),
        runs_conceded=int(perf.get("runs_conceded", 0)),
        wickets=int(perf.get("wickets", 0)),
        bowled_lbw=int(perf.get("bowled_lbw", 0)),
        match_format=match_format,
        config=config,
    )
    fielding = calculate_fielding_points(
        catches=int(perf.get("catches", 0)),
        stumpings=int(perf.get("stumpings", 0)),
        run_outs=int(perf.get("run_outs", 0)),
        match_format=match_format,
        config=config,
    )
    return {
        "batting_points": round(batting, 1),
        "bowling_points": round(bowling, 1),
        "fielding_points": round(fielding, 1),
        "base_points": round(batting + bowling + fielding, 1),
    }


def calculate_player_base_points(
    perf: Dict,
    match_format: str = "T20",
    config: Optional[Dict] = None,
) -> float:
    """Calculate base (1x) fantasy points from a match performance record."""
    return calculate_player_breakdown(perf, match_format=match_format, config=config)[
        "base_points"
    ]


def apply_captain_multiplier(
    base_points: float,
    is_captain: bool = False,
    is_vice_captain: bool = False,
    config: Optional[Dict] = None,
) -> float:
    """Apply Captain (2x) or Vice-Captain (1.5x) multiplier."""
    c_mult = float((config or {}).get("captain_multiplier", 2.0))
    vc_mult = float((config or {}).get("vice_captain_multiplier", 1.5))
    if is_captain:
        return round(base_points * c_mult, 1)
    if is_vice_captain:
        return round(base_points * vc_mult, 1)
    return round(base_points, 1)


def calculate_team_points(
    player_ids: List[int],
    captain_id: int,
    vice_captain_id: int,
    performance_map: Dict[int, Dict],
    match_format: str = "T20",
    config: Optional[Dict] = None,
) -> Tuple[Dict[int, float], float]:
    """
    Calculate per-player final points (with C/VC multipliers) and total team points.

    Returns:
        (player_points_dict, total_team_points)
    """
    player_points: Dict[int, float] = {}
    total = 0.0

    for pid in player_ids:
        base_pts = calculate_player_base_points(
            performance_map.get(pid, {}), match_format=match_format, config=config
        )
        final_pts = apply_captain_multiplier(
            base_pts,
            is_captain=(pid == captain_id),
            is_vice_captain=(pid == vice_captain_id),
            config=config,
        )
        player_points[pid] = final_pts
        total += final_pts

    return player_points, round(total, 1)


def format_overs(balls_bowled: int) -> str:
    """Convert total balls bowled into cricket overs notation (e.g., 22 -> '3.4')."""
    if balls_bowled <= 0:
        return "0.0"
    return f"{balls_bowled // 6}.{balls_bowled % 6}"


def get_scoring_rules_text(
    match_format: str = "T20", config: Optional[Dict] = None
) -> str:
    """Return a clean human-readable summary of all fantasy scoring rules."""
    fmt = (match_format or "T20").upper()
    cfg = get_scoring_config(fmt, config)
    sr_note = (
        "N/A in Test cricket"
        if fmt == "TEST"
        else (
            f"min {int(cfg['sr_min_balls'])} balls: >140 ({cfg['sr_gt_170']:+.0f}), "
            f">120 ({cfg['sr_gt_150']:+.0f}), 100-120 ({cfg['sr_ge_130']:+.0f}), <50 ({cfg['sr_lt_70']:+.0f})"
            if fmt == "ODI"
            else f"min {int(cfg['sr_min_balls'])} balls: >170 ({cfg['sr_gt_170']:+.0f}), "
            f">150 ({cfg['sr_gt_150']:+.0f}), 130-150 ({cfg['sr_ge_130']:+.0f}), <70 ({cfg['sr_lt_70']:+.0f})"
        )
    )
    er_note = (
        "N/A in Test cricket"
        if fmt == "TEST"
        else (
            f"min {int(cfg['er_min_balls']) // 6} ov: <2.5 ({cfg['er_lt_5']:+.0f}), "
            f"<3.5 ({cfg['er_lt_6']:+.0f}), 3.5-4.5 ({cfg['er_le_7']:+.0f}), >7.0 ({cfg['er_gt_10']:+.0f})"
            if fmt == "ODI"
            else f"min {int(cfg['er_min_balls']) // 6} ov: <5.0 ({cfg['er_lt_5']:+.0f}), "
            f"<6.0 ({cfg['er_lt_6']:+.0f}), 6.0-7.0 ({cfg['er_le_7']:+.0f}), >10.0 ({cfg['er_gt_10']:+.0f})"
        )
    )
    return (
        f"FORMAT: {fmt}\n\n"
        f"BATTING POINTS\n"
        f"• {cfg['run_points']:+.1f} pt per Run scored\n"
        f"• {cfg['four_bonus']:+.1f} pt bonus per Four (4s) | {cfg['six_bonus']:+.1f} pts bonus per Six (6s)\n"
        f"• {cfg['fifty_bonus']:+.1f} pts for Half-Century (50–99) | {cfg['century_bonus']:+.1f} pts for Century (100+)\n"
        f"• {cfg['duck_penalty']:+.1f} pts Duck Penalty (out for 0)\n"
        f"• Strike Rate ({sr_note})\n\n"
        f"BOWLING POINTS\n"
        f"• {cfg['wicket_points']:+.1f} pts per Wicket | {cfg['bowled_lbw_bonus']:+.1f} pts Bowled/LBW Bonus\n"
        f"• {cfg['maiden_points']:+.1f} pts per Maiden Over\n"
        f"• Wicket Haul Bonus: 3 Wkts ({cfg['three_wkt_bonus']:+.0f}), 4 Wkts ({cfg['four_wkt_bonus']:+.0f}), 5+ Wkts ({cfg['five_wkt_bonus']:+.0f})\n"
        f"• Economy Rate ({er_note})\n\n"
        f"FIELDING POINTS\n"
        f"• {cfg['catch_points']:+.1f} pts per Catch | {cfg['stumping_points']:+.1f} pts per Stumping | {cfg['run_out_points']:+.1f} pts per Run-out\n\n"
        f"MULTIPLIERS\n"
        f"• Captain (C): {cfg['captain_multiplier']:.1f}x Fantasy Points\n"
        f"• Vice-Captain (VC): {cfg['vice_captain_multiplier']:.1f}x Fantasy Points"
    )
