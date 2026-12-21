"""공연 상세의 가격 텍스트(pcseguidance)를 좌석 등급별 숫자로 펼친다.
실행: uv run python -m src.parse.prices
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
IN_PATH = ROOT / "data" / "interim" / "performance_details.csv"
OUT_PATH = ROOT / "data" / "processed" / "prices_long.csv"

# "R석 250,000원" → ("R석", "250,000")
PRICE_PATTERN = re.compile(r"([^,]+?)\s*([\d,]+)\s*원")


def parse_prices(text) -> list[tuple[str, int]]:
    # TODO 1: text가 문자열이 아니거나 공백뿐이면 빈 리스트 반환
    if not isinstance(text, str) or not text.strip():
        return []

    # TODO 2: "무료"가 들어 있으면 [("전석", 0)] 반환
    if "무료" in text or "초대" in text:
        return [("전석", 0)]

    # TODO 3: PRICE_PATTERN.findall(text)로 (좌석, 금액문자열) 목록을 얻고,
    #         좌석은 앞뒤 공백 제거, 금액은 쉼표 제거 후 int로 바꿔서 리스트로 반환
    result = []
    for seat, price_str in PRICE_PATTERN.findall(text):
        price = int(price_str.replace(",", ""))
        result.append((seat.strip(), price))
    return result


def main() -> None:
    d = pd.read_csv(IN_PATH, keep_default_na=False)

    rows = []
    # TODO 4: d의 각 행에서 parse_prices(pcseguidance)를 돌려,
    #         좌석 하나마다 {"mt20id": ..., "seat": ..., "price": ...} 를 rows에 추가
    for mt20id, text in zip(d["mt20id"], d["pcseguidance"]):
        for seat, price in parse_prices(text):
            rows.append({"mt20id": mt20id, "seat": seat, "price": price})

    out = pd.DataFrame(rows, columns=["mt20id", "seat", "price"])

    # TODO 5: 확인용 출력
    #   - 전체 공연 수 / 가격이 하나라도 뽑힌 공연 수 / 하나도 안 뽑힌 공연 수
    #   - 안 뽑힌 공연 중 텍스트가 비어 있지 않은 것 샘플 10개 (← 파서가 놓친 형식)
    total = len(d)
    parsed_ids = set(out["mt20id"])
    parsed_count = len(parsed_ids)
    failed_df = d[~d["mt20id"].isin(parsed_ids)]
    failed_count = len(failed_df)

    print(f"전체 공연 수: {total}")
    print(f"가격이 하나라도 뽑힌 공연 수: {parsed_count}")
    print(f"하나도 안 뽑힌 공연 수: {failed_count}")

    non_empty_failed = failed_df[failed_df["pcseguidance"].str.strip() != ""]
    print(f"\n안 뽑힌 공연 중 텍스트가 비어 있지 않은 것 ({len(non_empty_failed)}건, 최대 10개 샘플):")
    for text in non_empty_failed["pcseguidance"].head(10):
        print(f"   - {text!r}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
    print(f"\n저장 완료: {OUT_PATH} ({len(out)}행)")


if __name__ == "__main__":
    main()