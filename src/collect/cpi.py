"""KOSIS 소비자물가지수(전국, 2025=100) 월별 수집.
실행: uv run python -m src.collect.cpi
"""
from pathlib import Path

import pandas as pd
import requests
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "data" / "processed" / "cpi_monthly.csv"
URL = "https://kosis.kr/openapi/Param/statisticsParameterData.do"


def main() -> None:
    key = dotenv_values(ROOT / ".env")["KOSIS_API_KEY"]
    params = {
        "method": "getList", "apiKey": key, "orgId": "101", "tblId": "DT_1M25003",
        "itmId": "T", "objL1": "T10", "prdSe": "M", "format": "json", "jsonVD": "Y",
        "startPrdDe": "201901", "endPrdDe": "202612",
    }

    # TODO 1: requests.get(URL, params=params, timeout=30)로 요청하고 .json()으로 받기
    try:
        response = requests.get(URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        raise RuntimeError(str(e).replace(key, "***")) from None

    # TODO 2: 응답이 리스트가 아니면(에러면 dict로 옴) 내용을 출력하고 RuntimeError
    #         (주의: 에러 메시지에 key가 찍히지 않게. kopis.py에서 했던 것처럼)
    if not isinstance(data, list):
        message = str(data).replace(key, "***")
        raise RuntimeError(f"KOSIS API 오류 응답: {message}")

    # TODO 3: 각 항목에서 PRD_DE(예: "202401")와 DT(예: "113.17")만 뽑아 DataFrame 만들기
    #         열 이름은 ym, cpi / cpi는 float으로
    rows = [{"ym": item["PRD_DE"], "cpi": float(item["DT"])} for item in data]
    df = pd.DataFrame(rows, columns=["ym", "cpi"]).sort_values("ym").reset_index(drop=True)

    # TODO 4: 몇 달치인지, 첫 달·마지막 달, 2024-01 값 출력 (113.17이 나와야 함)
    print(f"수집 개월 수: {len(df)}개월")
    if not df.empty:
        print(f"기간: {df['ym'].iloc[0]} ~ {df['ym'].iloc[-1]}")
        jan_2024 = df.loc[df["ym"] == "202401", "cpi"]
        if not jan_2024.empty:
            print(f"2024-01 값: {jan_2024.iloc[0]}")
        else:
            print(f"2024-01 값: 없음")

    # TODO 5: OUT_PATH에 utf-8-sig로 저장
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {OUT_PATH}")


if __name__ == "__main__":
    main()