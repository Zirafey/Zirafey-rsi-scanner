import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="ZIRAFEY | 30M RSI Scanner", page_icon="📈", layout="wide")
st.title("ZIRAFEY Capital")
st.subheader("30-Minute F&O RSI Scanner")
st.caption("Personal-use prototype v0.3 · RSI threshold alerts · Completed candles")

st.warning("This scanner identifies RSI conditions, not guaranteed buy/sell opportunities. It uses uploaded data only; no live market feed is connected.")

with st.sidebar:
    st.header("Scanner settings")
    period = st.number_input("RSI period", min_value=2, max_value=50, value=14)
    buy_level = st.number_input("Buying watch: RSI at or below", min_value=5.0, max_value=50.0, value=30.0, step=1.0)
    sell_level = st.number_input("Selling watch: RSI at or above", min_value=50.0, max_value=95.0, value=70.0, step=1.0)
    st.caption("Signals are evaluated on the latest uploaded completed 30-minute candle for each stock.")

price_file = st.file_uploader("1. Upload 30-minute OHLCV CSV", type=["csv"], key="prices")
universe_file = st.file_uploader("2. Upload current NSE F&O universe CSV (column: symbol)", type=["csv"], key="universe")

def calc_rsi(close, n):
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/n, min_periods=n, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/n, min_periods=n, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.mask((avg_loss == 0) & (avg_gain > 0), 100)
    rsi = rsi.mask((avg_gain == 0) & (avg_loss > 0), 0)
    return rsi

def load_data(file, n):
    df = pd.read_csv(file)
    required = ["datetime", "symbol", "open", "high", "low", "close", "volume"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError("Price CSV missing columns: " + ", ".join(missing))
    df = df[required].copy()
    df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
    df["symbol"] = df["symbol"].astype(str).str.upper().str.strip()
    for c in ["open", "high", "low", "close", "volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna().sort_values(["symbol", "datetime"])
    df = df.drop_duplicates(["symbol", "datetime"], keep="last")
    df["rsi"] = df.groupby("symbol", group_keys=False)["close"].apply(lambda s: calc_rsi(s, n))
    return df

if price_file and universe_file:
    try:
        prices = load_data(price_file, int(period))
        u = pd.read_csv(universe_file)
        if "symbol" not in u.columns:
            raise ValueError("Universe CSV must contain a 'symbol' column.")
        symbols = set(u["symbol"].astype(str).str.upper().str.strip())
        prices = prices[prices["symbol"].isin(symbols)]
        latest = prices.sort_values("datetime").groupby("symbol", as_index=False).tail(1).copy()
        latest["signal"] = np.select(
            [latest["rsi"] <= buy_level, latest["rsi"] >= sell_level],
            ["BUYING WATCH — RSI oversold", "SELLING WATCH — RSI overbought"],
            default="NO SIGNAL"
        )
        hits = latest[latest["signal"] != "NO SIGNAL"].sort_values("rsi")
        buys = hits[hits["rsi"] <= buy_level]
        sells = hits[hits["rsi"] >= sell_level]

        st.subheader("Stocks matching RSI conditions")
        a, b, c = st.columns(3)
        a.metric("Stocks scanned", int(latest["symbol"].nunique()))
        b.metric("Buying watch", len(buys))
        c.metric("Selling watch", len(sells))

        if hits.empty:
            st.info("No F&O stocks currently meet your RSI thresholds in the uploaded latest completed candles.")
        else:
            st.dataframe(hits[["symbol", "datetime", "close", "rsi", "volume", "signal"]], use_container_width=True, hide_index=True)
            st.download_button("Download matching stocks CSV", hits.to_csv(index=False), "zirafey_30m_rsi_signals.csv", "text/csv")
            selected = st.selectbox("View stock chart", hits["symbol"].tolist())
            chart = prices[prices["symbol"] == selected].tail(100)
            fig = go.Figure()
            fig.add_trace(go.Candlestick(x=chart["datetime"], open=chart["open"], high=chart["high"], low=chart["low"], close=chart["close"], name=selected))
            fig.update_layout(height=430, xaxis_rangeslider_visible=False, title=f"{selected} · 30-minute candles")
            st.plotly_chart(fig, use_container_width=True)
            rfig = go.Figure()
            rfig.add_trace(go.Scatter(x=chart["datetime"], y=chart["rsi"], name=f"RSI({int(period)})"))
            rfig.add_hline(y=buy_level, line_dash="dash", annotation_text=f"Buying watch ≤ {buy_level:g}")
            rfig.add_hline(y=sell_level, line_dash="dash", annotation_text=f"Selling watch ≥ {sell_level:g}")
            rfig.update_layout(height=240, yaxis=dict(range=[0, 100]), title="RSI")
            st.plotly_chart(rfig, use_container_width=True)

        with st.expander("All scanned stocks (including no-signal stocks)"):
            st.dataframe(latest[["symbol", "datetime", "close", "rsi", "signal"]].sort_values("symbol"), use_container_width=True, hide_index=True)
        st.caption("Latest uploaded candle is treated as completed. Exclude any still-forming candle. RSI is calculated from the uploaded close-price history.")
    except Exception as e:
        st.error(f"Could not process uploaded files: {e}")
else:
    st.info("Upload both CSV files to run the scanner.")
    st.markdown("### Price CSV format")
    st.code("datetime,symbol,open,high,low,close,volume\\n2026-12-14 09:15,BRITANNIA,5000,5020,4980,5010,120000")
    st.markdown("### F&O universe CSV format")
    st.code("symbol\\nBRITANNIA\\nHEROMOTOCO\\nHDFCBANK")
    st.caption("Use genuine 30-minute candles, consistent symbol names and preferably at least 100 historical candles per stock.")

st.markdown("---")
st.caption("RSI ≤ 30 means oversold buying-watch condition; RSI ≥ 70 means overbought selling-watch condition. These are screening alerts only. Confirm trend, support/resistance, liquidity and risk before making any decision.")
