import argparse

from pyspark.sql import Window
from pyspark.sql import functions as F

from yieldpipe.config import BRONZE, QUARANTINE, SILVER
from yieldpipe.quality import split_valid, wafer_param_rules, wafer_test_rules
from yieldpipe.spark import get_spark


def read_bronze(spark, table: str, batch_date: str):
    return spark.read.parquet(str(BRONZE / table)).filter(F.col("batch_date") == batch_date)


def cast_columns(df, casts: dict):
    # try_cast returns NULL instead of failing when a value cannot be converted
    for col, dtype in casts.items():
        df = df.withColumn(col, F.col(col).try_cast(dtype))
    return df


def dedupe(df, keys: list, order_col: str = "_ingest_ts"):
    """Keep one row per natural key: the most recently ingested one."""
    w = Window.partitionBy(*keys).orderBy(F.col(order_col).desc())
    return df.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1").drop("_rn")


def write(df, root, table: str):
    df.write.mode("overwrite").partitionBy("batch_date").parquet(str(root / table))


def build_checked(spark, table, casts, rules, keys, batch_date):
    """Cast, validate, quarantine bad rows, dedupe good rows."""
    raw = read_bronze(spark, table, batch_date)
    good, bad = split_valid(cast_columns(raw, casts), rules)
    clean = dedupe(good, keys)
    write(clean, SILVER, table)
    write(bad, QUARANTINE, table)
    n_raw, n_bad, n_good, n_clean = raw.count(), bad.count(), good.count(), clean.count()
    print(f"[silver] {table} {batch_date}: raw={n_raw} quarantined={n_bad} "
          f"duplicates={n_good - n_clean} clean={n_clean}")


def build_simple(spark, table, casts, keys, batch_date):
    """Reference tables: cast and dedupe only."""
    clean = dedupe(cast_columns(read_bronze(spark, table, batch_date), casts), keys)
    write(clean, SILVER, table)
    print(f"[silver] {table} {batch_date}: clean={clean.count()}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--date", required=True)
    d = p.parse_args().date
    spark = get_spark("silver")

    build_checked(spark, "wafer_test",
                  {"wafer_no": "int", "die_x": "int", "die_y": "int",
                   "bin_code": "int", "test_ts": "timestamp"},
                  wafer_test_rules(), ["lot_id", "wafer_no", "die_x", "die_y"], d)
    build_checked(spark, "wafer_param",
                  {"wafer_no": "int", "value": "double", "test_ts": "timestamp"},
                  wafer_param_rules(), ["lot_id", "wafer_no", "param_name"], d)
    build_simple(spark, "tester_events",
                 {"start_ts": "timestamp", "end_ts": "timestamp"}, ["tester_id", "start_ts"], d)
    build_simple(spark, "lots", {"start_date": "date"}, ["lot_id"], d)
    build_simple(spark, "products", {"target_yield": "double"}, ["product_code"], d)


if __name__ == "__main__":
    main()