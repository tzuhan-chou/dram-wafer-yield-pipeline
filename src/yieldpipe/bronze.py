"""Load one day of landing CSVs into Bronze Parquet, unchanged."""
import argparse

from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType

from yieldpipe.config import BRONZE, LANDING
from yieldpipe.spark import get_spark

TABLES = {
    "wafer_test": ["lot_id", "wafer_no", "die_x", "die_y", "bin_code", "tester_id", "test_program", "test_ts"],
    "wafer_param": ["lot_id", "wafer_no", "param_name", "value", "tester_id", "test_ts"],
    "tester_events": ["tester_id", "state", "start_ts", "end_ts"],
    "lots": ["lot_id", "product_code", "start_date"],
    "products": ["product_code", "density", "test_program", "target_yield"],
}


def all_string_schema(cols):
    # keep every column as string in Bronze; types are enforced in Silver
    return StructType([StructField(c, StringType(), True) for c in cols])


def ingest(spark, table: str, batch_date: str) -> int:
    src = LANDING / batch_date / f"{table}.csv"
    df = (
        spark.read.option("header", True)
        .schema(all_string_schema(TABLES[table]))
        .csv(str(src))
        .withColumn("_source_file", F.col("_metadata.file_path"))
        .withColumn("_ingest_ts", F.current_timestamp())
        .withColumn("batch_date", F.lit(batch_date))
    )
    # rerunning the same day replaces that day's partition instead of duplicating it
    df.write.mode("overwrite").partitionBy("batch_date").parquet(str(BRONZE / table))
    return spark.read.parquet(str(BRONZE / table)).filter(F.col("batch_date") == batch_date).count()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--date", required=True)
    args = p.parse_args()
    spark = get_spark("bronze")
    for table in TABLES:
        n = ingest(spark, table, args.date)
        print(f"[bronze] {table} {args.date}: {n} rows")


if __name__ == "__main__":
    main()