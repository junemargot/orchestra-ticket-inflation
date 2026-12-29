from pathlib import Path
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from src.analysis.metrics import DASHBOARD_DIR, h1, h2, h3, h5, h6, r2

UP, DOWN = "#e34948", "#2a78d6"   # 오름=빨강, 내림=파랑

st.set_page_config(page_title="내한 오케스트라 티켓값", page_icon="🎻", layout="wide")


@st.cache_data
def load(mtime: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """mtime: CSV 수정 시각. 파일이 바뀌면 캐시를 다시 만든다"""
    shows = pd.read_csv(DASHBOARD_DIR / "shows.csv", dtype={"ym": str, "tier": str}, parse_dates=["month"])
    fx = pd.read_csv(DASHBOARD_DIR / "fx.csv", dtype={"ym": str})
    return shows, fx


all_shows, fx = load((DASHBOARD_DIR / "shows.csv").stat().st_mtime)
shows = all_shows.dropna(subset=["top_real"])   # 물가가 발표된 달까지만
n_no_cpi = len(all_shows) - len(shows)

same = h1(shows)
same["direction"] = same["change_pct"].gt(0).map({True: "상승", False: "하락"})
gap, covid, pairs, region = h3(shows), r2(shows), h2(shows, fx), h6(shows)
seoul = region[region["compare"] == "서울 ÷ 서울 외 전체"]
soloist = h5(shows)
with_soloist = soloist[soloist["compare"] == "A. 협연자 있음 ÷ 없음 (모든 연도)"]

# ── 1. 제목과 핵심 결과 ─────────────────────────────
st.html(Path(__file__).parent / "style.css")   # 색·글꼴·배치는 style.css에서 관리

wider, narrower = (gap["last_ratio"] > gap["first_ratio"]).sum(), (gap["last_ratio"] < gap["first_ratio"]).sum()
# (질문, 숫자, 2026년 12월 기준 해석, 비교 대상)
facts = [
    ("H1 물가보다 더 올랐나", f"{same['change_pct'].median():+.1f}%", "부분적으로 그렇다",
    f"같은 악단 {len(same)}곳 중 {(same['change_pct'] > 0).sum()}곳 상승"),
    ("H3 좌석 격차가 커졌나", f"{wider} / {narrower}곳", "한쪽으로 벌어지지 않았다",
    f"같은 악단 {len(gap)}곳, 커짐 / 작아짐"),
    ("R2 코로나 전후로 달라졌나", f"{covid['change_pct'].median():+.1f}%", "올랐지만 원인은 단정할 수 없다",
    f"같은 악단 {len(covid)}곳 중 {(covid['change_pct'] > 0).sum()}곳 상승"),
    ("H2 환율이 내리면 내리나", f"{(pairs['fx_chg'] < 0).sum()} / {len(pairs)}쌍", "사례가 부족해 판단 보류",
    "연속된 두 내한 중 환율이 내린 경우"),
    ("H5 협연자가 있으면 비싼가", f"{with_soloist['ratio'].median():.2f}배", "비싼 경향, 유명도는 판단 보류",
    f"같은 악단 {len(with_soloist)}곳 중 {(with_soloist['ratio'] > 1).sum()}곳"),
    ("H6 서울이 더 비싼가", f"{seoul['ratio'].median():.2f}배", "그렇다, 원인은 단정할 수 없다",
    f"같은 악단·같은 해 {len(seoul)}쌍 중 {(seoul['ratio'] > 1).sum()}쌍"),
]
cards = "".join(f'<div class="fact"><div class="q">{q}</div><div class="n">{n}</div>'
                f'<div class="a">{a}</div><div class="d">{d}</div></div>' for q, n, a, d in facts)

st.html(f"""
<section class="hero">
  <h1>내한 오케스트라 티켓값은 왜, <br />어떻게 오르는가</h1>
  <p class="lede">
    해외 오케스트라 내한 공연 티켓값, 정말 매년 비싸지고 있을까? 공연 데이터에서 물가 상승을 빼고, 같은 악단끼리 비교했습니다.
  </p>
  <div class="facts">{cards}</div>
  <p class="period">KOPIS {shows['month'].min():%Y-%m} ~ {shows['month'].max():%Y-%m} · 내한 공연 {len(shows)}건 ·
  실질 가격은 2025년 원화 기준 · 물가 미발표로 제외 {n_no_cpi}건 · 해석은 2026년 12월 분석 기준</p>
</section>
""")

with st.expander("이 대시보드 읽는 법 · 데이터 안내", expanded=True):
    st.markdown("""
**이 대시보드는 무엇을 보여주나요?**
- 해외 오케스트라의 내한 공연 티켓값이 실제로 얼마나 올랐는지, 6가지 질문(H1 물가 제외 가격, H3
좌석 격차, R2 코로나 전후, H2 환율, H5 협연자, H6 지역)으로 나눠 확인했습니다.
- 위쪽 **6개 카드**는 전체 분석의 핵심 결론이고, 아래 **두 차트**에서는 개별 악단의 티켓값 추이와
같은 악단의 처음·마지막 내한 비교를 직접 살펴볼 수 있습니다.

**차트를 볼 때 알아두면 좋은 개념**
- **명목 가격 vs 실질 가격**: 명목은 공연 당시 실제로 찍힌 정가이고, 실질은 소비자물가지수(CPI, 2025년=100)로 환산해 *"2025년 돈 가치로 따지면 얼마인지"* 맞춘 가격입니다.
- **왜 '같은 악단'끼리 비교하나요?**: 연도별 전체 평균은 그해 어떤 악단이 왔는지에 따라 크게 출렁이기 때문에, 같은 악단이 2개 연도 이상 방문한 경우만 모아 처음과 마지막 해를 비교했습니다.
- **대표 가격(최고가)**: 공연마다 좌석 등급 이름(VIP/R/S, 1층/2층 등)이 달라, 본 공연의 가장 비싼 좌석 가격을 기준으로 비교했습니다. 앙상블·실내악·영상상영회 등은 제외했습니다.

**읽을 때 주의할 점 (데이터 한계)**
- KOPIS에 등록된 **표시 정가**만 반영되어 있어, 할인·패키지·초대권 가격이나 실제 판매량(매진 여부)은 알 수 없습니다.
- 같은 악단이라도 **지휘자·협연자나 공연장**에 따라 티켓값이 달라질 수 있으며, H5(협연자) 외의 질문에서는 이 차이를 분리하지 않았습니다.
- H2(환율)와 R2(코로나 전후)는 표본과 하락기 데이터가 적고, H5의 유명도는 비교 방법에 따라 결과가 달라, 판단 보류 또는 제한적 해석으로 표기했습니다.
- 2019년 상반기는 KOPIS 등록이 덜 된 시기이고, 2020~2021년은 코로나로 내한 공연이 거의 없습니다.

**출처**: KOPIS 오픈API(공연 목록·상세), KOSIS(소비자물가지수), 한국은행 ECOS(월평균 환율)
    """)

# ── 2. 악단 하나 골라 보기 ───────────────────────────
st.subheader("악단별 티켓값")
names = sorted(same["orchestra"])
name = st.selectbox("악단", names, index=names.index("Vienna Philharmonic"))
one = shows[shows["orchestra"] == name]

long = one.melt(id_vars=["month", "title", "venue"], value_vars=["top", "top_real"],
                var_name="kind", value_name="won")
long["kind"] = long["kind"].map({"top": "명목 (당시 가격)", "top_real": "실질 (2025년 원화)"})
long["man"] = long["won"] / 10000   # 만원 단위

points = alt.Chart(long).mark_circle(size=90, opacity=0.85).encode(
    x=alt.X("month:T", title=None, axis=alt.Axis(format="%Y", tickCount="year")),
    y=alt.Y("man:Q", title="최고가 (만원)"),
    color=alt.Color("kind:N", title=None, legend=alt.Legend(orient="top"),
                    scale=alt.Scale(domain=["명목 (당시 가격)", "실질 (2025년 원화)"], range=["#2a78d6", "#eb6834"])),
    tooltip=[alt.Tooltip("title", title="공연"), alt.Tooltip("venue", title="공연장"),
             alt.Tooltip("month:T", title="시기", format="%Y-%m"),
             alt.Tooltip("kind", title="구분"), alt.Tooltip("won:Q", title="최고가 (원)", format=",.0f")],
)
st.altair_chart(points, width="stretch")

with st.expander("표로 보기"):
    table = one[["year", "title", "venue", "top", "top_real"]].copy()
    table["top_real"] = table["top_real"].round().astype(int)
    table.columns = ["연도", "공연", "공연장", "명목 최고가 (원)", "실질 최고가 (원)"]
    st.dataframe(table, hide_index=True)

st.divider()

# ── 3. 가설별 차트 ───────────────────────────────────
BEFORE, AFTER = "#8c8c8c", "#8763d8"   # 이전=회색, 이후=보라


def dumbbell(df, before, after, labels, x_title, fmt):
    """악단마다 이전 값과 이후 값을 점 두 개로 찍고 선으로 잇는다"""
    order = df.sort_values(after, ascending=False)["orchestra"].tolist()
    y = alt.Y("orchestra:N", title=None, sort=order, axis=alt.Axis(labelLimit=300))
    tips = [alt.Tooltip("orchestra", title="악단"),
            alt.Tooltip(f"{before}:Q", title=labels[0], format=fmt),
            alt.Tooltip(f"{after}:Q", title=labels[1], format=fmt)]
    line = alt.Chart(df).mark_rule(strokeWidth=2, color="#b5b5b5").encode(
        x=alt.X(f"{before}:Q", title=x_title, axis=alt.Axis(orient="top", tickCount=8)),
        x2=f"{after}:Q", y=y, tooltip=tips)
    dots = alt.Chart(df).transform_fold([before, after], as_=["when", "value"]).transform_calculate(
        label=f"datum.when === '{before}' ? '{labels[0]}' : '{labels[1]}'",
    ).mark_circle(size=110, opacity=1).encode(
        x="value:Q", y=y, tooltip=tips,
        color=alt.Color("label:N", title=None, legend=alt.Legend(orient="top"),
                        scale=alt.Scale(domain=labels, range=[BEFORE, AFTER])))
    return (line + dots).properties(height=alt.Step(24))

def ratio_chart(comparison, first_label, second_label, axis_range, axis_ticks):
    """비교마다 악단별 배율을 점으로 찍고 중앙값을 검은 선으로 표시한다"""
    comparison = comparison.copy()
    comparison["year"] = comparison["year"].astype(str)
    order = comparison["compare"].unique().tolist()
    comparison["jitter"] = np.random.default_rng(0).uniform(-1, 1, len(comparison))   # 점이 겹치지 않게 위아래로 흩는다
    medians = comparison.groupby("compare", as_index=False)["ratio"].median()
    medians["label"] = medians["ratio"].map("중앙값 {:.2f}배".format)
    x = alt.X("ratio:Q", title="최고가 배율 (배, 로그 눈금)",
              scale=alt.Scale(type="log", domain=axis_range, nice=False), axis=alt.Axis(values=axis_ticks, format="~g"))
    y = alt.Y("compare:N", title=None, sort=order, axis=alt.Axis(labelLimit=300))
    tooltip = [alt.Tooltip("orchestra", title="악단"), alt.Tooltip("year:N", title="연도"),
               alt.Tooltip("price_a:Q", title=f"{first_label} 최고가 (원)", format=",.0f"),
               alt.Tooltip("price_b:Q", title=f"{second_label} 최고가 (원)", format=",.0f"),
               alt.Tooltip("ratio:Q", title="배율 (배)", format=".2f")]
    dots = alt.Chart(comparison).mark_circle(size=70, opacity=0.55, color=AFTER).encode(
        x=x, y=y, yOffset=alt.YOffset("jitter:Q", scale=alt.Scale(domain=[-2, 2])), tooltip=tooltip)
    one_line = alt.Chart(pd.DataFrame({"ratio": [1]})).mark_rule(color="#8c8c8c").encode(x="ratio:Q")
    median_ticks = alt.Chart(medians).mark_tick(color="#111111", thickness=3, size=50).encode(x=x, y=y)
    median_labels = alt.Chart(medians).mark_text(dy=-36, color="#111111", fontWeight="bold").encode(x=x, y=y, text="label")
    return (one_line + dots + median_ticks + median_labels).properties(height=420)



st.subheader("질문별로 자세히 보기")
tab1, tab3, tab_r2, tab2, tab5, tab6 = st.tabs(["H1 물가보다 더 올랐나", "H3 좌석 격차", "R2 코로나 전후", "H2 환율", "H5 협연자", "H6 지역"])

with tab1:
    st.caption("같은 악단이 처음 온 해와 마지막으로 온 해의 실질 최고가를 비교했습니다.")
    bars = alt.Chart(same).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X("change_pct:Q", title="변화율 (%)", axis=alt.Axis(orient="top", tickCount=8)),
        y=alt.Y("orchestra:N", title=None, sort="-x", axis=alt.Axis(labelLimit=300)),
        color=alt.Color("direction:N", title=None, legend=alt.Legend(orient="top"),
                        scale=alt.Scale(domain=["상승", "하락"], range=[UP, DOWN])),
        tooltip=[alt.Tooltip("orchestra", title="악단"),
                 alt.Tooltip("first_year", title="처음"), alt.Tooltip("last_year", title="마지막"),
                 alt.Tooltip("first_real:Q", title="처음 실질가", format=",.0f"),
                 alt.Tooltip("last_real:Q", title="마지막 실질가", format=",.0f"),
                 alt.Tooltip("change_pct:Q", title="변화율 (%)", format="+.1f")],
    ).properties(height=alt.Step(22))
    st.altair_chart(bars, width="stretch")

