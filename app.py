import streamlit as st
import pandas as pd
import numpy as np
import requests
from datetime import datetime, timezone

st.set_page_config(page_title="AI Crypto Assistant", page_icon="📈", layout="wide")

API = "https://data-api.binance.vision/api/v3/klines"

@st.cache_data(ttl=60)
def get_klines(symbol: str, interval: str, limit: int = 300) -> pd.DataFrame:
    response = requests.get(
        API,
        params={"symbol": symbol, "interval": interval, "limit": limit},
        timeout=15,
        headers={"User-Agent": "AI-Crypto-Assistant/1.0"},
    )
    response.raise_for_status()
    rows = response.json()
    if not rows:
        raise ValueError("The exchange returned no candle data.")
    cols = [
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_volume", "trades", "taker_buy_base",
        "taker_buy_quote", "ignore"
    ]
    df = pd.DataFrame(rows, columns=cols)
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    # Ignore the currently forming candle so signals use completed candles only.
    if len(df) > 1:
        df = df.iloc[:-1].copy()
    return df.reset_index(drop=True)

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["ema20"] = d["close"].ewm(span=20, adjust=False).mean()
    d["ema50"] = d["close"].ewm(span=50, adjust=False).mean()

    delta = d["close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    d["rsi"] = 100 - (100 / (1 + rs))

    fast = d["close"].ewm(span=12, adjust=False).mean()
    slow = d["close"].ewm(span=26, adjust=False).mean()
    d["macd"] = fast - slow
    d["macd_signal"] = d["macd"].ewm(span=9, adjust=False).mean()

    prev_close = d["close"].shift(1)
    tr = pd.concat([
        d["high"] - d["low"],
        (d["high"] - prev_close).abs(),
        (d["low"] - prev_close).abs()
    ], axis=1).max(axis=1)
    d["atr"] = tr.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    return d

def analyze(last):
    bullish = last["ema20"] > last["ema50"]
    bearish = last["ema20"] < last["ema50"]
    momentum_up = last["macd"] > last["macd_signal"]
    momentum_down = last["macd"] < last["macd_signal"]
    rsi = last["rsi"]

    if bullish and momentum_up and 50 <= rsi <= 68:
        signal = "BUY WATCH"
        reasons = ["EMA 20 له EMA 50 پورته دی", "MACD مثبت لوری ښيي", "RSI د پورته حرکت په مناسبه سیمه کې دی"]
    elif bearish and momentum_down and 32 <= rsi <= 50:
        signal = "EXIT / AVOID"
        reasons = ["EMA 20 له EMA 50 ښکته دی", "MACD کمزوری حرکت ښيي", "د پېر لپاره شرایط کمزوري دي"]
    else:
        signal = "WAIT"
        reasons = ["شاخصونه یو بل نه تاییدوي؛ بیړه مه کوئ"]
    return signal, reasons

st.title("📈 AI Crypto Assistant")
st.caption("نسخه ۱.۰ — د بازار تحلیل او تعلیمي سیګنالونه؛ اتومات معامله نه کوي.")

with st.sidebar:
    st.header("تنظیمات")
    symbol = st.selectbox("د اسعارو جوړه", ["BTCUSDT", "ETHUSDT"])
    interval = st.selectbox("د چارټ موده", ["15m", "1h", "4h", "1d"], index=1)
    st.divider()
    st.subheader("د خطر محاسبه")
    account = st.number_input("فرضی حساب (USDT)", min_value=10.0, value=500.0, step=50.0)
    risk_pct = st.slider("په یوه معامله کې د خطر سلنه", 0.25, 2.0, 1.0, 0.25)
    st.caption("دا یوازې د محاسبې لپاره فرضي حساب دی؛ له صرافۍ سره نښلون نه شته.")
    refresh = st.button("🔄 معلومات تازه کړه", use_container_width=True)

if refresh:
    st.cache_data.clear()

try:
    raw = get_klines(symbol, interval)
    data = add_indicators(raw).dropna().reset_index(drop=True)
    if len(data) < 60:
        st.error("د تحلیل لپاره کافي معلومات نشته. بله موده وټاکئ.")
        st.stop()

    last = data.iloc[-1]
    signal, reasons = analyze(last)
    price = float(last["close"])
    atr = float(last["atr"])
    stop_distance = 1.5 * atr
    stop = price - stop_distance
    target = price + 2 * stop_distance
    risk_amount = account * risk_pct / 100
    units = risk_amount / stop_distance if stop_distance > 0 else 0
    position_value = units * price

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("وروستی تړل شوی قیمت", f"${price:,.2f}")
    c2.metric("RSI (14)", f"{last['rsi']:.1f}")
    c3.metric("EMA 20", f"${last['ema20']:,.2f}")
    c4.metric("EMA 50", f"${last['ema50']:,.2f}")

    st.subheader("د سیستم تحلیل")
    if signal == "BUY WATCH":
        st.success(f"سیګنال: {signal}")
    elif signal == "EXIT / AVOID":
        st.warning(f"سیګنال: {signal}")
    else:
        st.info(f"سیګنال: {signal}")
    for reason in reasons:
        st.write("• " + reason)

    left, right = st.columns(2)
    with left:
        st.subheader("د خطر او هدف اټکل")
        st.metric("د څار احتمالي Stop Loss", f"${stop:,.2f}")
        st.metric("د څار احتمالي Take Profit (۲R)", f"${target:,.2f}")
        st.caption("دا کچې د وروستي قیمت او ATR له مخې محاسبه کېږي؛ د اجرا تضمین نه لري.")
    with right:
        st.subheader("د موقعیت اندازه — تعلیمي محاسبه")
        st.metric("د فرضي زیان حد", f"${risk_amount:,.2f}")
        st.metric("د موقعیت اټکلي ارزښت", f"${position_value:,.2f}")
        st.caption(f"د Stop واټن: ${stop_distance:,.2f}. فیس، slippage او د قیمت تشې پکې نه دي شاملې.")

    st.subheader("د قیمت چارټ")
    chart = data.tail(150).set_index("time")[["close", "ema20", "ema50"]]
    st.line_chart(chart, height=360)

    st.subheader("وروستي معلومات")
    show = data.tail(10)[["time", "close", "rsi", "ema20", "ema50", "macd"]].copy()
    show["time"] = show["time"].dt.strftime("%Y-%m-%d %H:%M UTC")
    st.dataframe(show.sort_values("time", ascending=False), use_container_width=True, hide_index=True)

    st.caption("د معلوماتو سرچینه: Binance عامه Spot market-data API. معلومات ښايي ځنډ ولري یا د سیمې له مخې لاسرسی محدود وي.")
    st.caption("وروستی تازه شوی وخت: " + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))

except requests.RequestException as exc:
    st.error("د بازار معلومات ترلاسه نه شول. انټرنېټ یا د معلوماتو سرچینه وګورئ.")
    st.code(str(exc))
except Exception as exc:
    st.error("د تحلیل پر مهال ستونزه رامنځته شوه.")
    st.code(str(exc))

with st.expander("د سیګنالونو مانا او مهم احتیاط"):
    st.markdown("""
    - **BUY WATCH:** څو تخنیکي شاخصونه د پورته حرکت ملاتړ کوي؛ دا د پېر امر نه دی.
    - **EXIT / AVOID:** د بازار لنډمهاله نښې کمزورې دي؛ د پېر څخه ډډه یا د خپل پلان بیاکتنه وکړئ.
    - **WAIT:** شاخصونه یو له بل سره موافق نه دي.

    دا لومړنۍ قاعده-محوره نسخه ده، نه روزل شوی Machine Learning ماډل. د ۸۰٪ بریا ادعا نه کوي.
    مخکې له حقیقي پیسو لږ تر لږه څو اوونۍ په Demo/کاغذي تمرین کې یې وازمویئ.
    """)
