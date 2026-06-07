"""
similarity.py
-------------
Finds the N most statistically similar players to a given player.
Uses cosine similarity on normalised per-90 metrics.
Great for finding cheaper / younger alternatives.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent / "output"

# Metrics used for similarity matching (position-adjusted)
SIMILARITY_METRICS = {
    "Attacker": [
        "xg_per90", "shots_per90", "goals", "assists",
        "key_passes", "dribbles_won", "progressive_passes", "pass_accuracy",
    ],
    "Midfielder": [
        "progressive_passes", "pass_accuracy", "key_passes", "assists",
        "pressures_per90", "tackles", "carries", "xg_per90",
    ],
    "Defender": [
        "tackles", "interceptions", "pressures_per90", "pass_accuracy",
        "progressive_passes", "ball_receipts", "carries",
    ],
    "GK": [
        "passes", "pass_accuracy", "ball_receipts", "carries",
        "progressive_passes",
    ],
}

DEFAULT_METRICS = [
    "xg_per90", "shots_per90", "pass_accuracy", "progressive_passes",
    "pressures_per90", "tackles", "dribbles_won", "key_passes",
]


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two vectors."""
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def find_similar_players(
    stats: pd.DataFrame,
    player_name: str,
    n: int = 5,
    same_position: bool = True,
    min_matches: int = 3,
) -> pd.DataFrame:
    """
    Find the n most similar players to player_name.

    Parameters
    ----------
    stats         : DataFrame from data.build_player_stats()
    player_name   : partial/full player name
    n             : number of similar players to return
    same_position : only compare within same position group
    min_matches   : minimum matches played filter

    Returns
    -------
    DataFrame with similar players + similarity score
    """
    # Resolve player
    mask = stats["name"].str.contains(player_name, case=False, na=False)
    candidates = stats[mask]
    if candidates.empty:
        print(f"  Player not found: '{player_name}'")
        return pd.DataFrame()

    player = candidates.iloc[0]
    pos_group = player["position_group"]

    # Pick metrics for this position
    metrics = SIMILARITY_METRICS.get(pos_group, DEFAULT_METRICS)
    metrics = [m for m in metrics if m in stats.columns]

    # Filter pool
    pool = stats[stats["matches"] >= min_matches].copy()
    if same_position:
        pool = pool[pool["position_group"] == pos_group]

    # Exclude the player themselves
    pool = pool[pool["player_id"] != player["player_id"]].copy()

    if pool.empty:
        print("  Not enough players in pool for comparison.")
        return pd.DataFrame()

    # Normalise each metric to 0-1 range (min-max scaling)
    pool_vals = pool[metrics].fillna(0).astype(float)
    player_vals = pd.Series({m: float(player.get(m, 0) or 0) for m in metrics})

    combined = pd.concat([pool_vals, player_vals.to_frame().T], ignore_index=True)
    col_min = combined.min()
    col_max = combined.max()
    col_range = (col_max - col_min).replace(0, 1)  # avoid division by zero

    pool_norm = (pool_vals - col_min) / col_range
    player_norm = ((player_vals - col_min) / col_range).values

    # Cosine similarity for each player in pool
    similarities = pool_norm.apply(
        lambda row: _cosine_similarity(row.values, player_norm), axis=1
    )
    pool = pool.copy()
    pool["similarity"] = similarities.values
    pool["similarity_pct"] = (pool["similarity"] * 100).round(1)

    results = pool.sort_values("similarity", ascending=False).head(n)

    return results[
        ["name", "team", "position", "matches",
         "goals", "xg", "assists", "key_passes",
         "pass_accuracy", "tackles", "similarity_pct"]
    ].reset_index(drop=True)


def draw_similarity_chart(
    stats: pd.DataFrame,
    player_name: str,
    n: int = 5,
    save: bool = True,
) -> None:
    """Bar chart showing similarity scores for the top N similar players."""
    OUTPUT_DIR.mkdir(exist_ok=True)

    mask = stats["name"].str.contains(player_name, case=False, na=False)
    if stats[mask].empty:
        print(f"  Player not found: '{player_name}'")
        return

    player = stats[mask].iloc[0]
    similar = find_similar_players(stats, player_name, n=n)

    if similar.empty:
        return

    names = similar["name"].tolist()
    scores = similar["similarity_pct"].tolist()
    teams  = similar["team"].tolist()

    fig, ax = plt.subplots(figsize=(9, 5))
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")

    colours = plt.cm.YlGn(np.linspace(0.4, 0.9, len(names)))
    bars = ax.barh(range(len(names)), scores, color=colours,
                   edgecolor="#333", height=0.6)

    # Labels on bars
    for i, (bar, score, team) in enumerate(zip(bars, scores, teams)):
        ax.text(score + 0.3, i, f"{score}%  ({team})",
                va="center", ha="left", color="white", fontsize=8)

    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, color="white", fontsize=9)
    ax.set_xlabel("Similarity Score (%)", color="white", fontsize=9)
    ax.set_xlim(0, 115)
    ax.tick_params(colors="white")
    ax.spines["bottom"].set_color("#444")
    ax.spines["left"].set_color("#444")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.xaxis.label.set_color("white")

    title = (
        f"Players Most Similar to {player['name']}\n"
        f"{player['team']}  ·  {player['position_group']}"
    )
    fig.text(0.5, 0.97, title, ha="center", va="top",
             color="white", fontsize=11, fontweight="bold")
    ax.invert_yaxis()

    plt.tight_layout()

    if save:
        safe_name = player["name"].replace(" ", "_").lower()
        filepath = OUTPUT_DIR / f"similarity_{safe_name}.png"
        plt.savefig(filepath, dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        print(f"  Saved: {filepath}")
    plt.show()
    plt.close()


def interactive_similarity(stats: pd.DataFrame) -> None:
    print("\n── Player Similarity Finder ──────────────────────────")
    name = input("  Find players similar to: ").strip()
    if not name:
        return

    try:
        n = int(input("  How many similar players? (default 5): ").strip() or "5")
    except ValueError:
        n = 5

    pos_str = input(
        "  Restrict to same position group? (y/n, default y): "
    ).strip().lower()
    same_pos = pos_str != "n"

    print()
    results = find_similar_players(stats, name, n=n, same_position=same_pos)

    if results.empty:
        return

    print(f"\n  Top {n} players similar to '{name}':\n")
    with pd.option_context(
        "display.max_rows", 20,
        "display.max_columns", 15,
        "display.width", 140,
        "display.float_format", "{:.2f}".format,
    ):
        print(results.to_string(index=True))

    chart = input("\n  Show similarity bar chart? (y/n, default y): ").strip().lower()
    if chart != "n":
        draw_similarity_chart(stats, name, n=n)
