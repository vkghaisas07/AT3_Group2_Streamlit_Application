# students/student_4_Yanichsa.py
from __future__ import annotations

import os
import datetime as dt
from typing import Dict, Any, Optional, Tuple

import requests
import pandas as pd
import streamlit as st

__all__ = ["solana_detail_page"]

# ---------- Config ----------
DEFAULT_API_BASE = "https://fastapi-a3-yani-6.onrender.com"
ENDPOINTS = {
    "predict_sol": "/predict/sol",       # GET — returns prediction + latest features
    "predict_sol_at": "/predict/sol/at", # GET ?at=YYYY-MM-DD — anchor by date
}
COINGECKO_OHLC = "https://api.coingecko.com/api/v3/coins/solana/ohlc"  # ?vs_currency=usd&days=30

HISTORY_CHOICES = {
    "1 Week": 7,
    "1 Month": 30,
    "6 Months": 180,
    "1 Year": 365,
}

# ---------- Helpers ----------
def _resolve_api_base() -> str:
    """Resolve API base from st.secrets.API_BASE → env → default."""
    try:
        api_from_secrets = st.secrets.get("API_BASE", None)
    except Exception:
        api_from_secrets = None
    return (api_from_secrets or os.getenv("API_BASE") or DEFAULT_API_BASE).rstrip("/")

@st.cache_data(ttl=120, show_spinner=False)
def _get_json(url: str, params: Optional[dict] = None, timeout: int = 15) -> Optional[Dict[str, Any]]:
    try:
        r = requests.get(url, params=params, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None

@st.cache_data(ttl=120, show_spinner=False)
def _fetch_prediction(api_base: str, anchor_date: Optional[dt.date] = None) -> Optional[Dict[str, Any]]:
    if anchor_date:
        url = f"{api_base}{ENDPOINTS['predict_sol_at']}"
        return _get_json(url, params={"at": anchor_date.isoformat()})
    url = f"{api_base}{ENDPOINTS['predict_sol']}"
    return _get_json(url, params=None)

@st.cache_data(ttl=300, show_spinner=False)
def _try_history_from_prediction(pred_json: Dict[str, Any]) -> pd.DataFrame:
    """If the prediction payload includes candles/history, normalize and return."""
    if not pred_json:
        return pd.DataFrame()
    for key in ("candles", "history", "ohlc", "ohlcv"):
        block = pred_json.get(key)
        if isinstance(block, list) and block:
            df = pd.DataFrame(block)
            cols = {c.lower(): c for c in df.columns}

            def pick(*names):
                for n in names:
                    if n in df.columns:
                        return n
                    if n in cols:
                        return cols[n]
                return None

            tcol = pick("timeOpen", "time_open", "time", "timestamp")
            ocol = pick("open")
            hcol = pick("high", "last_known_high")
            lcol = pick("low")
            ccol = pick("close", "price")
            if not all([tcol, ocol, hcol, lcol, ccol]):
                continue

            out = df[[tcol, ocol, hcol, lcol, ccol]].copy()
            out.columns = ["timeOpen", "open", "high", "low", "close"]
            if pd.api.types.is_numeric_dtype(out["timeOpen"]):
                out["timeOpen"] = pd.to_datetime(out["timeOpen"], unit="ms", errors="coerce")
            else:
                out["timeOpen"] = pd.to_datetime(out["timeOpen"], errors="coerce")
            out = out.dropna(subset=["timeOpen"]).sort_values("timeOpen").reset_index(drop=True)
            return out
    return pd.DataFrame()

@st.cache_data(ttl=300, show_spinner=False)
def _fetch_ohlc_days(days: int) -> pd.DataFrame:
    """Fallback: CoinGecko OHLC for given days."""
    try:
        resp = requests.get(COINGECKO_OHLC, params={"vs_currency": "usd", "days": days}, timeout=15)
        resp.raise_for_status()
        arr = resp.json()  # list of [timestamp(ms), open, high, low, close]
        df = pd.DataFrame(arr, columns=["ts", "open", "high", "low", "close"])
        df["timeOpen"] = pd.to_datetime(df["ts"], unit="ms", errors="coerce")
        df = df.drop(columns=["ts"]).dropna(subset=["timeOpen"]).sort_values("timeOpen").reset_index(drop=True)
        return df[["timeOpen", "open", "high", "low", "close"]]
    except Exception:
        return pd.DataFrame(columns=["timeOpen", "open", "high", "low", "close"])

def _extract_today_ohlc_from_prediction(pred_json: Dict[str, Any]) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[float]]:
    """Get 'today' open/high/low/close from prediction payload if available."""
    if not pred_json:
        return None, None, None, None
    fvt = pred_json.get("feature_vector_tail") or {}
    o = fvt.get("open")
    l = fvt.get("low")
    c = fvt.get("close")
    h = pred_json.get("last_known_high") or fvt.get("high")
    return o, h, l, c

def _fmt_usd(x: Optional[float]) -> str:
    if x is None:
        return "—"
    try:
        if x >= 1_000:
            return f"${x:,.2f}"
        elif x >= 1:
            return f"${x:,.2f}"
        else:
            return f"${x:.6f}"
    except Exception:
        return "—"

def _compute_return_pct(df: pd.DataFrame, days: int) -> Optional[float]:
    """Percent return over 'days' based on closing price. Returns None if insufficient."""
    if df.empty or len(df) < 2:
        return None
    df = df.sort_values("timeOpen")
    latest_time = df["timeOpen"].iloc[-1]
    cutoff_time = latest_time - pd.Timedelta(days=days)
    idx = df[df["timeOpen"] <= cutoff_time].index
    if len(idx) == 0:
        return None
    base_close = float(df.loc[idx[-1], "close"])
    latest_close = float(df["close"].iloc[-1])
    if base_close == 0:
        return None
    return 100.0 * (latest_close - base_close) / base_close

