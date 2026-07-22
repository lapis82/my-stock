import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="글로벌 주식 대시보드", page_icon="📈", layout="wide")
st.title("📈 글로벌 주요 주식 대시보드")

# ---------------------------
# 종목 리스트
# ---------------------------
TICKERS = {
    "S&P 500": "^GSPC",
    "나스닥": "^IXIC",
    "코스피": "^KS11",
    "니케이225": "^N225",
    "애플": "AAPL",
    "엔비디아": "NVDA",
    "테슬라": "TSLA",
    "삼성전자": "005930.KS",
}

# ---------------------------
# 사이드바
# ---------------------------
st.sidebar.header("⚙️ 설정")

selected_names = st.sidebar.multiselect(
    "종목 선택",
    options=list(TICKERS.keys()),
    default=["S&P 500", "코스피", "애플"]
)

period_option = st.sidebar.selectbox(
    "조회 기간", ["1mo", "3mo", "6mo", "1y", "2y"], index=2
)

if st.sidebar.button("🔄 새로고침"):
    st.cache_data.clear()
    st.rerun()

if not selected_names:
    st.warning("종목을 하나 이상 선택해주세요.")
    st.stop()

tickers = [TICKERS[name] for name in selected_names]
label_map = dict(zip(tickers, selected_names))

# ---------------------------
# 데이터 로딩 (한 번의 요청으로 전체 종목 다운로드)
# ---------------------------
@st.cache_data(ttl=900, show_spinner="데이터를 불러오는 중...")
def load_data(tickers, period):
    try:
        data = yf.download(tickers, period=period, group_by="ticker", auto_adjust=True)
        return data, None
    except Exception as e:
        return None, str(e)

data, error = load_data(tickers, period_option)

if data is None or data.empty:
    st.error(f"⚠️ 데이터를 불러오지 못했습니다. Yahoo Finance 요청 한도일 수 있으니 잠시 후 '새로고침'을 눌러주세요.\n\n({error})")
    st.stop()

# ---------------------------
# 종목별 데이터 추출 함수
# ---------------------------
def get_ticker_df(ticker):
    try:
        if len(tickers) == 1:
            df = data.copy()
        else:
            df = data[ticker].copy()
        df = df.dropna(subset=["Close"])
        return df if not df.empty else None
    except Exception:
        return None

# ---------------------------
# 요약 카드
# ---------------------------
st.subheader("📊 현재 시세 요약")
cols = st.columns(len(tickers))

for i, ticker in enumerate(tickers):
    df = get_ticker_df(ticker)
    label = label_map[ticker]
    if df is None or len(df) < 1:
        cols[i].metric(label, "데이터 없음")
        continue
    last = df["Close"].iloc[-1]
    prev = df["Close"].iloc[-2] if len(df) > 1 else last
    change = last - prev
    pct = (change / prev * 100) if prev else 0
    cols[i].metric(label, f"{last:,.2f}", f"{change:+,.2f} ({pct:+.2f}%)")

st.divider()

# ---------------------------
# 개별 차트
# ---------------------------
st.subheader("📉 종목별 차트")

for ticker in tickers:
    label = label_map[ticker]
    df = get_ticker_df(ticker)

    with st.expander(label, expanded=True):
        if df is None:
            st.warning(f"{label} 데이터를 표시할 수 없습니다.")
            continue

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df.index, y=df["Close"], mode="lines", name=label))
        fig.update_layout(
            height=400,
            template="plotly_white",
            margin=dict(l=10, r=10, t=30, b=10),
            yaxis_title="가격"
        )
        st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------------------
# 종목 비교 (정규화 수익률)
# ---------------------------
if len(tickers) > 1:
    st.subheader("🔍 종목 비교 (수익률 %)")
    fig = go.Figure()
    for ticker in tickers:
        df = get_ticker_df(ticker)
        if df is None:
            continue
        norm = (df["Close"] / df["Close"].iloc[0] - 1) * 100
        fig.add_trace(go.Scatter(x=df.index, y=norm, mode="lines", name=label_map[ticker]))
    fig.update_layout(
        height=450, template="plotly_white", yaxis_title="수익률 (%)",
        hovermode="x unified"
    )
    st.plotly_chart(fig, use_container_width=True)

st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · 15분 캐시")