with tab3:
    st.caption("배율 = 최고가 ÷ 최저가. 보라색 점이 회색 점보다 오른쪽에 있으면 좌석 간 격차가 커진 악단입니다.")
    st.altair_chart(dumbbell(gap, "first_ratio", "last_ratio", ["처음 내한", "마지막 내한"],
                             "최고가 ÷ 최저가 (배)", ".2f"), width="stretch")

with tab_r2:
    st.caption(f"코로나 전후로 모두 온 악단은 {len(covid)}곳뿐입니다. 공연장이 바뀐 악단도 있어 원인을 단정할 수 없습니다.")
    covid["before_man"] = covid["reg_top_before"] / 10000
    covid["after_man"] = covid["reg_top_after"] / 10000
    st.altair_chart(dumbbell(covid, "before_man", "after_man", ["코로나 이전", "이후 첫 내한"],
                             "실질 최고가 (만원)", ".1f"), width="stretch")

with tab2:
    st.caption("점 하나는 같은 악단의 연속된 두 내한입니다. 세로선 왼쪽이 환율이 내린 경우입니다. "
               "맨 위에 떨어져 있는 점은 해마다 공연장과 협연자가 크게 바뀌는 신년 투어 악단입니다.")
    zero = pd.DataFrame({"zero": [0]})
    vline = alt.Chart(zero).mark_rule(color="#8c8c8c").encode(x="zero:Q")
    hline = alt.Chart(zero).mark_rule(color="#8c8c8c").encode(y="zero:Q")
    dots = alt.Chart(pairs).mark_circle(size=90, opacity=0.8, color=AFTER).encode(
        x=alt.X("fx_chg:Q", title="환율 변화 (%)", axis=alt.Axis(tickCount=8)),
        y=alt.Y("real_chg:Q", title="실질 최고가 변화 (%)", axis=alt.Axis(tickCount=6)),
        tooltip=[alt.Tooltip("orchestra", title="악단"), alt.Tooltip("year", title="다시 온 해"),
                 alt.Tooltip("fx_chg:Q", title="환율 변화 (%)", format="+.1f"),
                 alt.Tooltip("real_chg:Q", title="실질 최고가 변화 (%)", format="+.1f")])
    st.altair_chart((vline + hline + dots).properties(height=420), width="stretch")

