import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="농업 기업 주식 분석", page_icon="🌾", layout="wide")
st.title("🌾 농업(Agriculture) 기업 주식 분석")

# ---------------------------
# 카테고리별 종목 리스트
# ---------------------------
CATEGORIES = {
    "🌱 종자": {
        "코르테바 (Corteva)": "CTVA",
        "바이엘 (Bayer)": "BAYN.DE",
        "신젠타그룹 (Syngenta, 스위스)": "SYENF",
        "리마그레인 (프랑스, 비상장 참고용 제외 가능)": "RAGA.PA",
        "S&W 시드 컴퍼니": "SANW",
    },
    "🚜 농기계": {
        "디어 앤 컴퍼니 (John Deere)": "DE",
        "AGCO": "AGCO",
        "CNH 인더스트리얼": "CNH",
        "쿠보타 (Kubota, 일본)": "6326.T",
        "랭보우 (Lindsay Corp, 관개장비)": "LNN",
    },
    "🌾 농작물 (곡물유통/가공)": {
        "아처대니얼스미들랜드 (ADM)": "ADM",
        "벙기 글로벌 (Bunge)": "BG",
        "인그리디언 (Ingredion)": "INGR",
        "던 인더스트리 (Corn Products 계열)": "CTVA",
        "타이슨 푸드 (Tyson Foods, 축산)": "TSN",
    },
}

# ---------------------------
# 공통 함수
# ---------------------------
@st.cache_data(ttl=900, show_spinner="데이터를 불러오는 중...")
def load_data(tickers, period):
    try:
        data = yf.download(tickers, period=period, group_by="ticker", auto_adjust=True)
        return data, None
    except Exception as e:
        return None, str(e)


def get_ticker_df(data, ticker, multi):
    try:
        df = data.copy() if not multi else data[ticker].copy()
        df = df.dropna(subset=["Close"])
        return df if not df.empty else None
    except Exception:
        return None


def render_category(category_name, ticker_dict, period_option, key_prefix):
    st.subheader(category_name)

    selected_names = st.multiselect(
        "기업 선택",
        options=list(ticker_dict.keys()),
        default=list(ticker_dict.keys())[:3],
        key=f"{key_prefix}_select"
    )

    if not selected_names:
        st.info("기업을 하나 이상 선택해주세요.")
        return

    tickers = list(dict.fromkeys(ticker_dict[name] for name in selected_names))
    label_map = {ticker_dict[name]: name for name in selected_names}
    multi = len(tickers) > 1

    data, error = load_data(tickers, period_option)
    if data is None or data.empty:
        st.error(f"⚠️ 데이터를 불러오지 못했습니다. 잠시 후 새로고침 해주세요. ({error})")
        return

    # 요약 카드
    cols = st.columns(len(tickers))
    for i, ticker in enumerate(tickers):
        df = get_ticker_df(data, ticker, multi)
        label = label_map[ticker]
        if df is None or len(df) < 1:
            cols[i].metric(label, "데이터 없음")
            continue
        last = df["Close"].iloc[-1]
        prev = df["Close"].iloc[-2] if len(df) > 1 else last
        change = last - prev
        pct = (change / prev * 100) if prev else 0
        cols[i].metric(label, f"{last:,.2f}", f"{change:+,.2f} ({pct:+.2f}%)")

    # 개별 차트
    for ticker in tickers:
        label = label_map[ticker]
        df = get_ticker_df(data, ticker, multi)
        with st.expander(label, expanded=False):
            if df is None:
                st.warning(f"{label} 데이터를 표시할 수 없습니다.")
                continue
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=df.index, y=df["Close"], mode="lines", name=label))
            fig.update_layout(
                height=350, template="plotly_white",
                margin=dict(l=10, r=10, t=30, b=10), yaxis_title="가격"
            )
            st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_{ticker}_chart")

    # 비교 차트 (정규화 수익률)
    if len(tickers) > 1:
        st.markdown("**📈 수익률 비교 (%)**")
        fig = go.Figure()
        for ticker in tickers:
            df = get_ticker_df(data, ticker, multi)
            if df is None:
                continue
            norm = (df["Close"] / df["Close"].iloc[0] - 1) * 100
            fig.add_trace(go.Scatter(x=df.index, y=norm, mode="lines", name=label_map[ticker]))
        fig.update_layout(
            height=400, template="plotly_white", yaxis_title="수익률 (%)",
            hovermode="x unified"
        )
        st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_compare")

    # 카테고리 평균 수익률
    returns = []
    for ticker in tickers:
        df = get_ticker_df(data, ticker, multi)
        if df is not None and len(df) > 1:
            ret = (df["Close"].iloc[-1] / df["Close"].iloc[0] - 1) * 100
            returns.append(ret)
    if returns:
        avg_return = sum(returns) / len(returns)
        st.metric(f"{category_name} 평균 수익률", f"{avg_return:+.2f}%")


# ---------------------------
# 사이드바 (공통 설정)
# ---------------------------
st.sidebar.header("⚙️ 설정")
period_option = st.sidebar.selectbox(
    "조회 기간", ["1mo", "3mo", "6mo", "1y", "2y"], index=2
)
if st.sidebar.button("🔄 새로고침"):
    st.cache_data.clear()
    st.rerun()

# ---------------------------
# 탭 구성
# ---------------------------
tab1, tab2, tab3 = st.tabs(["🌱 종자", "🚜 농기계", "🌾 농작물"])

with tab1:
    render_category("🌱 종자 기업", CATEGORIES["🌱 종자"], period_option, "seed")

with tab2:
    render_category("🚜 농기계 기업", CATEGORIES["🚜 농기계"], period_option, "machinery")

with tab3:
    render_category("🌾 농작물(곡물유통) 기업", CATEGORIES["🌾 농작물 (곡물유통/가공)"], period_option, "crop")

st.divider()
st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · 15분 캐시")
