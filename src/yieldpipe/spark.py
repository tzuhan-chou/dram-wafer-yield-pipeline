from pyspark.sql import SparkSession


def get_spark(app: str = "yieldpipe") -> SparkSession:
    return (
        SparkSession.builder.appName(app)
        .master("local[*]")  # use all local CPU cores
        .config("spark.sql.session.timeZone", "Asia/Taipei")
        .config("spark.sql.sources.partitionOverwriteMode", "dynamic")  # overwrite only the partitions written
        .config("spark.sql.shuffle.partitions", "4")  # small data does not need the default 200
        .getOrCreate()
    )