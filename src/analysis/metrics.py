"""가설별 핵심 숫자 계산. 대시보드가 이 파일의 함수를 불러 쓴다."""
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "orchestra.duckdb"
DASHBOARD_DIR = ROOT / "data" / "dashboard"   # 배포용 CSV
SPECIAL = "시야|학생|만원|휠체어|장애"   # 최저가 계산에서 뺄 특별 좌석


def load_shows(con) -> pd.DataFrame:
    """공연 하나당 한 줄. top = 최고가, reg_* = 특별 좌석을 뺀 일반 등급 기준"""
    return con.execute("""
        WITH s AS (
            SELECT *, regexp_matches(seat, ?) AS special
            FROM foreign_prices
            WHERE NOT is_ensemble AND canonical_name IS NOT NULL
        )
        SELECT mt20id, canonical_name AS orchestra, currency, prfnm AS title, fcltynm AS venue, ym,
               strptime(ym || '01', '%Y%m%d')                AS month,
               CAST(left(ym, 4) AS INT)                      AS year,
               MAX(price)                                    AS top,
               MAX(real_price)                               AS top_real,
               MAX(real_price) FILTER (WHERE NOT special)    AS reg_top,
               MIN(real_price) FILTER (WHERE NOT special)    AS reg_bottom,
               COUNT(*)        FILTER (WHERE NOT special)    AS n_tiers
        FROM s
        GROUP BY ALL
        ORDER BY month, mt20id
    """, [SPECIAL]).df()


def h1(shows: pd.DataFrame) -> pd.DataFrame:
    """같은 악단의 처음과 마지막 내한: 실질 최고가 변화율"""
    d = shows.dropna(subset=["top_real"])
    yearly = d.groupby(["orchestra", "year"], as_index=False)["top_real"].max().sort_values("year")
    g = yearly.groupby("orchestra")
    out = pd.DataFrame({
        "first_year": g["year"].first(), "last_year": g["year"].last(),
        "first_real": g["top_real"].first(), "last_real": g["top_real"].last(),
        "n_years": g.size(),
    }).reset_index()
    out = out[out["n_years"] >= 2].copy()
    out["change_pct"] = ((out["last_real"] / out["first_real"] - 1) * 100).round(1)
    return out.sort_values("change_pct", ascending=False)


def yearly_reps(shows: pd.DataFrame) -> pd.DataFrame:
    """악단 × 연도의 대표 공연. 최고가가 같으면 최저가가 낮은 공연, 그것도 같으면 공연 ID"""
    d = shows[(shows["n_tiers"] >= 2) & shows["reg_top"].notna()]
    return (d.sort_values(["reg_top", "reg_bottom", "mt20id"], ascending=[True, False, True])
             .groupby(["orchestra", "year"]).tail(1).sort_values("year"))


def h3(shows: pd.DataFrame) -> pd.DataFrame:
    """같은 악단의 처음과 마지막 내한: 최고가 ÷ 최저가 배율"""
    reps = yearly_reps(shows).copy()
    reps["ratio"] = (reps["reg_top"] / reps["reg_bottom"]).round(2)
    g = reps.groupby("orchestra")["ratio"]
    out = pd.DataFrame({"first_ratio": g.first(), "last_ratio": g.last(), "n_years": g.size()})
    return out[out["n_years"] >= 2].reset_index()


def r2(shows: pd.DataFrame) -> pd.DataFrame:
    """코로나 이전 대표 공연과 이후 첫 내한의 대표 공연: 실질 최고가 변화율"""
    before = yearly_reps(shows[shows["ym"] <= "202002"]).groupby("orchestra").tail(1)
    after = yearly_reps(shows[shows["ym"] >= "202201"]).groupby("orchestra").head(1)
    out = before[["orchestra", "reg_top"]].merge(
        after[["orchestra", "reg_top"]], on="orchestra", suffixes=("_before", "_after"))
    out["change_pct"] = ((out["reg_top_after"] / out["reg_top_before"] - 1) * 100).round(1)
    return out


def h2(shows: pd.DataFrame, fx: pd.DataFrame) -> pd.DataFrame:
    """같은 악단의 연속된 두 내한: 환율 변화율과 실질 최고가 변화율"""
    d = shows.dropna(subset=["top_real"])
    reps = (d.sort_values(["top_real", "mt20id"], ascending=[True, False])
             .groupby(["orchestra", "year"]).tail(1)
             .merge(fx, on=["ym", "currency"])
             .sort_values(["orchestra", "year"]))
    g = reps.groupby("orchestra")
    reps["fx_chg"] = ((reps["rate"] / g["rate"].shift() - 1) * 100).round(1)
    reps["real_chg"] = ((reps["top_real"] / g["top_real"].shift() - 1) * 100).round(1)
    return reps.dropna(subset=["fx_chg"])[["orchestra", "year", "fx_chg", "real_chg"]]


if __name__ == "__main__":
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        shows = load_shows(con)
        fx = con.execute("SELECT ym, currency, rate FROM fx").df()
    a, b, c, d = h1(shows), h3(shows), r2(shows), h2(shows, fx)
    print(f"H1 | {len(a)}곳, 중앙값 {a['change_pct'].median():+.1f}%, 상승 {(a['change_pct'] > 0).sum()}곳")
    print(f"H3 | {len(b)}곳, 커짐 {(b['last_ratio'] > b['first_ratio']).sum()} / 작아짐 {(b['last_ratio'] < b['first_ratio']).sum()}")
    print(f"R2 | {len(c)}곳, 중앙값 {c['change_pct'].median():+.1f}%, 상승 {(c['change_pct'] > 0).sum()}곳")
    print(f"H2 | {len(d)}쌍, 환율 하락 {(d['fx_chg'] < 0).sum()}쌍")
    print(f"물가 미발표로 제외 | {shows['top_real'].isna().sum()}건")