import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="농기계 기업 분석", page_icon="🚜", layout="wide")
st.title("🚜 Agriculture - 농기계 기업 분석")

TICKERS = {
    "디어 앤 컴퍼니 (John Deere)": "DE",
    "AGCO": "AGCO",
    "CNH 인더스트리얼": "CNH",
    "쿠보타 (Kubota)": "6326.T",
    "랭보우 (Lindsay Corp)": "LNN",
}

st.sidebar.header("⚙️ 설정")
selected_names = st.sidebar.multiselect(
    "농기계 기업 선택", options=list(TICKERS.keys()), default=list(TICKERS.keys())[:3]
)
period_option = st.sidebar.selectbox("조회 기간", ["1mo", "3mo", "6mo", "1y", "2y"], index=2)
if st.sidebar.button("🔄 새로고침"):
    st.cache_data.clear()
    st.rerun()

if not selected_names:
    st.warning("기업을 하나 이상 선택해주세요.")
    st.stop()

tickers = list(dict.fromkeys(TICKERS[name] for name in selected_names))
label_map = {TICKERS[name]: name for name in selected_names}
multi = len(tickers) > 1

@st.cache_data(ttl=900, show_spinner="데이터를 불러오는 중...")
def load_data(tickers, period):
    try:
        data = yf.download(tickers, period=period, group_by="ticker", auto_adjust=True)
        return data, None
    except Exception as e:
        return None, str(e)

data, error = load_data(tickers, period_option)
if data is None or data.empty:
    st.error(f"⚠️ 데이터를 불러오지 못했습니다. 잠시 후 새로고침 해주세요. ({error})")
    st.stop()

def get_df(ticker):
    try:
        df = data.copy() if not multi else data[ticker].copy()
        df = df.dropna(subset=["Close"])
        return df if not df.empty else None
    except Exception:
        return None

st.subheader("📊 현재 시세 요약")
cols = st.columns(len(tickers))
for i, ticker in enumerate(tickers):
    df = get_df(ticker)
    label = label_map[ticker]
    if df is None:
        cols[i].metric(label, "데이터 없음")
        continue
    last = df["Close"].iloc[-1]
    prev = df["Close"].iloc[-2] if len(df) > 1 else last
    change = last - prev
    pct = (change / prev * 100) if prev else 0
    cols[i].metric(label, f"{last:,.2f}", f"{change:+,.2f} ({pct:+.2f}%)")

st.divider()

st.subheader("📉 기업별 차트")
for ticker in tickers:
    label = label_map[ticker]
    df = get_df(ticker)
    with st.expander(label, expanded=False):
        if df is None:
            st.warning(f"{label} 데이터를 표시할 수 없습니다.")
            continue
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df.index, y=df["Close"], mode="lines", name=label))
        fig.update_layout(height=350, template="plotly_white",
                           margin=dict(l=10, r=10, t=30, b=10), yaxis_title="가격")
        st.plotly_chart(fig, use_container_width=True, key=f"machinery_{ticker}")

if len(tickers) > 1:
    st.divider()
    st.subheader("🔍 수익률 비교 (%)")
    fig = go.Figure()
    for ticker in tickers:
        df = get_df(ticker)
        if df is None:
            continue
        norm = (df["Close"] / df["Close"].iloc[0] - 1) * 100
        fig.add_trace(go.Scatter(x=df.index, y=norm, mode="lines", name=label_map[ticker]))
    fig.update_layout(height=400, template="plotly_white", yaxis_title="수익률 (%)", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True, key="machinery_compare")

st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · 15분 캐시")
