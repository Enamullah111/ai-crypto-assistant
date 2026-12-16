# AI Crypto Assistant — Version 1.0

A beginner-friendly, read-only crypto market dashboard. It uses public Binance Spot candle data and transparent technical rules (EMA20/EMA50, RSI14, MACD, ATR).

## Run on a computer

1. Install Python 3.11 or 3.12.
2. Extract this ZIP.
3. Open a terminal in this folder.
4. Run:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate

   pip install -r requirements.txt
   streamlit run app.py
   ```

5. Open the local address Streamlit prints (usually http://localhost:8501).

## Use on Android

The easiest path is to deploy the folder to Streamlit Community Cloud through a GitHub repository, then open the generated app URL in your Android browser. The app is responsive and does not need a separate Android installation.

## Included

- BTC/USDT and ETH/USDT
- 15m, 1h, 4h and 1d completed-candle analysis
- BUY WATCH / EXIT-AVOID / WAIT rule-based signals
- ATR-based illustrative stop/target and position-size calculator
- Price and EMA chart
- Recent indicator table

## Important limitations

- Version 1.0 is a rule-based technical assistant, not a trained AI/ML prediction model.
- It does not place orders and does not need exchange API keys.
- No signal accuracy or profit rate is guaranteed.
- Position sizing is educational and excludes fees, slippage, spread, liquidity and gaps.
- Binance public API availability may vary by region/network. If it is unavailable where you are, the app will show an error rather than inventing prices.
- Do not add exchange trading permissions or API secrets to this version.

## Next development steps

1. Add a paper-trading journal and realistic fee/slippage backtests.
2. Measure out-of-sample performance and maximum drawdown.
3. Add alerts (e.g. Telegram) only after signal testing.
4. Consider ML only after collecting clean historical data and defining a rigorous test protocol.
