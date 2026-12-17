"""실행: uv run python -m src.collect.details --limit 20   (테스트)
        uv run python -m src.collect.details              (전체)
"""
import argparse
from pathlib import Path

import pandas as pd

from src.collect.kopis import KopisApiError, KopisClient

ROOT = Path(__file__).resolve().parents[2]
IN_PATH = ROOT / "data" / "interim" / "orchestra_candidates.csv"
OUT_PATH = ROOT / "data" / "interim" / "performance_details.csv"

# 분석에 쓸 열
COLUMNS = [
    "mt20id", "prfnm", "prfpdfrom", "prfpdto", "fcltynm", "mt10id", "area",
    "prfcast", "prfcrew", "pcseguidance", "visit",
    "entrpsnm", "prfruntime", "prfage", "dtguidance", "updatedate",
]


def main() -> None:
    # TODO 1: argparse로 --limit 받기 (정수, 기본값 None = 전체)
    parser = argparse.ArgumentParser(description="공연 상세 데이터 처리 스크립트")
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="처리할 최대 건수 (미지정시 전체)"
    )
    
    args = parser.parse_args()

    cand = pd.read_csv(IN_PATH)
    ids = cand["mt20id"].tolist()

    # TODO 2: limit가 있으면 ids를 앞에서부터 limit개만 남기기
    if args.limit is not None:
        ids = ids[:args.limit]

    client = KopisClient()
    rows = []
    failed = []
    total = len(ids)

    # TODO 3: ids를 돌면서 상세 받기
    for i, mt20id in enumerate(ids, 1):
        try:
            detail = client.performance_detail(mt20id)
            if detail:
                rows.append(detail)
            else:
                failed.append(mt20id)
        except KopisApiError:
            raise
        except Exception as e:
            print(f"[실패] {mt20id}: {e}")
            failed.append(mt20id)
        
        if i % 100 == 0 or i == total:
            print(f"{i}/{total}")

    # TODO 4: rows를 DataFrame으로 바꾸고 COLUMNS만 남기기
    df = pd.DataFrame(rows).reindex(columns=COLUMNS)

    # TODO 5: 저장하고, 성공/실패 건수 출력
    #         실패한 ID가 있으면 앞 10개도 출력
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")

    print(f"저장 완료: {OUT_PATH}")
    print(f"성공: {len(rows)}건 / 실패: {len(failed)}건")
    if failed:
        print(f"실패 ID (앞 10개): {failed[:10]}")


if __name__ == "__main__":
    main()