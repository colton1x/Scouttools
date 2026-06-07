"""
charts.py  —  All interactive Plotly charts for the scouting tool
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from scipy.ndimage import gaussian_filter

PITCH_LENGTH = 120
PITCH_WIDTH  = 80

BG      = "#0a0a0f"
BG2     = "#13131a"
GREEN   = "#00ff87"
RED     = "#ff4b4b"
BLUE    = "#4b9fff"
YELLOW  = "#ffd700"
TEXT    = "#e8e8f0"
MUTED   = "#666680"

RADAR_METRICS = {
    "Attacker":   [("goals","Goals"),("xg","xG"),("xg_per90","xG/90"),
                   ("shots_per90","Shots/90"),("assists","Assists"),
                   ("key_passes","Key Passes"),("dribbles_won","Dribbles Won"),
                   ("progressive_passes","Prog Passes")],
    "Midfielder": [("progressive_passes","Prog Passes"),("pass_accuracy","Pass Acc%"),
                   ("key_passes","Key Passes"),("assists","Assists"),
                   ("pressures_per90","Pressures/90"),("tackles","Tackles"),
                   ("carries","Carries"),("xg","xG")],
    "Defender":   [("tackles","Tackles"),("interceptions","Interceptions"),
                   ("pressures_per90","Pressures/90"),("pass_accuracy","Pass Acc%"),
                   ("progressive_passes","Prog Passes"),("ball_receipts","Ball Receipts"),
                   ("carries","Carries"),("dribbles_won","Dribbles Won")],
    "GK":         [("passes","Passes"),("pass_accuracy","Pass Acc%"),
                   ("ball_receipts","Ball Receipts"),("carries","Carries"),
                   ("progressive_passes","Prog Passes"),("pressures","Pressures"),
                   ("matches","Matches"),("tackles","Tackles")],
}

SIMILARITY_METRICS = {
    "Attacker":   ["xg_per90","shots_per90","goals","assists","key_passes",
                   "dribbles_won","progressive_passes","pass_accuracy"],
    "Midfielder": ["progressive_passes","pass_accuracy","key_passes","assists",
                   "pressures_per90","tackles","carries","xg_per90"],
    "Defender":   ["tackles","interceptions","pressures_per90","pass_accuracy",
                   "progressive_passes","ball_receipts","carries"],
    "GK":         ["passes","pass_accuracy","ball_receipts","carries","progressive_passes"],
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _layout(fig, title="", height=500):
    fig.update_layout(
        title=dict(text=title, font=dict(color=TEXT, size=15), x=0.5),
        paper_bgcolor=BG, plot_bgcolor=BG2,
        font=dict(color=TEXT, family="monospace"),
        height=height,
        margin=dict(l=20, r=20, t=50, b=20),
    )
    return fig


def _percentile(series, value):
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if len(clean) == 0:
        return 50.0
    return float((clean < value).sum() / len(clean) * 100)


def _pitch_shapes():
    """Return Plotly shapes for a full pitch."""
    W, L = PITCH_WIDTH, PITCH_LENGTH
    shapes = [
        # Outline
        dict(type="rect", x0=0, y0=0, x1=L, y1=W,
             line=dict(color="white", width=2), fillcolor="rgba(0,0,0,0)"),
        # Halfway line
        dict(type="line", x0=L/2, y0=0, x1=L/2, y1=W,
             line=dict(color="white", width=1)),
        # Centre circle
        dict(type="circle", x0=L/2-9.15, y0=W/2-9.15,
             x1=L/2+9.15, y1=W/2+9.15,
             line=dict(color="white", width=1), fillcolor="rgba(0,0,0,0)"),
        # Left pen area
        dict(type="rect", x0=0, y0=W/2-20, x1=18, y1=W/2+20,
             line=dict(color="white", width=1), fillcolor="rgba(0,0,0,0)"),
        # Right pen area
        dict(type="rect", x0=L-18, y0=W/2-20, x1=L, y1=W/2+20,
             line=dict(color="white", width=1), fillcolor="rgba(0,0,0,0)"),
        # Left 6yd
        dict(type="rect", x0=0, y0=W/2-9.16, x1=6, y1=W/2+9.16,
             line=dict(color="white", width=1), fillcolor="rgba(0,0,0,0)"),
        # Right 6yd
        dict(type="rect", x0=L-6, y0=W/2-9.16, x1=L, y1=W/2+9.16,
             line=dict(color="white", width=1), fillcolor="rgba(0,0,0,0)"),
    ]
    return shapes


# ── Radar Chart ───────────────────────────────────────────────────────────────

def radar_chart(stats: pd.DataFrame, player1: str, player2: str = None):
    p1 = stats[stats["name"] == player1].iloc[0]
    pos = p1["position_group"]
    metrics = RADAR_METRICS.get(pos, RADAR_METRICS["Midfielder"])
    peers = stats[stats["position_group"] == pos]

    labels = [m[1] for m in metrics]
    p1_vals = [_percentile(peers[m[0]], float(p1.get(m[0], 0) or 0))
               for m in metrics]

    fig = go.Figure()

    fig.add_trace(go.Scatterpolar(
        r=p1_vals + [p1_vals[0]],
        theta=labels + [labels[0]],
        fill="toself",
        fillcolor=f"rgba(0,255,135,0.15)",
        line=dict(color=GREEN, width=2),
        name=player1,
        hovertemplate="<b>%{theta}</b><br>Percentile: %{r:.0f}<extra></extra>",
    ))

    if player2 and player2 != "None":
        p2_rows = stats[stats["name"] == player2]
        if not p2_rows.empty:
            p2 = p2_rows.iloc[0]
            p2_vals = [_percentile(peers[m[0]], float(p2.get(m[0], 0) or 0))
                       for m in metrics]
            fig.add_trace(go.Scatterpolar(
                r=p2_vals + [p2_vals[0]],
                theta=labels + [labels[0]],
                fill="toself",
                fillcolor="rgba(255,75,75,0.15)",
                line=dict(color=RED, width=2),
                name=player2,
                hovertemplate="<b>%{theta}</b><br>Percentile: %{r:.0f}<extra></extra>",
            ))

    fig.update_layout(
        polar=dict(
            bgcolor=BG2,
            radialaxis=dict(visible=True, range=[0, 100],
                            tickfont=dict(color=MUTED, size=8),
                            gridcolor="#2a2a3a", linecolor="#2a2a3a"),
            angularaxis=dict(tickfont=dict(color=TEXT, size=10),
                             gridcolor="#2a2a3a", linecolor="#2a2a3a"),
        ),
        paper_bgcolor=BG,
        font=dict(color=TEXT, family="monospace"),
        legend=dict(bgcolor=BG2, bordercolor="#333", font=dict(color=TEXT)),
        title=dict(
            text=f"{player1}" + (f"  vs  {player2}" if player2 and player2 != "None" else "")
                 + f"<br><sup style='color:{MUTED}'>{pos} · Percentile vs peers</sup>",
            font=dict(color=TEXT, size=14), x=0.5,
        ),
        height=520,
        margin=dict(l=60, r=60, t=80, b=40),
    )
    return fig


# ── Shot Map ──────────────────────────────────────────────────────────────────

def shot_map(events: pd.DataFrame, player_name: str):
    pe = events[events["player.name"] == player_name]
    shots = pe[pe["type.name"] == "Shot"].copy()

    if shots.empty:
        return None

    shots["x"] = shots["location"].apply(
        lambda l: l[0] if isinstance(l, list) else None)
    shots["y"] = shots["location"].apply(
        lambda l: l[1] if isinstance(l, list) else None)
    shots = shots.dropna(subset=["x", "y"])

    if "shot.statsbomb_xg" in shots.columns:
        shots["xg"] = pd.to_numeric(shots["shot.statsbomb_xg"], errors="coerce").fillna(0.05)
    else:
        shots["xg"] = 0.05

    if "shot.outcome.name" in shots.columns:
        shots["outcome"] = shots["shot.outcome.name"]
        shots["goal"] = shots["outcome"] == "Goal"
    else:
        shots["outcome"] = "Unknown"
        shots["goal"] = False

    goals     = shots[shots["goal"]]
    non_goals = shots[~shots["goal"]]

    fig = go.Figure()

    # Pitch background
    fig.add_shape(dict(type="rect", x0=60, y0=0, x1=120, y1=80,
                       fillcolor="#1a472a", line=dict(color="#1a472a")))

    for s in _pitch_shapes():
        # Only right half
        fig.add_shape(s)

    # Non-goals
    if not non_goals.empty:
        fig.add_trace(go.Scatter(
            x=non_goals["x"], y=non_goals["y"],
            mode="markers",
            marker=dict(
                size=non_goals["xg"] * 40 + 8,
                color=non_goals["xg"],
                colorscale="RdYlGn_r",
                cmin=0, cmax=0.5,
                opacity=0.8,
                line=dict(color="white", width=1),
                colorbar=dict(title="xG", tickfont=dict(color=TEXT),
                              titlefont=dict(color=TEXT)),
            ),
            text=non_goals.apply(
                lambda r: f"{r['outcome']}<br>xG: {r['xg']:.3f}", axis=1),
            hovertemplate="<b>%{text}</b><extra></extra>",
            name="Shot",
        ))

    # Goals
    if not goals.empty:
        fig.add_trace(go.Scatter(
            x=goals["x"], y=goals["y"],
            mode="markers",
            marker=dict(
                size=goals["xg"] * 50 + 14,
                symbol="star",
                color=YELLOW,
                opacity=1.0,
                line=dict(color="white", width=1.5),
            ),
            text=goals.apply(lambda r: f"GOAL<br>xG: {r['xg']:.3f}", axis=1),
            hovertemplate="<b>%{text}</b><extra></extra>",
            name="Goal",
        ))

    n_goals = int(goals.shape[0])
    n_shots = int(shots.shape[0])
    total_xg = float(shots["xg"].sum())
    overperf = n_goals - total_xg

    fig.update_layout(
        title=dict(
            text=f"{player_name} — Shot Map<br>"
                 f"<sup style='color:{MUTED}'>"
                 f"{n_shots} shots · {n_goals} goals · "
                 f"{total_xg:.2f} xG · {overperf:+.2f} vs xG</sup>",
            font=dict(color=TEXT, size=14), x=0.5,
        ),
        paper_bgcolor=BG, plot_bgcolor="#1a472a",
        font=dict(color=TEXT, family="monospace"),
        xaxis=dict(range=[58, 122], showgrid=False, zeroline=False,
                   showticklabels=False),
        yaxis=dict(range=[-2, 82], showgrid=False, zeroline=False,
                   showticklabels=False, scaleanchor="x", scaleratio=1),
        legend=dict(bgcolor=BG2, bordercolor="#333", font=dict(color=TEXT)),
        height=480,
        margin=dict(l=10, r=10, t=80, b=10),
        shapes=_pitch_shapes(),
    )
    return fig


# ── Heatmap ───────────────────────────────────────────────────────────────────

def position_heatmap(events: pd.DataFrame, player_name: str,
                     event_types: list = None):
    pe = events[events["player.name"] == player_name].copy()
    if event_types:
        pe = pe[pe["type.name"].isin(event_types)]

    pe["x"] = pe["location"].apply(
        lambda l: l[0] if isinstance(l, list) and len(l) >= 2 else None)
    pe["y"] = pe["location"].apply(
        lambda l: l[1] if isinstance(l, list) and len(l) >= 2 else None)
    pe = pe.dropna(subset=["x", "y"])

    if pe.empty:
        return None

    xs = pe["x"].astype(float).values
    ys = pe["y"].astype(float).values

    heatmap, xedges, yedges = np.histogram2d(
        xs, ys, bins=[60, 40],
        range=[[0, PITCH_LENGTH], [0, PITCH_WIDTH]])
    heatmap = gaussian_filter(heatmap.T, sigma=2.5)

    fig = go.Figure()

    # Green pitch base
    fig.add_shape(dict(type="rect", x0=0, y0=0, x1=120, y1=80,
                       fillcolor="#1a472a", line=dict(color="#1a472a"),
                       layer="below"))

    fig.add_trace(go.Heatmap(
        z=heatmap,
        x=np.linspace(0, PITCH_LENGTH, 60),
        y=np.linspace(0, PITCH_WIDTH, 40),
        colorscale=[
            [0.00, "rgba(0,0,0,0)"],
            [0.15, "rgba(26,26,110,0.6)"],
            [0.40, "rgba(0,102,204,0.7)"],
            [0.65, "rgba(255,204,0,0.8)"],
            [1.00, "rgba(204,0,0,0.9)"],
        ],
        showscale=True,
        colorbar=dict(title="Density", tickfont=dict(color=TEXT),
                      titlefont=dict(color=TEXT)),
        hovertemplate="Density: %{z:.1f}<extra></extra>",
        zsmooth="best",
    ))

    n_events = len(pe)
    et_label = ", ".join(event_types) if event_types else "All events"

    fig.update_layout(
        title=dict(
            text=f"{player_name} — Position Heatmap<br>"
                 f"<sup style='color:{MUTED}'>{n_events} events · {et_label}</sup>",
            font=dict(color=TEXT, size=14), x=0.5,
        ),
        paper_bgcolor=BG, plot_bgcolor="#1a472a",
        font=dict(color=TEXT, family="monospace"),
        xaxis=dict(range=[-2, 122], showgrid=False, zeroline=False,
                   showticklabels=False),
        yaxis=dict(range=[-2, 82], showgrid=False, zeroline=False,
                   showticklabels=False, scaleanchor="x", scaleratio=1),
        height=460,
        margin=dict(l=10, r=10, t=80, b=10),
        shapes=_pitch_shapes(),
    )
    return fig


# ── Similarity Bar Chart ──────────────────────────────────────────────────────

def similarity_chart(stats: pd.DataFrame, player_name: str, n: int = 5):
    mask = stats["name"] == player_name
    if not mask.any():
        return None, pd.DataFrame()

    player   = stats[mask].iloc[0]
    pos      = player["position_group"]
    metrics  = SIMILARITY_METRICS.get(pos, SIMILARITY_METRICS["Midfielder"])
    metrics  = [m for m in metrics if m in stats.columns]
    pool     = stats[(stats["position_group"] == pos) &
                     (stats["name"] != player_name) &
                     (stats["matches"] >= 3)].copy()

    if pool.empty or not metrics:
        return None, pd.DataFrame()

    pool_vals   = pool[metrics].fillna(0).astype(float)
    player_vals = pd.Series({m: float(player.get(m, 0) or 0) for m in metrics})

    combined  = pd.concat([pool_vals, player_vals.to_frame().T], ignore_index=True)
    col_min   = combined.min()
    col_range = (combined.max() - col_min).replace(0, 1)

    pool_norm   = (pool_vals - col_min) / col_range
    player_norm = ((player_vals - col_min) / col_range).values

    def cosine(row):
        a, b = row.values, player_norm
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        return float(np.dot(a, b) / (na * nb)) if na and nb else 0.0

    pool = pool.copy()
    pool["similarity"] = pool_norm.apply(cosine, axis=1)
    pool["similarity_pct"] = (pool["similarity"] * 100).round(1)
    results = pool.sort_values("similarity", ascending=False).head(n)

    # Chart
    names  = results["name"].tolist()
    scores = results["similarity_pct"].tolist()
    teams  = results["team"].tolist()

    colours = px.colors.sample_colorscale("YlGn", [s/100 for s in scores])

    fig = go.Figure(go.Bar(
        x=scores,
        y=[f"{n}<br><span style='color:{MUTED};font-size:10px'>{t}</span>"
           for n, t in zip(names, teams)],
        orientation="h",
        marker=dict(color=colours, line=dict(color="#333", width=1)),
        text=[f"{s}%" for s in scores],
        textposition="outside",
        textfont=dict(color=TEXT),
        hovertemplate="<b>%{y}</b><br>Similarity: %{x:.1f}%<extra></extra>",
    ))

    fig.update_layout(
        title=dict(
            text=f"Players Most Similar to {player_name}<br>"
                 f"<sup style='color:{MUTED}'>{pos} · cosine similarity</sup>",
            font=dict(color=TEXT, size=14), x=0.5,
        ),
        paper_bgcolor=BG, plot_bgcolor=BG2,
        font=dict(color=TEXT, family="monospace"),
        xaxis=dict(range=[0, 115], showgrid=False, zeroline=False,
                   tickfont=dict(color=MUTED)),
        yaxis=dict(showgrid=False, tickfont=dict(color=TEXT, size=11)),
        height=max(300, n * 70 + 100),
        margin=dict(l=20, r=80, t=80, b=20),
    )

    display_cols = ["name", "team", "position", "matches",
                    "goals", "xg", "assists", "key_passes",
                    "pass_accuracy", "tackles", "similarity_pct"]
    table = results[[c for c in display_cols if c in results.columns]].reset_index(drop=True)
    return fig, table
