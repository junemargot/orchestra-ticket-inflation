"""ECOS 주요국 통화의 대원화환율(731Y004) 월평균 수집.
실행: uv run python -m src.collect.fx
"""
from pathlib import Path

import pandas as pd
import requests
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "data" / "processed" / "fx_monthly.csv"

STAT = "731Y004"
AVERAGE = "0000100"  # 평균자료
CURRENCIES = {  # 통화 → ECOS 항목 코드
    "USD": "0000001",
    "EUR": "0000003",
    "GBP": "0000012",
    "CHF": "0000014",
    "CZK": "0000046",
}


def fetch(key: str, item: str) -> list[dict]:
    url = (f"https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr/1/1000/"
            f"{STAT}/M/201901/202612/{item}/{AVERAGE}")
    # TODO 1: cpi.py처럼 try/except로 요청하고, 실패하면 키를 ***로 가려서 RuntimeError
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        message = str(e).replace(key, "***")
        raise RuntimeError(f"ECOS API 요청 실패: {message}") from None

    # TODO 2: 정상 응답이면 data["StatisticSearch"]["row"]가 있음
    #         에러면 {"RESULT": {"CODE": "INFO-200", "MESSAGE": "..."}} 형태로 옴
    #         → "StatisticSearch"가 없으면 RESULT 내용을 담아 RuntimeError
    if "StatisticSearch" not in data:
        result = data.get("RESULT", data)
        message = str(result).replace(key, "***")
        raise RuntimeError(f"ECOS API 오류 응답: {message}")

    # TODO 3: row 리스트 반환
    return data["StatisticSearch"]["row"]    


def main() -> None:
    key = dotenv_values(ROOT / ".env")["ECOS_API_KEY"]

    rows = []
    for currency, item in CURRENCIES.items():
        # TODO 4: fetch로 받은 각 항목에서 TIME → ym, DATA_VALUE → rate(float)를 뽑아
        #         {"ym": ..., "currency": currency, "rate": ...} 로 rows에 추가
        fetched = fetch(key, item)
        for entry in fetched:
            rows.append({
                "ym": entry["TIME"],
                "currency": currency,
                "rate": float(entry["DATA_VALUE"]),
            })

        # TODO 5: 통화마다 몇 달치를 받았는지 출력
        print(f"{currency}: {len(fetched)}개월")

    df = pd.DataFrame(rows, columns=["ym", "currency", "rate"])

    # TODO 6: 확인용 출력 — 2024-01 EUR 값 (1444.12가 나와야 함)
    eur_202401 = df.loc[(df["ym"] == "202401") & (df["currency"] == "EUR"), "rate"]
    if not eur_202401.empty:
        print(f"\n2024-01 EUR 값: {eur_202401.iloc[0]}")
    else:
        print("\n2024-01 EUR 값: 없음")

    # TODO 7: OUT_PATH에 utf-8-sig로 저장
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {OUT_PATH} ({len(df)}행)")


if __name__ == "__main__":
    main()