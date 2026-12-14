# ZIRAFEY Capital 30M RSI Scanner — v0.3

## Run locally
1. Install Python 3.10+.
2. Open terminal in this folder.
3. `python -m venv .venv`
4. Activate: Windows `.venv\\Scripts\\activate`; macOS/Linux `source .venv/bin/activate`
5. `pip install -r requirements.txt`
6. `streamlit run app.py`

## Upload two CSV files

### 30-minute OHLCV prices
Required headers:
`datetime,symbol,open,high,low,close,volume`

### Current NSE F&O universe
Required header:
`symbol`

## Signal rules
- Buying watch: latest completed 30-minute candle RSI(14) <= 30.
- Selling watch: latest completed 30-minute candle RSI(14) >= 70.
- Other stocks are not shown in the matching-signals table.
- Thresholds and RSI period are configurable in the sidebar.
- App evaluates latest uploaded candle per stock. Do not upload a still-forming candle.

## Limitations
- No live feed or broker connection is included.
- This is an RSI condition scanner, not a validated buy/sell strategy.
- RSI can remain overbought/oversold during strong trends. Consider independent confirmation and risk controls.
