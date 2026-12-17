"""KOPIS 오픈API 클라이언트.

- 응답 XML 원본을 data/raw/kopis/ 아래에 캐시한다. 이미 받은 건 다시 요청하지 않는다.
- 호출 사이에 간격을 두고, 실패하면 몇 번 재시도한다.
"""
from __future__ import annotations

import os
import time
from datetime import date, timedelta
from pathlib import Path

import requests
import xmltodict
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "http://www.kopis.or.kr/openApi/restful"
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "kopis"
CLASSIC = "CCCA"  # 서양음악(클래식)
SLEEP_SEC = 0.3


class KopisApiError(RuntimeError):
    """KOPIS가 XML로 돌려준 오류 (예: 02 SERVICE KEY IS NOT REGISTERED)."""


class KopisClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("KOPIS_API_KEY")
        if not self.api_key:
            raise RuntimeError(".env에 KOPIS_API_KEY가 없습니다. .env.example을 참고하세요.")
        self.session = requests.Session()
        # KOPIS 방화벽이 파이썬 기본 User-Agent(python-requests)를 "Request Blocked"로 막는다
        self.session.headers["User-Agent"] = "Mozilla/5.0"

    def _get(self, path: str, params: dict, cache_path: Path, retries: int = 3) -> dict:
        if cache_path.exists():
            return xmltodict.parse(cache_path.read_text(encoding="utf-8"))
        for attempt in range(1, retries + 1):
            try:
                resp = self.session.get(
                    f"{BASE_URL}/{path}",
                    params={"service": self.api_key, **params},
                    timeout=20,
                )
                resp.raise_for_status()
                text = resp.text
                parsed = xmltodict.parse(text)
                # KOPIS는 키 오류 등도 200 + <returncode>로 돌려준다. 이런 응답은 캐시하지 않는다
                db = (parsed.get("dbs") or {}).get("db")
                if isinstance(db, dict) and db.get("returncode") not in (None, "00"):
                    raise KopisApiError(f"returncode={db['returncode']} {db.get('errmsg')}")
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(text, encoding="utf-8")
                time.sleep(SLEEP_SEC)
                return parsed
            except KopisApiError:
                raise  # 키 오류, 잘못된 파라미터 등은 재시도해도 똑같이 실패하므로 예외 전파
            except (requests.RequestException, Exception) as e:  # noqa: BLE001
                # 일시적 네트워크 끊김, 타임아웃, XML 파싱 실패 등을 잡음
                # 예외 메시지 안에 요청 URL과 함께 API 키가 그대로 찍힐 수 있으므로 마스킹 작업
                msg = str(e).replace(self.api_key, "***")
                if attempt == retries:
                    raise RuntimeError(f"{path} 요청 실패: {msg}") from None
                print(f"  재시도 {attempt}/{retries}: {path} ({msg})")
                time.sleep(2 * attempt)
        raise AssertionError("unreachable")

    def list_performances(self, start: date, end: date, genre: str = CLASSIC, rows: int = 100) -> list[dict]:
        """기간 내 공연 목록 전체 (페이지네이션 포함)."""
        out: list[dict] = []
        page = 1
        while True:
            cache = RAW_DIR / "list" / genre / f"{start:%Y%m%d}_{end:%Y%m%d}_p{page}.xml"
            data = self._get(
                "pblprfr",
                {
                    "stdate": f"{start:%Y%m%d}",
                    "eddate": f"{end:%Y%m%d}",
                    "cpage": page,
                    "rows": rows,
                    "shcate": genre,
                },
                cache,
            )
            items = (data.get("dbs") or {}).get("db") or []
            if isinstance(items, dict):
                items = [items]
            out.extend(items)
            if len(items) < rows:
                return out
            page += 1

    def performance_detail(self, mt20id: str) -> dict:
        cache = RAW_DIR / "detail" / f"{mt20id}.xml"
        data = self._get(f"pblprfr/{mt20id}", {}, cache)
        return (data.get("dbs") or {}).get("db") or {}

    def venue_detail(self, mt10id: str) -> dict:
        cache = RAW_DIR / "venue" / f"{mt10id}.xml"
        data = self._get(f"prfplc/{mt10id}", {}, cache)
        return (data.get("dbs") or {}).get("db") or {}


def month_ranges(start: date, end: date):
    """수집 기간을 월 단위로 자른다.
    캐시 파일을 작게 나누고, 중간에 끊겨도 받은 달은 건너뛰고 이어 받기 위해서.
    주의: 월 경계에 걸친 공연은 두 달 목록에 모두 나오므로 합친 뒤 mt20id로 중복을 제거해야 함.
    """
    cur = start.replace(day=1)
    while cur <= end:
        nxt = (cur + timedelta(days=32)).replace(day=1)
        yield max(cur, start), min(nxt - timedelta(days=1), end)
        cur = nxt
