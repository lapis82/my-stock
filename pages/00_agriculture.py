import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="농업 기업 주식 분석", page_icon="🌾", layout="wide")
st.title("🌾 농업(Agriculture) 기업 주식 분석")

# ---------------------------
# 농업 관련 기업 리스트
# ---------------------------
TICKERS = {
    "디어 앤 컴퍼니 (농기계)": "DE",
    "코르테바 (종자/농약)": "CTVA",
    "몬산토-바이엘 (농화학)": "BAYN.DE",
    "아처대니얼스미들랜드 (곡물유통)": "ADM",
    "벙기 글로벌 (곡물유통)": "BG",
    "뉴트리엔 (비료)": "NTR",
    "모자이크 (비료)": "MOS",
    "AGCO (농기계)": "AGCO",
    "CNH 인더스트리얼 (농기계)": "CNH",
    "코퍼레이션 (농약)": "CF",
    "타이슨 푸드 (축산)": "TSN",
    "CF 인더스트리즈 (질소비료)": "CF",
}

# ---------------------------
# 사이드바
# ---------------------------
st.sidebar.header("⚙️ 설정")

selected_names = st.sidebar.multiselect(
    "농업 기업 선택",
    options=list(TICKERS.keys()),
    default=["디어 앤 컴퍼니 (농기계)", "코르테바 (종자/농약)", "뉴트리엔 (비료)"]
)

period_option = st.sidebar.selectbox(
    "조회 기간", ["1mo", "3mo", "6mo", "1y", "2y"], index=2
)

if st.sidebar.button("🔄 새로고침"):
    st.cache_data.clear()
    st.rerun()

if not selected_names:
    st.warning("농업 기업을 하나 이상 선택해주세요.")
    st.stop()

tickers = list(dict.fromkeys(TICKERS[name] for name in selected_names))
label_map = {}
for name in selected_names:
    label_map[TICKERS[name]] = name

# ---------------------------
# 데이터 로딩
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
    st.error(f"⚠️ 데이터를 불러오지 못했습니다. 잠시 후 '새로고침'을 눌러주세요.\n\n({error})")
    st.stop()

def get_ticker_df(ticker):
    try:
        df = data.copy() if len(tickers) == 1 else data[ticker].copy()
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
st.subheader("📉 기업별 차트")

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
            yaxis_title="가격 (USD)"
        )
        st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------------------
# 종목 비교 (정규화 수익률)
# ---------------------------
if len(tickers) > 1:
    st.subheader("🔍 농업 기업 비교 (수익률 %)")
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

st.divider()

# ---------------------------
# 섹터 평균 성과
# ---------------------------
st.subheader("🌱 선택 기업 평균 수익률")
returns = []
for ticker in tickers:
    df = get_ticker_df(ticker)
    if df is not None and len(df) > 1:
        ret = (df["Close"].iloc[-1] / df["Close"].iloc[0] - 1) * 100
        returns.append(ret)

if returns:
    avg_return = sum(returns) / len(returns)
    st.metric("평균 수익률", f"{avg_return:+.2f}%")

st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · 15분 캐시")
