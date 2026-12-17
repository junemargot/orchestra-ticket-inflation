"""실행: uv run python -m src.collect.all --from 2019-01-01"""
import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from src.collect.kopis import KopisClient, month_ranges


def main() -> None:
    parser = argparse.ArgumentParser(description="기간별 데이터 수집 스크립트")
    parser.add_argument(
        "--from",
        dest="start_date",
        type=date.fromisoformat,
        required=True,
        help="조회 시작일 (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--to",
        dest="end_date",
        type=date.fromisoformat,
        default=date.today(),
        help="조회 종료일 (YYYY-MM-DD, 기본값: 오늘)"
    )
    
    args = parser.parse_args()

    # args.start_date, args.end_date는 datetime.date 객체
    print(f"시작일: {args.start_date}")
    print(f"종료일: {args.end_date}")

    # TODO 2: KopisClient 만들기
    client = KopisClient()

    all_items = []
    for start, end in month_ranges(args.start_date, args.end_date):
        items = client.list_performances(start, end)
        all_items.extend(items)
        print(f"{start:%Y-%m}: {len(items)}건")
    
    print(f"합계: {len(all_items)}건")

    # TODO 4: DataFrame으로 바꾸고, mt20id 기준 중복 확인
    #         (생각해볼 것: 9월 25일~10월 5일 공연은 9월, 10월 목록에 둘 다 나올까?)
    df = pd.DataFrame(all_items)
    before = len(df)
    print(df["mt20id"].value_counts().value_counts())
    df = df.drop_duplicates(subset="mt20id")
    print(f"중복 제거: {before}건 -> {len(df)}")

    out_path = Path(__file__).resolve().parents[2] / "data" / "interim" / "performances_list.csv"   
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"저장: {out_path} ({len(df)}건)")

if __name__ == "__main__":
    main()