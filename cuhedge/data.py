"""Downloads into data/ (not committed), with a SHA-256 manifest, and loaders for the monthly panel.

Sources: World Bank Commodity Price Data (Pink Sheet), monthly LME copper in USD/t; NBP table A, daily USD/PLN.
Hand-collected KGHM hedge positions live in inputs/kghm_positions.csv (see DETAILS.md for the schema).
"""

from __future__ import annotations

import hashlib
import io
import json
import time
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from .config import DATA, INPUTS

WORLD_BANK_URL = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/"
                  "CMO-Historical-Data-Monthly.xlsx")
NBP_URL = "https://api.nbp.pl/api/exchangerates/rates/a/usd/{start}/{end}/?format=json"
NBP_FIRST = date(2002, 1, 2)
MANIFEST = DATA / "manifest.json"
USER_AGENT = "cuhedge research code (github.com/piotr-malysz)"

POSITION_COLUMNS = ["report", "as_of", "settle_from", "settle_to", "underlying", "structure", "leg", "side",
                    "strike", "volume", "unit", "source"]


def _get(url: str, tries: int = 4) -> bytes:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # transient server errors happen; back off and retry
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"download failed: {url}: {last}")


def _record(name: str, url: str, blob: bytes) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    man = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    man[name] = {"url": url, "sha256": hashlib.sha256(blob).hexdigest(), "bytes": len(blob),
                 "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    MANIFEST.write_text(json.dumps(man, indent=2, sort_keys=True))


def _cached(name: str, url: str, refresh: bool) -> bytes:
    path = DATA / name
    if path.exists() and not refresh:
        return path.read_bytes()
    blob = _get(url)
    DATA.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)
    _record(name, url, blob)
    return blob


def parse_world_bank(blob: bytes, column: str = "Copper") -> pd.Series:
    raw = pd.read_excel(io.BytesIO(blob), sheet_name="Monthly Prices", header=None)
    header = raw.iloc[4].astype(str).str.strip()
    hits = [i for i, h in enumerate(header) if h == column]
    if len(hits) != 1:
        raise ValueError(f"expected one '{column}' column, found {len(hits)}")
    body = raw.iloc[6:, [0, hits[0]]].dropna()
    body = body[body[0].astype(str).str.match(r"^\d{4}M\d{2}$")]
    idx = pd.PeriodIndex([pd.Period(f"{s[:4]}-{s[5:]}", "M") for s in body[0].astype(str)])
    return pd.Series(pd.to_numeric(body[hits[0]], errors="coerce").to_numpy(), index=idx, name="copper_usd").dropna()


def load_copper(refresh: bool = False) -> pd.Series:
    """Monthly average LME copper (grade A, cash), USD per tonne."""
    return parse_world_bank(_cached("worldbank_cmo_monthly.xlsx", WORLD_BANK_URL, refresh))


def parse_nbp(blob: bytes) -> pd.Series:
    rates = json.loads(blob)["rates"]
    return pd.Series({pd.Timestamp(r["effectiveDate"]): float(r["mid"]) for r in rates}, name="usdpln")


def load_usdpln_daily(refresh: bool = False, until: date | None = None) -> pd.Series:
    """NBP table A mid rates, one request per calendar year (the API allows at most 367 days)."""
    until = until or date.today()
    parts = []
    for year in range(NBP_FIRST.year, until.year + 1):
        start = max(date(year, 1, 1), NBP_FIRST)
        end = min(date(year, 12, 31), until)
        name = f"nbp_usd_{year}.json"
        # The current year is fetched again on refresh; closed years are kept.
        blob = _cached(name, NBP_URL.format(start=start, end=end), refresh and year == until.year)
        parts.append(parse_nbp(blob))
    return pd.concat(parts).sort_index()


def monthly_panel(refresh: bool = False) -> pd.DataFrame:
    """Monthly copper in USD/t, average USD/PLN and copper in PLN/t (USD average times NBP average, as the tax act)."""
    cu = load_copper(refresh)
    fx = load_usdpln_daily(refresh)
    fxm = fx.groupby(fx.index.to_period("M")).mean().rename("usdpln")
    df = pd.concat([cu, fxm], axis=1).dropna()
    df["copper_pln"] = df["copper_usd"] * df["usdpln"]
    df.index.name = "month"
    return df


def load_positions(path: Path = INPUTS / "kghm_positions.csv") -> pd.DataFrame:
    """Hand-collected hedge positions, one row per option leg or forward, as disclosed in KGHM's reports."""
    df = pd.read_csv(path, comment="#")
    missing = [c for c in POSITION_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"positions file lacks columns {missing}")
    for c in ("as_of", "settle_from", "settle_to"):
        df[c] = pd.to_datetime(df[c])
    bad = df[~df["leg"].isin(["put", "call", "forward"]) | ~df["side"].isin(["bought", "sold"])]
    if len(bad):
        raise ValueError(f"unknown leg or side in rows {list(bad.index)}")
    if (df["settle_to"] < df["settle_from"]).any():
        raise ValueError("settle_to before settle_from")
    return df
