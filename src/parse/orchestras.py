"""visit=Y 공연에서 악단 이름 후보를 뽑아 사람이 채울 초안 CSV를 만든다.
실행: uv run python -m src.parse.orchestras
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
IN_PATH = ROOT / "data" / "interim" / "performance_details.csv"
OUT_PATH = ROOT / "data" / "reference" / "orchestra_map_draft.csv"

PATTERN = r"([가-힣A-Za-z\.\s]*?(?:필하모닉|필하모니|오케스트라|심포니|교향악단|관현악단|슈타츠카펠레|게반트하우스|콘세르트헤\S*))"
GENERIC = {"필하모닉", "필하모니", "오케스트라", "심포니", "교향악단", "관현악단"}

def clean_title(title: str) -> str:
    title = re.sub(r"제\s?\d+\s?회", " ", title)  # "제320회", "제 12 회" 지우기
    title = re.sub(r"\[.*?\]|\(.*?\)", " ", title)  # [대전], (10.26) 같은 괄호 지우기
    return title


def extract_orchestra(title: str) -> str | None:
    # TODO 2: re.search로 찾고, 찾으면 앞뒤 공백 없앤 이름, 못 찾으면 None
    if not isinstance(title, str):
        return None
    cleaned = clean_title(title)
    match = re.search(PATTERN, cleaned)
    if match:
        name = match.group(1).strip()
        if name in GENERIC:
            return cleaned.strip()
        return name
    return None


def main() -> None:
    d = pd.read_csv(IN_PATH)
    y = d[d["visit"] == "Y"].copy()

    # TODO 3: 공연명(prfnm)마다 extract_orchestra를 적용해 새 열 raw_name 만들기
    y["raw_name"] = y["prfnm"].apply(extract_orchestra)

    # TODO 4: 몇 건이 뽑혔고 몇 건이 None인지 출력
    extracted_count = y["raw_name"].notna().sum()
    none_df = y[y["raw_name"].isna()]
    none_count = len(none_df)

    print(f"전체 visit=Y 공연: {len(y)}건")
    print(f"추출 성공: {extracted_count}건 / 실패(None): {none_count}건")

    if none_count > 0:
        print("\n[추출 실패(None) 공연명 샘플 (최대 10개)]")
        for title in none_df["prfnm"].head(10):
            print(f"     - {title}")
        
    # TODO 5: raw_name별로 묶어서 공연 수와 예시 공연명 하나 만들기
    draft = (
        y.dropna(subset=["raw_name"])
        .groupby("raw_name")
        .agg(count=("mt20id", "size"), example=("prfnm", "first"))
        .sort_values("count", ascending=False)
        .reset_index()
    )

    # TODO 6: 사람이 채울 빈 열 추가 → is_foreign, canonical_name, country
    draft["is_foreign"] = ""
    draft["canonical_name"] = ""
    draft["country"] = ""

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    draft.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
    print(f"\n초안 저장 완료: {OUT_PATH} (총 {len(draft)}개 후보)")


if __name__ == "__main__":
    main()