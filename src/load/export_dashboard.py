"""대시보드에 필요한 데이터만 CSV로 내보낸다. 이 CSV는 git에 올려 배포에 쓴다.
실행: uv run python -m src.load.export_dashboard
"""
import duckdb

from src.analysis.metrics import DASHBOARD_DIR, DB_PATH, load_shows
from src.analysis.soloists import add_soloist_tiers

def main() -> None:
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        shows = add_soloist_tiers(load_shows(con)).drop(columns="prfcast")   # 협연자 유무와 단계를 붙인다
        fx = con.execute("SELECT ym, currency, rate FROM fx ORDER BY currency, ym").df()
    shows.to_csv(DASHBOARD_DIR / "shows.csv", index=False)
    fx.to_csv(DASHBOARD_DIR / "fx.csv", index=False)
    print(f"shows.csv: {len(shows)}행 / fx.csv: {len(fx)}행")


if __name__ == "__main__":
    main()