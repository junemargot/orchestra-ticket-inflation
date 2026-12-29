"""공연마다 협연자 유무와 유명도 단계(tier)를 매긴다 (H5).
실행: uv run python -m src.analysis.soloists
"""
from pathlib import Path

import duckdb
import pandas as pd

from src.analysis.metrics import DB_PATH, load_shows

ROOT = Path(__file__).resolve().parents[2]
PERFORMANCE_DETAILS_PATH = ROOT / "data" / "interim" / "performance_details.csv"
ARTIST_MAP_PATH = ROOT / "data" / "reference" / "artist_map.csv"

TIER_ORDER = ["1", "2", "미확인", "0"]   # 높은 단계부터


def split_cast_names(cast_text: str) -> list[str]:
    """출연진 글자를 이름 목록으로 나눈다. '정명훈, 조성진 등' → ['정명훈', '조성진']"""
    cast_text = cast_text.strip().removesuffix("등")
    return [name.strip() for name in cast_text.split(",") if name.strip()]


def happened_by_concert(event_month: str, concert_month: str) -> bool:
    """계약, 음반 발매, 콩쿠르 입상이 공연한 달까지 이미 일어났으면 True.
    예: 계약 202310, 공연 202306 → False
    event_month가 비어 있으면(날짜를 못 찾음) 공연 전에 일어난 일로 본다
    """
    return event_month == "" or event_month <= concert_month


def get_artist_tier(artist, concert_month: str) -> str:
    """협연자 한 명이 그 공연 당시 몇 단계였는지 구한다"""
    label_started = happened_by_concert(artist.label_from, concert_month)
    competition_finished = happened_by_concert(artist.competition_from, concert_month)

    if artist.label_type == "exclusive" and label_started:
        return "1"
    if artist.label_type == "album" and label_started:
        return "2"
    if artist.competition != "" and competition_finished:
        return "2"
    if artist.label_type == "unknown":
        return "미확인"
    return "0"


def classify_concert(cast_text: str, concert_month: str, artists_by_name: dict) -> pd.Series:
    """공연 한 건의 협연자 유무, 단계, 협연자 이름을 구한다"""
    cast_members = [artists_by_name[name] for name in split_cast_names(cast_text)]
    soloists = [member for member in cast_members if member.role == "soloist"]

    if soloists:
        soloist_tiers = [get_artist_tier(soloist, concert_month) for soloist in soloists]
        highest_tier = min(soloist_tiers, key=TIER_ORDER.index)   # 여러 명이면 가장 높은 단계
        soloist_names = ", ".join(soloist.canonical_name for soloist in soloists)
        return pd.Series({"soloist_status": "있음", "tier": highest_tier, "soloist_names": soloist_names})

    # 지휘자만 있어야 '없음'. 성악가, 이끄는 연주자, 모르는 사람이 있거나 출연진이 비면 비교에서 뺀다
    has_only_conductors = bool(cast_members) and all(
        member.role in ("conductor", "other") for member in cast_members)
    soloist_status = "없음" if has_only_conductors else "제외"
    return pd.Series({"soloist_status": soloist_status, "tier": "", "soloist_names": ""})


def add_soloist_tiers(shows: pd.DataFrame) -> pd.DataFrame:
    """load_shows 결과에 soloist_status, tier, soloist_names 열을 붙인다"""
    artist_map = pd.read_csv(ARTIST_MAP_PATH, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    artists_by_name = {artist.raw_name: artist for artist in artist_map.itertuples()}

    performance_details = pd.read_csv(PERFORMANCE_DETAILS_PATH, dtype=str, keep_default_na=False)
    shows_with_cast = shows.merge(
        performance_details[["mt20id", "prfcast"]], on="mt20id", how="left", validate="one_to_one")

    classifications = shows_with_cast.apply(
        lambda show: classify_concert(show["prfcast"], show["ym"], artists_by_name), axis=1)
    return pd.concat([shows_with_cast, classifications], axis=1)


def count_comparable_orchestras(shows: pd.DataFrame, is_first_group: pd.Series) -> int:
    """비교할 두 그룹의 공연을 모두 가진 악단 수"""
    group_count_by_orchestra = is_first_group.groupby(shows["orchestra"]).nunique()
    return int((group_count_by_orchestra == 2).sum())


if __name__ == "__main__":
    with duckdb.connect(str(DB_PATH), read_only=True) as connection:
        shows = add_soloist_tiers(load_shows(connection))

    print(f"공연 {len(shows)}건")
    print("협연자 |", shows["soloist_status"].value_counts().to_dict())
    print("단계   |", shows["tier"].replace("", pd.NA).value_counts().to_dict())

    # 질문 A: 협연자가 있으면 더 비싼가
    known_status_shows = shows[shows["soloist_status"] != "제외"]
    has_soloist = known_status_shows["soloist_status"] == "있음"
    print(f"질문 A | 협연자 있음 vs 없음: {count_comparable_orchestras(known_status_shows, has_soloist)}곳")

    # 질문 B: 유명한 협연자면 더 비싼가
    known_tier_shows = shows[shows["tier"].isin(["1", "2", "0"])]
    tier_1_or_2_shows = known_tier_shows[known_tier_shows["tier"] != "0"]
    print(f"질문 B | 1단계 vs 나머지: {count_comparable_orchestras(known_tier_shows, known_tier_shows['tier'] == '1')}곳")
    print(f"질문 B | 1단계 vs 2단계: {count_comparable_orchestras(tier_1_or_2_shows, tier_1_or_2_shows['tier'] == '1')}곳")
    print(f"질문 B | 1·2단계 vs 0: {count_comparable_orchestras(known_tier_shows, known_tier_shows['tier'] != '0')}곳")