# ---------- Page ----------
def solana_detail_page():
    # --- Back to homepage button ---
    col_back, _ = st.columns([1, 8])
    with col_back:
        if st.button("← Back to Home", use_container_width=True):
            # Common pattern you use in your app:
            st.session_state.page = "landing"
            st.rerun()

    st.title("💠 SOL — Next-Day High Predictor")

    # Sidebar controls (no FastAPI base URL)
    st.sidebar.header("Controls")
    range_label = st.sidebar.radio(
        "History range",
        list(HISTORY_CHOICES.keys()),
        index=1,  # default 1 Month
        horizontal=False,
    )
    days_for_price_chart = HISTORY_CHOICES[range_label]

    anchor_date_opt = st.sidebar.date_input(
        "Anchor date",
        value=None,
        help="If set, prediction is computed as if made on this date."
    )
    anchor_date = anchor_date_opt if isinstance(anchor_date_opt, dt.date) else None

    # Resolve API base implicitly
    api_base = _resolve_api_base()

    # Fetch prediction
    with st.spinner("Fetching prediction…"):
        pred = _fetch_prediction(api_base, anchor_date=anchor_date)

    # Try to get history from prediction payload, else fetch up to 1 year (for returns calc)
    with st.spinner("Loading OHLC history…"):
        df_hist_pred = _try_history_from_prediction(pred or {})
        if df_hist_pred.empty:
            df_hist_1y = _fetch_ohlc_days(365)
        else:
            # ensure we have ~1y window for returns; if shorter, augment with CoinGecko
            df_hist_1y = df_hist_pred.copy()
            if (df_hist_1y["timeOpen"].max() - df_hist_1y["timeOpen"].min()).days < 360:
                df_cg = _fetch_ohlc_days(365)
                if not df_cg.empty:
                    df_hist_1y = (
                        pd.concat([df_hist_1y, df_cg])
                        .drop_duplicates(subset=["timeOpen"])
                        .sort_values("timeOpen")
                        .reset_index(drop=True)
                    )

    # Subset for the price chart range
    if not df_hist_1y.empty:
        cutoff = df_hist_1y["timeOpen"].max() - pd.Timedelta(days=days_for_price_chart + 2)
        df_price = df_hist_1y[df_hist_1y["timeOpen"] >= cutoff].copy()
    else:
        df_price = pd.DataFrame(columns=["timeOpen", "open", "high", "low", "close"])

    # Top metrics row
    col1, col2 = st.columns(2)

    # Next-day High (prediction)
    pred_val = None
    delta_vs_last_high = None
    if pred and "predicted_high_next_day" in pred:
        pred_val = float(pred["predicted_high_next_day"])
        if "last_known_high" in pred and pred["last_known_high"] is not None:
            last_high = float(pred["last_known_high"])
            delta_vs_last_high = pred_val - last_high

    with col1:
        st.metric(
            label="Next-day High (predicted)",
            value=_fmt_usd(pred_val),
            delta=(f"{delta_vs_last_high:+.2f}" if delta_vs_last_high is not None else None),
        )

    # Current price (latest close)
    current_price = None
    if not df_price.empty:
        current_price = float(df_price["close"].iloc[-1])
    elif not df_hist_1y.empty:
        current_price = float(df_hist_1y["close"].iloc[-1])
    elif pred:
        fvt = pred.get("feature_vector_tail") or {}
        if "close" in fvt and fvt["close"] is not None:
            current_price = float(fvt["close"])

    with col2:
        st.metric("Current Price", _fmt_usd(current_price))

    # Today's OHLC table
    st.subheader("Today’s OHLC")
    o, h, l, c = _extract_today_ohlc_from_prediction(pred or {})
    if any(v is None for v in (o, h, l, c)):
        # fallback to latest row from history
        latest_df = df_price if not df_price.empty else df_hist_1y
        if not latest_df.empty:
            last = latest_df.iloc[-1]
            o = float(last.get("open", o) if o is None else o)
            h = float(last.get("high", h) if h is None else h)
            l = float(last.get("low",  l) if l is None else l)
            c = float(last.get("close",c) if c is None else c)

    df_today = pd.DataFrame(
        {"Open": [_fmt_usd(o)], "High": [_fmt_usd(h)], "Low": [_fmt_usd(l)], "Close": [_fmt_usd(c)]}
    )
    st.dataframe(df_today, use_container_width=True, hide_index=True)

    # Price History chart (selected range)
    st.subheader(f"Price History — {range_label}")
    if df_price.empty:
        st.info("No historical OHLC available for the selected range.")
    else:
        chart_df = df_price.set_index("timeOpen")[["close"]].rename(columns={"close": "Close"})
        st.line_chart(chart_df, use_container_width=True)

    # Returns chart (ONLY 1W, 1M, 6M)
    st.subheader("Returns (%) — 1W, 1M, 6M")
    if df_hist_1y.empty:
        st.info("Not enough data to compute returns.")
    else:
        periods = [("1W", 7), ("1M", 30), ("6M", 180), ("1Y", 365)]
        returns = []
        for label, d in periods:
            r = _compute_return_pct(df_hist_1y, d)
            returns.append((label, r if r is not None else float("nan")))
        df_ret = pd.DataFrame(returns, columns=["Period", "ReturnPct"]).set_index("Period")
        st.bar_chart(df_ret, use_container_width=True)

