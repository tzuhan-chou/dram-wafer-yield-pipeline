from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # repo root
DATA = ROOT / "data"
LANDING = DATA / "landing"        # raw files as received
BRONZE = DATA / "bronze"
SILVER = DATA / "silver"
QUARANTINE = DATA / "quarantine"  # rows that failed quality checks
GOLD = DATA / "gold"
REPORTS = ROOT / "reports"

WAFERS_PER_LOT = 25
LOTS_PER_DAY = 4
GRID = 20             # 20x20 grid; 276 dies remain inside the circle
FAIL_BINS = [3, 5, 7]  # 3 leakage, 5 timing, 7 functional