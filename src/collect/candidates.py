"""실행: uv run python -m src.collect.candidates"""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
IN_PATH = ROOT / "data" / "interim" / "performances_list.csv"
OUT_PATH = ROOT / "data" / "interim" / "orchestra_candidates.csv"

KEYWORDS = [
    # 한국어 일반 단어
    "필하모닉", "필하모니", "오케스트라", "심포니", "교향악", "관현악", "내한",
    # 외국어 일반 단어
    "Philharmoni", "Orchestr", "Symphon", "Sinfoni",
    # 악단 이름
    "콘세르트헤", "Concertgebouw", "Royal", "로열",
    "슈타츠카펠레", "Staatskapelle", "Dresden",
    "베를린", "Berliner",
    "Wiener",
    "런던", "London",
    "바이에른", "Bayerischen",
    "Gewandhaus", "라이프치히", "게반트하우스", "Leipzig",
    "체칠리아", "Cecilia",
    "체코", "Czech",
    "뉴욕", "New York",
    "보스턴", "Boston",
    "시카고", "Chicago",
    "클리블랜드", "Cleveland",
    "필라델피아", "Philadelphia",
    "로스앤젤레스", "Los Angeles",
    "샌프란시스코", "San Francisco",
    "몬트리올", "Montr",
    "NHK",
    "도쿄", "Tokyo",
    "이스라엘", "Israel",
    "시드니", "Sydney",
    "상트페테르부르크", "Petersburg",
    "마린스키", "Mariinsky",
    "바르샤바", "Warsaw",
    "폴란드", "Polish"
]


def main() -> None:
    df = pd.read_csv(IN_PATH)

    keyword_pattern = re.compile(
        "|".join(re.escape(k) for k in KEYWORDS),
        re.IGNORECASE
    )

    mask = df["prfnm"].str.contains(keyword_pattern, na=False)
    filtered_df = df[mask].copy()

    counts = {}
    for kw in KEYWORDS:
        hit = df["prfnm"].str.contains(kw, case=False, na=False, regex=False)
        others = [re.escape(k) for k in KEYWORDS if k != kw]
        hit_others = df["prfnm"].str.contains("|".join(others), case=False, na=False)
        only = hit & ~hit_others
        counts[kw] = (hit.sum(), only.sum())
    
    for kw, (total, only_n) in sorted(counts.items(), key=lambda x: x[1][1], reverse=True):
        print(f"{kw:<16}: {total:>5}건 (이 키워드만: {only_n:>4}건)")       

    print(f"전체 {len(df)}건 중 후보 {len(filtered_df)}건")

    # 검산: '내한'이 키워드에 있으니, 후보가 아닌 공연 중 '내한'이 들어간 건 0건이어야 한다
    missed = df[~mask & df["prfnm"].str.contains("내한", na=False, regex=False)]
    print(f"검산 - 후보 밖의 '내한' 공연: {len(missed)}건 (0이어야 정상)")

    filtered_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
    print(f"저장: {OUT_PATH} ({len(filtered_df)}건)")


if __name__ == "__main__":
    main()