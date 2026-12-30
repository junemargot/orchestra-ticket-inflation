"""CSV들을 DuckDB 한 파일로 묶고 분석용 뷰를 만든다.
실행: uv run python -m src.load.build_db
"""
from pathlib import Path

import duckdb
import pandas as pd

from src.parse.orchestras import extract_orchestra

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "orchestra.duckdb"
DETAILS = ROOT / "data" / "interim" / "performance_details.csv"
MAP = ROOT / "data" / "reference" / "orchestra_map.csv"
OVERRIDE = ROOT / "data" / "reference" / "performance_override.csv" # 악단 잘못 추출 수정
SEAT_OVERRIDE = ROOT / "data" / "reference" / "seat_override.csv" # 좌석명 오타 수정
PRICES = ROOT / "data" / "processed" / "prices_long.csv"
CPI = ROOT / "data" / "processed" / "cpi_monthly.csv"
FX = ROOT / "data" / "processed" / "fx_monthly.csv"

# 공연 제목에 이 단어가 있으면 앙상블(실내악) 공연으로 봄
ENSEMBLE_WORDS = ["앙상블", "콰르텟", "퀸텟", "트리오", "카메라타", "멤버", "첼리스트", "브라스", 
                    "듀오", "리사이틀", "필하모닉스", "콰이어", "친구들",
                    r"(필하모닉|카펠레|카펠라|심포니)\s*(체임버|챔버|쳄버)"]  # 큰 악단의 단원 체임버 투어
SCREENING_WORDS = ["영상화", "상영", "SCREEN", "스크린"]

# 규칙으로 못 잡는 예외 - 직접 확인한 공연만, 이유와 함께 표기
MANUAL_EXCLUDE = {
    "PF160341": "영상 상영회 (JCC 아트센터, 빈 필 신년음악회)",
    "PF193578": "영상 상영회 (JCC 아트센터, 빈 필 여름 음악회)",
    "PF232518": "영상 상영회 (JCC 아트센터, 빈 필 신년음악회)",
    "PF241959": "국내 축제 악단 공연. 제목의 '빈 필하모닉의 뮤지션'으로 잘못 매칭",
}


def build_performances() -> pd.DataFrame:
    d = pd.read_csv(DETAILS, keep_default_na=False)
    # TODO 1: raw_name 열 — prfnm에 extract_orchestra 적용
    d["raw_name"] = d["prfnm"].apply(extract_orchestra)

    # TODO 2: ym 열 — prfpdfrom("2024.10.26")을 "202410"으로
    d["ym"] = d["prfpdfrom"].str[:7].str.replace(".", "", regex=False)

    # TODO 3: is_ensemble 열 — prfnm에 ENSEMBLE_WORDS 중 하나라도 있으면 True
    pattern = "|".join(ENSEMBLE_WORDS)
    d["is_ensemble"] = d["prfnm"].str.contains(pattern, na=False)
    d["is_screening"] = d["prfnm"].str.contains("|".join(SCREENING_WORDS), case=False, na=False)
    d["is_excluded"] = d["mt20id"].isin(MANUAL_EXCLUDE.keys())

    cols = ["mt20id", "prfnm", "prfpdfrom", "ym", "fcltynm", "area", "visit", "raw_name", "is_ensemble", "is_screening", "is_excluded"]
    return d[cols]


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()  # 매번 새로 만든다 (원본은 CSV, DB는 결과물)
    con = duckdb.connect(str(DB_PATH))

    perf = build_performances()
    con.execute("CREATE TABLE performances AS SELECT * FROM perf")  # 파이썬 변수 perf를 그대로 읽음

    # TODO 4: 나머지 CSV 4개를 테이블로 — orchestra_map, prices, cpi, fx
    #   예) con.execute(f"CREATE TABLE cpi AS SELECT * FROM read_csv('{CPI}', types={{'ym': 'VARCHAR'}})")
    #   cpi, fx는 ym을 VARCHAR로 읽어야 함 (이유는 아래 '생각해볼 점')
    con.execute(f"CREATE TABLE orchestra_map AS SELECT * FROM read_csv('{MAP}')")
    con.execute(f"CREATE TABLE performance_override AS SELECT * FROM read_csv('{OVERRIDE}')")
    con.execute(f"CREATE TABLE seat_override AS SELECT * FROM read_csv('{SEAT_OVERRIDE}')")
    con.execute(f"CREATE TABLE prices AS SELECT * FROM read_csv('{PRICES}')")
    con.execute(f"CREATE TABLE cpi AS SELECT * FROM read_csv('{CPI}', types={{'ym': 'VARCHAR'}})")
    con.execute(f"CREATE TABLE fx AS SELECT * FROM read_csv('{FX}', types={{'ym': 'VARCHAR'}})")

    # TODO 5: 분석용 뷰 foreign_prices 만들기 (SQL 직접 작성, 조건은 아래 표)
    con.execute("""
        CREATE VIEW foreign_prices AS
        SELECT
            p.mt20id,
            p.prfnm,
            p.prfpdfrom,
            p.ym,
            p.fcltynm,
            p.area,
            p.is_ensemble AND o.mt20id IS NULL AS is_ensemble,   -- 직접 확인한 공연은 앙상블 규칙보다 우선
            COALESCE(o.canonical_name, m.canonical_name) AS canonical_name,   -- 바로잡은 값이 있으면 먼저 쓴다
            COALESCE(o.country, m.country)               AS country,
            COALESCE(o.currency, m.currency)             AS currency,
            COALESCE(so.corrected_seat, pr.seat)           AS seat,
            pr.price,
            c.cpi,
            pr.price * 100 / c.cpi AS real_price,
            f.rate AS fx_rate
        FROM performances p
        LEFT JOIN orchestra_map m
          ON p.raw_name = m.raw_name
        LEFT JOIN performance_override o
          ON p.mt20id = o.mt20id
        JOIN prices pr
          ON p.mt20id = pr.mt20id
        LEFT JOIN seat_override so
          ON pr.mt20id = so.mt20id AND pr.seat = so.seat AND pr.price = so.price
        LEFT JOIN cpi c
          ON p.ym = c.ym
        LEFT JOIN fx f
          ON p.ym = f.ym AND COALESCE(o.currency, m.currency) = f.currency
        WHERE (o.mt20id IS NOT NULL
               OR (m.is_foreign = 'Y' AND (p.visit = 'Y' OR m.canonical_name IS NOT NULL)))
          AND NOT p.is_screening
          AND NOT p.is_excluded
          AND pr.price > 0
    """)

    # TODO 6: 확인용 출력 (아래 '기대 결과'와 비교)
    #   예) print(con.execute("SELECT COUNT(*), COUNT(DISTINCT mt20id) FROM foreign_prices").fetchone())
    row_count, performance_count = con.execute(
        "SELECT COUNT(*), COUNT(DISTINCT mt20id) FROM foreign_prices"
    ).fetchone()
    print(f"foreign_prices: 총 {row_count}행 / 공연 {performance_count}건")

    for tbl in ["performances", "orchestra_map", "prices", "cpi", "fx"]:
        count = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        print(f"   - {tbl}: {count}행")

    con.close()


if __name__ == "__main__":
    main()