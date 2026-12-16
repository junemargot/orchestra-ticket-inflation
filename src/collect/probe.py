"""Phase 0 탐색: 데이터로 가설을 검증할 수 있는지 빠르게 본다.

실행: uv run python -m src.collect.probe --month 2024-10 --details 50

확인하는 것
1. 한 달 동안 클래식 공연이 몇 건인지
2. 내한(visit) 플래그가 실제로 채워져 있는지, 몇 건이 Y인지
3. 가격(pcseguidance) 텍스트가 어떤 모양인지
4. 출연진(prfcast)에서 악단·협연자를 뽑을 수 있을지
5. 연령·성별 같은 관객 정보 필드가 있는지
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from src.collect.kopis import KopisClient

OUT = Path(__file__).resolve().parents[2] / "data" / "interim"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default="2024-10", help="YYYY-MM")
    ap.add_argument("--details", type=int, default=50, help="상세 조회할 건수")
    args = ap.parse_args()

    y, m = map(int, args.month.split("-"))
    start = date(y, m, 1)
    end = (start + timedelta(days=32)).replace(day=1) - timedelta(days=1)

    client = KopisClient()
    items = client.list_performances(start, end)
    print(f"\n[1] {args.month} 클래식 공연 목록: {len(items)}건")

    details = []
    for it in items[: args.details]:
        details.append(client.performance_detail(it["mt20id"]))
    df = pd.DataFrame(details)

    print(f"\n[상세 필드 목록] ({len(df.columns)}개)\n  " + ", ".join(df.columns))

    print("\n[2] 내한(visit) 값 분포:", dict(Counter(df.get("visit", pd.Series(dtype=str)).fillna("<없음>"))))

    print("\n[3] 가격 텍스트 샘플 (15건)")
    for p in df.get("pcseguidance", pd.Series(dtype=str)).dropna().head(15):
        print("   ", p)

    visit = df[df.get("visit") == "Y"] if "visit" in df else df.iloc[0:0]
    print(f"\n[4] 내한 공연 출연진·가격 ({len(visit)}건)")
    for _, r in visit.iterrows():
        print(f"   - {r.get('prfnm')} | {r.get('prfcast')} | {r.get('pcseguidance')}")

    audience_cols = [c for c in df.columns if any(k in c.lower() for k in ("age", "sex", "gender"))]
    print("\n[5] 관객 관련 후보 필드:", audience_cols or "없음 (prfage는 관람 연령 제한일 가능성)")

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"probe_{args.month}.csv"
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"\n저장: {path}")


if __name__ == "__main__":
    main()
