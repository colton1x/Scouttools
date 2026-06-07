# ⚽ Football Scouting Tool

Free web app powered by StatsBomb open data. No account needed.

## Deploy to Streamlit Cloud (free, public link)

### Step 1 — Upload to GitHub
1. Go to **github.com** and click **New repository**
2. Name it `scouting-tool`, set to Public, click Create
3. Click **uploading an existing file**
4. Drag in ALL these files:
   - `app.py`
   - `data.py`
   - `charts.py`
   - `transfermarkt.py`
   - `requirements.txt`
   - `.streamlit/config.toml`
5. Click **Commit changes**

### Step 2 — Deploy on Streamlit Cloud
1. Go to **share.streamlit.io**
2. Sign in with your GitHub account
3. Click **New app**
4. Select your `scouting-tool` repo
5. Main file path: `app.py`
6. Click **Deploy**

Your app will be live at something like:
`https://yourname-scouting-tool-app-xxxx.streamlit.app`

Takes about 2 minutes to build first time.

---

## Run locally (optional)

```bash
pip install streamlit pandas matplotlib numpy scipy plotly beautifulsoup4 requests
streamlit run app.py
```

---

## Features

- **Search** — filter by position, stats, sort by any metric
- **Compare** — side-by-side with green/red highlighting
- **Radar** — percentile spider chart, overlay two players
- **Shot Map** — interactive, sized + coloured by xG
- **Heatmap** — kernel density map of player positions
- **Similarity** — find 5 most statistically similar players
- **Transfermarkt** — market value, age, contract expiry

## Data

Free StatsBomb open data from GitHub. Includes La Liga, Premier League,
Champions League, Women's Super League, World Cup and more.
Full list: https://github.com/statsbomb/open-data
