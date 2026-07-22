streamlit
yfinance
plotly
pandas

import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

# ---------------------------
# 기본 설정
# ---------------------------
st.set_page_config(
    page_title="글로벌 주식 대시보드",
    page_icon="📈",
    layout="wide"
)

st.title("📈 글로벌 주요 주식 대시보드")
st.caption("Yahoo Finance 데이터 기반 · yfinance + plotly")

# ---------------------------
# 종목 리스트 (원하는 대로 추가/수정 가능)
# ---------------------------
TICKERS = {
    "미국 - S&P 500 (^GSPC)": "^GSPC",
    "미국 - 나스닥 (^IXIC)": "^IXIC",
    "미국 - 다우존스 (^DJI)": "^DJI",
    "한국 - 코스피 (^KS11)": "^KS11",
    "한국 - 코스닥 (^KQ11)": "^KQ11",
    "일본 - 니케이225 (^N225)": "^N225",
    "홍콩 - 항셍지수 (^HSI)": "^HSI",
    "중국 - 상해종합 (000001.SS)": "000001.SS",
    "영국 - FTSE100 (^FTSE)": "^FTSE",
    "독일 - DAX (^GDAXI)": "^GDAXI",
    "애플 (AAPL)": "AAPL",
    "마이크로소프트 (MSFT)": "MSFT",
    "엔비디아 (NVDA)": "NVDA",
    "구글 (GOOGL)": "GOOGL",
    "아마존 (AMZN)": "AMZN",
    "테슬라 (TSLA)": "TSLA",
    "삼성전자 (005930.KS)": "005930.KS",
    "SK하이닉스 (000660.KS)": "000660.KS",
}

# ---------------------------
# 사이드바
# ---------------------------
st.sidebar.header("⚙️ 설정")

selected_names = st.sidebar.multiselect(
    "종목 선택 (복수 선택 가능)",
    options=list(TICKERS.keys()),
    default=["미국 - S&P 500 (^GSPC)", "한국 - 코스피 (^KS11)", "애플 (AAPL)"]
)

period_option = st.sidebar.selectbox(
    "조회 기간",
    options=["1mo", "3mo", "6mo", "1y", "2y", "5y", "ytd", "max"],
    index=3
)

interval_option = st.sidebar.selectbox(
    "데이터 간격",
    options=["1d", "1wk", "1mo"],
    index=0
)

chart_type = st.sidebar.radio(
    "차트 유형",
    options=["라인 차트", "캔들스틱 차트"]
)

custom_ticker = st.sidebar.text_input(
    "직접 티커 입력 (예: 000660.KS, BTC-USD)",
    value=""
)

if custom_ticker:
    selected_tickers = [t.strip() for t in custom_ticker.split(",") if t.strip()]
    ticker_labels = {t: t for t in selected_tickers}
else:
    selected_tickers = [TICKERS[name] for name in selected_names]
    ticker_labels = {TICKERS[name]: name for name in selected_names}

if not selected_tickers:
    st.warning("왼쪽 사이드바에서 종목을 하나 이상 선택해주세요.")
    st.stop()

# ---------------------------
# 데이터 불러오기 (캐시 적용)
# ---------------------------
@st.cache_data(ttl=300)
def load_data(ticker, period, interval):
    df = yf.Ticker(ticker).history(period=period, interval=interval)
    return df

@st.cache_data(ttl=300)
def load_info(ticker):
    try:
        return yf.Ticker(ticker).fast_info
    except Exception:
        return None

# ---------------------------
# 요약 지표 카드
# ---------------------------
st.subheader("📊 현재 시세 요약")

cols = st.columns(len(selected_tickers)) if len(selected_tickers) <= 6 else st.columns(6)

for idx, ticker in enumerate(selected_tickers):
    col = cols[idx % len(cols)]
    df = load_data(ticker, "5d", "1d")
    if df is None or df.empty:
        col.metric(ticker_labels.get(ticker, ticker), "데이터 없음")
        continue
    last_close = df["Close"].iloc[-1]
    prev_close = df["Close"].iloc[-2] if len(df) > 1 else last_close
    change = last_close - prev_close
    change_pct = (change / prev_close) * 100 if prev_close != 0 else 0
    col.metric(
        label=ticker_labels.get(ticker, ticker),
        value=f"{last_close:,.2f}",
        delta=f"{change:,.2f} ({change_pct:+.2f}%)"
    )

st.divider()

# ---------------------------
# 개별 차트
# ---------------------------
st.subheader("📉 종목별 차트")

for ticker in selected_tickers:
    label = ticker_labels.get(ticker, ticker)
    with st.expander(f"{label}", expanded=True):
        df = load_data(ticker, period_option, interval_option)

        if df is None or df.empty:
            st.error(f"{label} 데이터를 불러올 수 없습니다.")
            continue

        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            row_heights=[0.75, 0.25],
            vertical_spacing=0.03
        )

        if chart_type == "캔들스틱 차트":
            fig.add_trace(
                go.Candlestick(
                    x=df.index,
                    open=df["Open"],
                    high=df["High"],
                    low=df["Low"],
                    close=df["Close"],
                    name=label
                ),
                row=1, col=1
            )
        else:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df["Close"],
                    mode="lines",
                    name=label,
                    line=dict(width=2)
                ),
                row=1, col=1
            )

        fig.add_trace(
            go.Bar(
                x=df.index,
                y=df["Volume"],
                name="거래량",
                marker_color="lightgray"
            ),
            row=2, col=1
        )

        fig.update_layout(
            height=500,
            xaxis_rangeslider_visible=False,
            showlegend=False,
            margin=dict(l=10, r=10, t=30, b=10),
            template="plotly_white"
        )
        fig.update_yaxes(title_text="가격", row=1, col=1)
        fig.update_yaxes(title_text="거래량", row=2, col=1)

        st.plotly_chart(fig, use_container_width=True)

        with st.container():
            st.dataframe(
                df[["Open", "High", "Low", "Close", "Volume"]]
                .sort_index(ascending=False)
                .head(10)
                .style.format("{:,.2f}", subset=["Open", "High", "Low", "Close"])
            )

st.divider()

# ---------------------------
# 종목 비교 차트 (정규화된 수익률)
# ---------------------------
if len(selected_tickers) > 1:
    st.subheader("🔍 종목 비교 (기준일 대비 수익률 %)")

    compare_fig = go.Figure()
    for ticker in selected_tickers:
        df = load_data(ticker, period_option, interval_option)
        if df is None or df.empty:
            continue
        normalized = (df["Close"] / df["Close"].iloc[0] - 1) * 100
        compare_fig.add_trace(
            go.Scatter(
                x=df.index,
                y=normalized,
                mode="lines",
                name=ticker_labels.get(ticker, ticker)
            )
        )

    compare_fig.update_layout(
        height=500,
        yaxis_title="수익률 (%)",
        template="plotly_white",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(compare_fig, use_container_width=True)

st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