with tab5:
    st.caption("점 하나가 악단 하나입니다. 같은 악단의 서울 공연끼리 실질 최고가를 비교했고, 1배보다 오른쪽이면 앞쪽 그룹이 더 비쌉니다. "
               "검은 선은 중앙값입니다.")
    st.altair_chart(ratio_chart(soloist, "앞쪽 그룹", "뒤쪽 그룹", [0.7, 1.9], [0.75, 1, 1.25, 1.5, 1.75]), width="stretch")
    st.markdown("""
- **A. 협연자가 있는 공연은 더 비싼 경향이 있습니다.** 지휘자와 곡목도 함께 달라져, 협연자 때문이라고 단정할 수는 없습니다.
- **B. 유명한 협연자일수록 더 비싼지는 판단 보류입니다.** 같은 해끼리 비교하면 차이가 보이지 않았습니다.
- **1단계**는 공연 당시 메이저 음반사(도이치 그라모폰, 데카, 소니, 워너) 전속인 협연자입니다. 분류표는 LLM이 작성한 것을 기반으로 점검했습니다.    
""")

with tab6:
    st.caption("점 하나는 같은 악단이 같은 해에 두 지역에서 연 공연의 최고가 배율입니다(명목 가격). "
               "1배보다 오른쪽이면 앞쪽 지역이 더 비쌉니다. 검은 선은 중앙값입니다.")
    st.altair_chart(ratio_chart(region, "앞쪽 지역", "뒤쪽 지역", [0.3, 15], [0.5, 1, 2, 5, 10]), width="stretch")

st.divider()
st.caption("출처: (재)예술경영지원센터 공연예술통합전산망(www.kopis.or.kr) · KOSIS 소비자물가지수 · 한국은행 ECOS")