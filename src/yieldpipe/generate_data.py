"""Generate fictional DRAM CP test data, one folder per day."""
import argparse
import csv
from datetime import date, datetime, timedelta

import numpy as np

from yieldpipe.config import FAIL_BINS, GRID, LANDING, LOTS_PER_DAY, WAFERS_PER_LOT

TESTERS = ["T01", "T02", "T03"]
IDEAL_MIN_PER_WAFER = 4


def products_for(day_no: int) -> dict:
    # D5-16G gets a new test program on day 4 (master data change for SCD2)
    d5_program, d5_target = ("TP-D5-v1", 0.85) if day_no < 4 else ("TP-D5-v2", 0.87)
    return {
        "D4-8G": {"density": "8Gb", "test_program": "TP-D4-v3", "target_yield": 0.92},
        "D5-16G": {"density": "16Gb", "test_program": d5_program, "target_yield": d5_target},
    }


def die_coords():
    # keep only grid cells inside the round wafer
    c = (GRID - 1) / 2
    for x in range(GRID):
        for y in range(GRID):
            if (x - c) ** 2 + (y - c) ** 2 <= c ** 2:
                yield x, y


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def gen_day(day: date, day_no: int, rng: np.random.Generator) -> None:
    out = LANDING / day.isoformat()
    out.mkdir(parents=True, exist_ok=True)
    products = products_for(day_no)
    coords = list(die_coords())
    c = (GRID - 1) / 2
    test_rows, param_rows, lot_rows, event_rows = [], [], [], []
    cursor = {t: datetime(day.year, day.month, day.day, 8) for t in TESTERS}

    for n in range(LOTS_PER_DAY):
        lot_id = f"L{day:%y%m%d}{n:02d}"
        product = str(rng.choice(list(products)))
        tester = str(rng.choice(TESTERS))
        program = products[product]["test_program"]
        lot_rows.append([lot_id, product, day.isoformat()])

        # tester state log for OEE: optional downtime, then the run
        t0 = cursor[tester]
        if rng.random() < 0.3:
            down = timedelta(minutes=int(rng.integers(15, 90)))
            event_rows.append([tester, "DOWN", t0.isoformat(), (t0 + down).isoformat()])
            t0 += down
        run = timedelta(minutes=int(WAFERS_PER_LOT * IDEAL_MIN_PER_WAFER * rng.uniform(1.05, 1.25)))
        event_rows.append([tester, "RUN", t0.isoformat(), (t0 + run).isoformat()])
        cursor[tester] = t0 + run

        for wafer_no in range(1, WAFERS_PER_LOT + 1):
            ts = datetime(day.year, day.month, day.day, 8) + timedelta(minutes=n * 120 + wafer_no * 4)
            for x, y in coords:
                edge = ((x - c) ** 2 + (y - c) ** 2) / c ** 2  # 0 = center, 1 = edge
                p_fail = (1 - products[product]["target_yield"]) + 0.10 * edge ** 2
                bin_code = 1 if rng.random() > p_fail else int(rng.choice(FAIL_BINS))
                test_rows.append([lot_id, wafer_no, x, y, bin_code, tester, program, ts.isoformat()])

            idd = rng.normal(45.0, 1.2)
            if day_no >= 5 and tester == "T03":
                idd += 0.8 * (day_no - 4)  # tester drift for SPC to catch
            param_rows.append([lot_id, wafer_no, "IDD_mA", round(idd, 3), tester, ts.isoformat()])

    # dirty data for the quality checks
    for i in rng.choice(len(test_rows), 50, replace=False):
        test_rows.append(list(test_rows[i]))   # duplicate rows
    for i in rng.choice(len(test_rows), 10, replace=False):
        test_rows[i][4] = ""                   # missing bin_code
    for i in rng.choice(len(test_rows), 5, replace=False):
        test_rows[i][2] = 99                   # die_x out of range

    write_csv(out / "wafer_test.csv",
              ["lot_id", "wafer_no", "die_x", "die_y", "bin_code", "tester_id", "test_program", "test_ts"],
              test_rows)
    write_csv(out / "wafer_param.csv",
              ["lot_id", "wafer_no", "param_name", "value", "tester_id", "test_ts"], param_rows)
    write_csv(out / "tester_events.csv", ["tester_id", "state", "start_ts", "end_ts"], event_rows)
    write_csv(out / "lots.csv", ["lot_id", "product_code", "start_date"], lot_rows)
    write_csv(out / "products.csv", ["product_code", "density", "test_program", "target_yield"],
              [[k, v["density"], v["test_program"], v["target_yield"]] for k, v in products.items()])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", default="2027-01-01")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()
    rng = np.random.default_rng(args.seed)
    start = date.fromisoformat(args.start)
    for i in range(args.days):
        gen_day(start + timedelta(days=i), i + 1, rng)
        print(f"generated {start + timedelta(days=i)}")


if __name__ == "__main__":
    main()