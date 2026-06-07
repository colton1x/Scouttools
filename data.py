"""
data.py  —  StatsBomb open data fetcher with Streamlit caching
"""

import json
import time
import urllib.request
import urllib.error
import pandas as pd
import streamlit as st

BASE_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"

POSITION_GROUPS = {
    "GK":         ["GK"],
    "Defender":   ["CB", "LB", "RB", "LWB", "RWB"],
    "Midfielder": ["CM", "CDM", "CAM", "LM", "RM", "DM"],
    "Attacker":   ["LW", "RW", "CF", "ST", "SS"],
}


def _fetch_json(url: str) -> dict | list:
    req = urllib.request.Request(url, headers={"User-Agent": "scouting-tool/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


@st.cache_data(ttl=3600, show_spinner=False)
def get_competitions() -> pd.DataFrame:
    data = _fetch_json(f"{BASE_URL}/competitions.json")
    return pd.DataFrame(data)


@st.cache_data(ttl=3600, show_spinner=False)
def get_matches(competition_id: int, season_id: int) -> pd.DataFrame:
    url = f"{BASE_URL}/matches/{competition_id}/{season_id}.json"
    return pd.DataFrame(_fetch_json(url))


@st.cache_data(ttl=3600, show_spinner=False)
def get_events(match_id: int) -> pd.DataFrame:
    url = f"{BASE_URL}/events/{match_id}.json"
    return pd.json_normalize(_fetch_json(url))


@st.cache_data(ttl=3600, show_spinner=False)
def get_all_events(competition_id: int, season_id: int) -> pd.DataFrame:
    matches = get_matches(competition_id, season_id)
    all_events = []
    prog = st.progress(0, text="Loading match data...")
    total = len(matches)
    for i, (_, match) in enumerate(matches.iterrows()):
        events = get_events(int(match["match_id"]))
        events["match_id"] = match["match_id"]
        all_events.append(events)
        prog.progress((i + 1) / total,
                      text=f"Loading match {i+1}/{total}...")
    prog.empty()
    return pd.concat(all_events, ignore_index=True)


@st.cache_data(ttl=3600, show_spinner=False)
def build_player_stats(competition_id: int, season_id: int) -> pd.DataFrame:
    events = get_all_events(competition_id, season_id)
    return _aggregate_stats(events)


def _get_position_group(position: str) -> str:
    for group, positions in POSITION_GROUPS.items():
        if any(p in str(position) for p in positions):
            return group
    return "Unknown"


def _aggregate_stats(events: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for pid, grp in events.groupby("player.id", dropna=True):
        name      = grp["player.name"].iloc[0] if "player.name" in grp else str(pid)
        pos       = grp["position.name"].dropna()
        position  = pos.mode().iloc[0] if len(pos) else "Unknown"
        team      = grp["team.name"].dropna()
        team_name = team.mode().iloc[0] if len(team) else "Unknown"
        matches_played = grp["match_id"].nunique()

        shots         = grp[grp["type.name"] == "Shot"]
        passes        = grp[grp["type.name"] == "Pass"]
        carries       = grp[grp["type.name"] == "Carry"]
        pressures     = grp[grp["type.name"] == "Pressure"]
        dribbles      = grp[grp["type.name"] == "Dribble"]
        tackles       = grp[grp["type.name"] == "Tackle"]
        interceptions = grp[grp["type.name"] == "Interception"]
        ball_receipts = grp[grp["type.name"] == "Ball Receipt*"]

        goals = 0
        if "shot.outcome.name" in shots.columns:
            goals = int((shots["shot.outcome.name"] == "Goal").sum())

        xg = float(shots["shot.statsbomb_xg"].sum()) \
            if "shot.statsbomb_xg" in shots.columns else 0.0

        assists = 0
        if "pass.goal_assist" in passes.columns:
            assists = int(passes["pass.goal_assist"].eq(True).sum())

        key_passes = 0
        if "pass.shot_assist" in passes.columns:
            key_passes = int(passes["pass.shot_assist"].eq(True).sum())

        pass_acc = 0.0
        if "pass.outcome.name" in passes.columns and len(passes):
            completed = passes["pass.outcome.name"].isna().sum()
            pass_acc  = round(completed / len(passes) * 100, 1)

        prog_passes = int((passes["pass.length"] >= 25).sum()) \
            if "pass.length" in passes.columns else 0

        dribbles_won = 0
        if "dribble.outcome.name" in dribbles.columns:
            dribbles_won = int((dribbles["dribble.outcome.name"] == "Complete").sum())

        rows.append({
            "player_id":          pid,
            "name":               name,
            "team":               team_name,
            "position":           position,
            "position_group":     _get_position_group(position),
            "matches":            matches_played,
            "goals":              goals,
            "xg":                 round(xg, 2),
            "xg_per90":           round(xg / max(matches_played, 1), 2),
            "assists":            assists,
            "key_passes":         key_passes,
            "shots":              len(shots),
            "shots_per90":        round(len(shots) / max(matches_played, 1), 2),
            "passes":             len(passes),
            "pass_accuracy":      pass_acc,
            "progressive_passes": prog_passes,
            "carries":            len(carries),
            "dribbles_attempted": len(dribbles),
            "dribbles_won":       dribbles_won,
            "pressures":          len(pressures),
            "pressures_per90":    round(len(pressures) / max(matches_played, 1), 2),
            "tackles":            len(tackles),
            "interceptions":      len(interceptions),
            "ball_receipts":      len(ball_receipts),
        })

    df = pd.DataFrame(rows)
    return df[df["matches"] >= 2].reset_index(drop=True)
