"""
transfermarkt.py  —  Scrape player market value, age, contract from Transfermarkt
"""

import urllib.request
import urllib.parse
import re
import time
import streamlit as st

try:
    from bs4 import BeautifulSoup
    BS4_OK = True
except ImportError:
    BS4_OK = False

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}
TM_BASE = "https://www.transfermarkt.com"


def _get(url: str):
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception:
        return None


@st.cache_data(ttl=86400, show_spinner=False)
def get_tm_info(player_name: str) -> dict:
    empty = {"name": player_name, "age": "N/A", "nationality": "N/A",
             "market_value": "N/A", "contract_expires": "N/A",
             "profile_url": None}

    if not BS4_OK:
        empty["error"] = "Install beautifulsoup4"
        return empty

    query = urllib.parse.quote(player_name)
    html  = _get(f"{TM_BASE}/schnellsuche/ergebnis/schnellsuche?query={query}")
    if not html:
        return empty

    soup   = BeautifulSoup(html, "html.parser")
    tables = soup.find_all("table", {"class": "items"})

    row = None
    for table in tables:
        rows = table.find_all("tr", {"class": ["odd", "even"]})
        if rows:
            row = rows[0]
            break

    if not row:
        return empty

    try:
        cells    = row.find_all("td")
        link_tag = cells[0].find("a") if cells else None
        name     = link_tag.get_text(strip=True) if link_tag else player_name
        url      = TM_BASE + link_tag["href"] if link_tag else None

        age = "N/A"
        for cell in cells:
            t = cell.get_text(strip=True)
            if re.match(r"^\d{2}$", t) and 15 <= int(t) <= 45:
                age = int(t)
                break

        mv = "N/A"
        for cell in cells:
            t = cell.get_text(strip=True)
            if "€" in t or "£" in t:
                mv = t
                break

        nat_img = row.find("img", {"class": "flaggenrahmen"})
        nat     = nat_img.get("title", "N/A") if nat_img else "N/A"

        result = {"name": name, "age": age, "nationality": nat,
                  "market_value": mv, "contract_expires": "N/A",
                  "profile_url": url}

        if url:
            time.sleep(0.4)
            profile = _get(url)
            if profile:
                psoup = BeautifulSoup(profile, "html.parser")
                for li in psoup.find_all("li", {"class": "data-header__label"}):
                    if "contract" in li.get_text(strip=True).lower():
                        span = li.find("span", {"class": "data-header__content"})
                        if span:
                            result["contract_expires"] = span.get_text(strip=True)
                mv_tag = psoup.find("a", {"class": "data-header__market-value-wrapper"})
                if mv_tag:
                    mv_text = mv_tag.get_text(strip=True).split("Last")[0].strip()
                    if mv_text:
                        result["market_value"] = mv_text

        return result
    except Exception:
        return empty
