from yieldpipe.quality import split_valid, wafer_test_rules
from yieldpipe.silver import dedupe

SCHEMA = "lot_id string, wafer_no int, die_x int, die_y int, bin_code int"


def test_null_bin_is_quarantined(spark):
    df = spark.createDataFrame([("L1", 1, 0, 0, 1), ("L1", 1, 0, 1, None)], SCHEMA)
    good, bad = split_valid(df, wafer_test_rules())
    assert good.count() == 1
    assert bad.first()["failed_rules"] == ["bin_code_not_null", "bin_code_valid"]


def test_dedupe_keeps_latest(spark):
    df = spark.createDataFrame(
        [("L1", 1, 0, 0, 1, 1), ("L1", 1, 0, 0, 3, 2)],
        SCHEMA + ", _ingest_ts int",
    )
    out = dedupe(df, ["lot_id", "wafer_no", "die_x", "die_y"])
    assert out.count() == 1
    assert out.first()["bin_code"] == 3