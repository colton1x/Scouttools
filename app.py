"""
app.py  —  Football Scouting Tool
Run locally:  streamlit run app.py
Deploy free:  push to GitHub, connect at streamlit.io/cloud
"""

import streamlit as st
import pandas as pd

from data import get_competitions, build_player_stats, get_all_events
from charts import radar_chart, shot_map, position_heatmap, similarity_chart
from transfermarkt import get_tm_info

st.set_page_config(
    page_title="Scout Tool",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;600&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'Space Mono', monospace !important; }
.stApp { background-color: #0a0a0f; }
section[data-testid="stSidebar"] { background-color: #0d0d14; border-right: 1px solid #1e1e2e; }
.hero {
    background: linear-gradient(135deg, #0a0a0f 0%, #0d1a0d 50%, #0a0a0f 100%);
    border: 1px solid #1a3a1a; border-radius: 12px;
    padding: 2rem 2.5rem; margin-bottom: 1.5rem;
}
.hero h1 { font-family: 'Space Mono', monospace !important; font-size: 2rem; color: #00ff87; margin: 0 0 0.3rem 0; }
.hero p { color: #666680; margin: 0; font-size: 0.9rem; }
.player-badge {
    background: linear-gradient(135deg, #13131a, #0d1a0d);
    border: 1px solid #1e3a1e; border-radius: 10px;
    padding: 1.2rem 1.5rem; margin-bottom: 1rem;
}
.player-badge .pname { font-family: 'Space Mono', monospace; font-size: 1.3rem; color: #00ff87; margin-bottom: 0.2rem; }
.player-badge .pmeta { color: #666680; font-size: 0.82rem; }
.tm-card {
    background: #13131a; border: 1px solid #1e1e2e;
    border-left: 3px solid #00ff87; border-radius: 8px;
    padding: 1.2rem 1.5rem;
}
.tm-row { display: flex; justify-content: space-between; padding: 0.3rem 0; border-bottom: 1px solid #1e1e2e; }
.tm-row:last-child { border-bottom: none; }
.tm-label { color: #666680; font-size: 0.8rem; }
.tm-value { color: #e8e8f0; font-family: 'Space Mono', monospace; font-size: 0.85rem; }
.section-header {
    display: flex; align-items: center; gap: 0.8rem;
    margin: 1.5rem 0 1rem 0; padding-bottom: 0.5rem;
    border-bottom: 1px solid #1e1e2e;
}
.section-header span { font-family: 'Space Mono', monospace; color: #00ff87; font-size: 0.7rem; letter-spacing: 2px; text-transform: uppercase; }
.no-data { text-align: center; padding: 3rem; color: #333344; font-family: 'Space Mono', monospace; font-size: 0.85rem; }
.stTabs [data-baseweb="tab-list"] { background-color: #13131a; border-radius: 8px; gap: 2px; }
.stTabs [data-baseweb="tab"] { color: #666680; font-family: 'Space Mono', monospace; font-size: 0.75rem; }
.stTabs [aria-selected="true"] { color: #00ff87 !important; background-color: #1e1e2e !important; }
.stButton > button {
    background: #0d1a0d; border: 1px solid #00ff87; color: #00ff87;
    font-family: 'Space Mono', monospace; font-size: 0.75rem;
    letter-spacing: 1px; border-radius: 6px; transition: all 0.2s;
}
.stButton > button:hover { background: #00ff87; color: #0a0a0f; }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "stats"      not in st.session_state: st.session_state.stats      = None
if "events"     not in st.session_state: st.session_state.events     = None
if "comp_label" not in st.session_state: st.session_state.comp_label = ""

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="hero" style="padding:1.2rem"><h1 style="font-size:1.3rem">⚽ SCOUT</h1><p>StatsBomb open data · Free</p></div>', unsafe_allow_html=True)

    try:
        comps = get_competitions()
        comps["label"] = comps["competition_name"] + " — " + comps["season_name"]
        comp_options   = sorted(comps["label"].tolist())
        selected_label = st.selectbox("Competition & season", comp_options)
        selected_row   = comps[comps["label"] == selected_label].iloc[0]
        comp_id        = int(selected_row["competition_id"])
        season_id      = int(selected_row["season_id"])
    except Exception as e:
        st.error(f"Could not load competitions: {e}")
        st.stop()

    if st.button("⚡ Load Data", use_container_width=True):
        with st.spinner("Fetching from StatsBomb..."):
            try:
                stats  = build_player_stats(comp_id, season_id)
                events = get_all_events(comp_id, season_id)
                st.session_state.stats      = stats
                st.session_state.events     = events
                st.session_state.comp_label = selected_label
                st.success(f"✓ {len(stats)} players loaded")
            except Exception as e:
                st.error(f"Error: {e}")

    if st.session_state.comp_label:
        st.caption(f"Loaded: {st.session_state.comp_label}")
    st.caption("Free StatsBomb data · No account needed")

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>⚽ Football Scouting Tool</h1>
  <p>Search · Compare · Radar · Shot Map · Heatmap · Similarity · Transfermarkt</p>
</div>
""", unsafe_allow_html=True)

if st.session_state.stats is None:
    st.markdown('<div class="no-data"><div style="font-size:3rem;margin-bottom:1rem">📡</div><div>Pick a competition in the sidebar and click <strong>Load Data</strong></div><div style="margin-top:0.5rem;color:#222233">First load ~1-2 min · Cached after that</div></div>', unsafe_allow_html=True)
    st.stop()

stats  = st.session_state.stats
events = st.session_state.events
all_names = sorted(stats["name"].dropna().unique().tolist())

tab_search, tab_compare, tab_radar, tab_shots, tab_heat, tab_sim, tab_tm = st.tabs([
    "🔍 Search", "⚖️ Compare", "🕸 Radar",
    "🎯 Shot Map", "🌡 Heatmap", "🔗 Similarity", "💶 Transfermarkt"
])

# ── SEARCH ────────────────────────────────────────────────────────────────────
with tab_search:
    st.markdown('<div class="section-header"><span>Filter Players</span></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        pos_opts = ["All"] + sorted(stats["position_group"].dropna().unique().tolist())
        pos_filter = st.selectbox("Position group", pos_opts)
    with c2:
        min_matches = st.slider("Min matches", 1, 20, 3)
    with c3:
        sort_cols = ["goals","xg","xg_per90","assists","key_passes","shots_per90",
                     "pass_accuracy","progressive_passes","pressures_per90","tackles","interceptions","dribbles_won"]
        sort_by = st.selectbox("Sort by", sort_cols)

    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1: min_goals = st.number_input("Min goals",    0, 100, 0)
    with fc2: min_xg    = st.number_input("Min xG",       0.0, 50.0, 0.0, step=0.5)
    with fc3: min_ast   = st.number_input("Min assists",  0, 50, 0)
    with fc4: min_pa    = st.number_input("Min pass acc%", 0, 100, 0)

    df = stats.copy()
    if pos_filter != "All":
        df = df[df["position_group"] == pos_filter]
    df = df[(df["matches"] >= min_matches) & (df["goals"] >= min_goals) &
            (df["xg"] >= min_xg) & (df["assists"] >= min_ast) &
            (df["pass_accuracy"] >= min_pa)]
    df = df.sort_values(sort_by, ascending=False).reset_index(drop=True)

    st.markdown(f"**{len(df)} players found**")
    disp_cols = ["name","team","position","matches","goals","xg","xg_per90",
                 "assists","key_passes","pass_accuracy","progressive_passes",
                 "shots_per90","pressures_per90","tackles","interceptions"]
    show_df = df[[c for c in disp_cols if c in df.columns]].copy()
    show_df.columns = [c.replace("_"," ").title() for c in show_df.columns]
    st.dataframe(show_df, use_container_width=True, height=520, hide_index=True)

# ── COMPARE ───────────────────────────────────────────────────────────────────
with tab_compare:
    st.markdown('<div class="section-header"><span>Compare Players</span></div>', unsafe_allow_html=True)
    cc1, cc2, cc3 = st.columns(3)
    with cc1: p1 = st.selectbox("Player 1", ["—"] + all_names, key="cp1")
    with cc2: p2 = st.selectbox("Player 2", ["—"] + all_names, key="cp2")
    with cc3: p3 = st.selectbox("Player 3 (optional)", ["—"] + all_names, key="cp3")

    selected = [p for p in [p1, p2, p3] if p != "—"]
    if len(selected) < 2:
        st.markdown('<div class="no-data">Select at least 2 players above</div>', unsafe_allow_html=True)
    else:
        compare_metrics = [
            ("goals","Goals"),("xg","xG"),("xg_per90","xG/90"),
            ("assists","Assists"),("key_passes","Key Passes"),
            ("shots","Shots"),("shots_per90","Shots/90"),
            ("passes","Passes"),("pass_accuracy","Pass Acc%"),
            ("progressive_passes","Prog Passes"),("carries","Carries"),
            ("dribbles_won","Dribbles Won"),("pressures","Pressures"),
            ("pressures_per90","Pressures/90"),("tackles","Tackles"),
            ("interceptions","Interceptions"),("matches","Matches"),
        ]
        rows = {}
        for pname in selected:
            row = stats[stats["name"] == pname]
            if not row.empty:
                rows[pname] = row.iloc[0]

        if rows:
            badge_cols = st.columns(len(rows))
            for i, (pname, pdata) in enumerate(rows.items()):
                with badge_cols[i]:
                    st.markdown(f'<div class="player-badge"><div class="pname">{pname}</div><div class="pmeta">{pdata["team"]} · {pdata["position"]}</div></div>', unsafe_allow_html=True)

            table_data = {"Metric": [m[1] for m in compare_metrics]}
            for pname, pdata in rows.items():
                table_data[pname] = []
                for col, _ in compare_metrics:
                    val = pdata.get(col, 0)
                    table_data[pname].append(f"{val:.2f}" if isinstance(val, float) else str(int(val) if val else 0))

            compare_df = pd.DataFrame(table_data)

            def highlight_best(row):
                styles = [""] * len(row)
                try:
                    pnames = list(rows.keys())
                    vals = [float(row[p]) for p in pnames]
                    max_v, min_v = max(vals), min(vals)
                    for p in pnames:
                        v = float(row[p])
                        idx = compare_df.columns.get_loc(p)
                        if v == max_v and max_v != min_v:
                            styles[idx] = "background-color: rgba(0,255,135,0.15); color: #00ff87"
                        elif v == min_v and max_v != min_v:
                            styles[idx] = "background-color: rgba(255,75,75,0.1); color: #ff4b4b"
                except Exception:
                    pass
                return styles

            st.dataframe(compare_df.style.apply(highlight_best, axis=1),
                         use_container_width=True, hide_index=True, height=600)
            st.caption("🟢 Best  🔴 Lowest")

# ── RADAR ─────────────────────────────────────────────────────────────────────
with tab_radar:
    st.markdown('<div class="section-header"><span>Radar Chart</span></div>', unsafe_allow_html=True)
    rc1, rc2 = st.columns(2)
    with rc1: r_p1 = st.selectbox("Player",                    all_names,           key="rp1")
    with rc2: r_p2 = st.selectbox("Compare with (optional)", ["None"] + all_names,  key="rp2")

    if r_p1:
        p1d = stats[stats["name"] == r_p1].iloc[0]
        st.markdown(f'<div class="player-badge"><div class="pname">{r_p1}</div><div class="pmeta">{p1d["team"]} · {p1d["position"]} · {p1d["matches"]}mp · {p1d["goals"]}G {p1d["assists"]}A</div></div>', unsafe_allow_html=True)
        fig = radar_chart(stats, r_p1, r_p2 if r_p2 != "None" else None)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Percentile rank vs players in same position group")

# ── SHOT MAP ──────────────────────────────────────────────────────────────────
with tab_shots:
    st.markdown('<div class="section-header"><span>Shot Map</span></div>', unsafe_allow_html=True)
    if "player.name" in events.columns:
        shot_players = sorted(events[events["type.name"] == "Shot"]["player.name"].dropna().unique().tolist())
        if shot_players:
            sm_player = st.selectbox("Player", shot_players, key="sm_p")
            if sm_player:
                fig = shot_map(events, sm_player)
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
                    st.caption("⭐ Goal · Circle size = xG · Colour: green=low xG, red=high xG")

# ── HEATMAP ───────────────────────────────────────────────────────────────────
with tab_heat:
    st.markdown('<div class="section-header"><span>Position Heatmap</span></div>', unsafe_allow_html=True)
    if "player.name" in events.columns:
        heat_players = sorted(events["player.name"].dropna().unique().tolist())
        hc1, hc2 = st.columns([2, 1])
        with hc1: hm_player = st.selectbox("Player", heat_players, key="hm_p")
        with hc2:
            et_map = {
                "All on-ball events":          None,
                "Passes only":                 ["Pass"],
                "Carries only":                ["Carry"],
                "Shots only":                  ["Shot"],
                "Passes + Carries + Receipts": ["Pass","Carry","Ball Receipt*"],
            }
            et_choice = st.selectbox("Event type", list(et_map.keys()))
        if hm_player:
            fig = position_heatmap(events, hm_player, et_map[et_choice])
            if fig:
                st.plotly_chart(fig, use_container_width=True)

# ── SIMILARITY ────────────────────────────────────────────────────────────────
with tab_sim:
    st.markdown('<div class="section-header"><span>Similar Players</span></div>', unsafe_allow_html=True)
    st.caption("Cosine similarity on normalised stats — great for finding cheaper alternatives")
    sc1, sc2 = st.columns([2, 1])
    with sc1: sim_player = st.selectbox("Find players similar to", all_names, key="sim_p")
    with sc2: sim_n = st.slider("Results", 3, 15, 5)

    if sim_player:
        p_data = stats[stats["name"] == sim_player]
        if not p_data.empty:
            p = p_data.iloc[0]
            st.markdown(f'<div class="player-badge"><div class="pname">{sim_player}</div><div class="pmeta">{p["team"]} · {p["position_group"]} · {p["matches"]}mp · {p["goals"]}G · {p["xg"]:.1f}xG · {p["assists"]}A</div></div>', unsafe_allow_html=True)
        fig, table = similarity_chart(stats, sim_player, n=sim_n)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
            if not table.empty:
                table.columns = [c.replace("_"," ").title() for c in table.columns]
                st.dataframe(table, use_container_width=True, hide_index=True)
        else:
            st.info("Not enough data.")

# ── TRANSFERMARKT ─────────────────────────────────────────────────────────────
with tab_tm:
    st.markdown('<div class="section-header"><span>Transfermarkt Lookup</span></div>', unsafe_allow_html=True)
    st.caption("Scrapes market value, age, nationality and contract info from Transfermarkt")
    tc1, tc2 = st.columns([3, 1])
    with tc1: tm_name = st.text_input("Player name", placeholder="e.g. Pedri")
    with tc2:
        st.markdown("<br>", unsafe_allow_html=True)
        tm_btn = st.button("🔍 Search", use_container_width=True)

    if tm_btn and tm_name:
        with st.spinner(f"Searching Transfermarkt..."):
            info = get_tm_info(tm_name)
        if info:
            c1, c2 = st.columns([1, 1])
            with c1:
                st.markdown(f"""
                <div class="tm-card">
                    <div class="tm-row"><span class="tm-label">Name</span><span class="tm-value">{info.get('name','N/A')}</span></div>
                    <div class="tm-row"><span class="tm-label">Age</span><span class="tm-value">{info.get('age','N/A')}</span></div>
                    <div class="tm-row"><span class="tm-label">Nationality</span><span class="tm-value">{info.get('nationality','N/A')}</span></div>
                    <div class="tm-row"><span class="tm-label">Market Value</span><span class="tm-value" style="color:#00ff87">{info.get('market_value','N/A')}</span></div>
                    <div class="tm-row"><span class="tm-label">Contract Expires</span><span class="tm-value">{info.get('contract_expires','N/A')}</span></div>
                </div>""", unsafe_allow_html=True)
            with c2:
                if info.get("profile_url"):
                    st.markdown(f"[View on Transfermarkt ↗]({info['profile_url']})")
                st.caption("Data from Transfermarkt. May vary by name spelling.")
