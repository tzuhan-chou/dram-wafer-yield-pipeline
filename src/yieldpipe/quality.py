from pyspark.sql import functions as F

from yieldpipe.config import GRID, WAFERS_PER_LOT


# Rules are built inside functions: Spark 4 cannot create columns at import time.
def wafer_test_rules() -> dict:
    return {
        "bin_code_not_null": F.col("bin_code").isNotNull(),
        "bin_code_valid": F.col("bin_code").isin(1, 3, 5, 7),
        "die_in_grid": F.col("die_x").between(0, GRID - 1) & F.col("die_y").between(0, GRID - 1),
        "wafer_no_range": F.col("wafer_no").between(1, WAFERS_PER_LOT),
    }


def wafer_param_rules() -> dict:
    return {
        "value_not_null": F.col("value").isNotNull(),
        "value_positive": F.col("value") > 0,
        "param_known": F.col("param_name") == "IDD_mA",
    }


def split_valid(df, rules: dict):
    """Return (good, bad). Bad rows get a failed_rules column listing every broken rule."""
    checks = [
        # a NULL result counts as a failure
        F.when(~F.coalesce(cond, F.lit(False)), F.lit(name))
        for name, cond in rules.items()
    ]
    df = df.withColumn("failed_rules", F.array_compact(F.array(*checks)))
    good = df.filter(F.size("failed_rules") == 0).drop("failed_rules")
    bad = df.filter(F.size("failed_rules") > 0)
    return good, bad