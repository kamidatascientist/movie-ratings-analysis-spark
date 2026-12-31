"""Data-quality checks for the MovieLens ratings and movies tables.

Run standalone:
    python src/data_quality.py --data-dir data/ml-latest-small

The same checks are imported by src/analysis.py so a bad input file fails
loudly instead of silently producing wrong charts.
"""
import argparse
import json
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType, LongType, StringType, StructField, StructType

RATINGS_SCHEMA = StructType([
    StructField("userId", IntegerType(), True),
    StructField("movieId", IntegerType(), True),
    StructField("rating", DoubleType(), True),
    StructField("timestamp", LongType(), True),
])

MOVIES_SCHEMA = StructType([
    StructField("movieId", IntegerType(), True),
    StructField("title", StringType(), True),
    StructField("genres", StringType(), True),
])


def load_tables(spark, data_dir):
    data_dir = Path(data_dir)
    ratings = (spark.read.option("header", True).schema(RATINGS_SCHEMA)
               .csv(str(data_dir / "ratings.csv")))
    movies = (spark.read.option("header", True).schema(MOVIES_SCHEMA)
              .csv(str(data_dir / "movies.csv")))
    return ratings, movies


def run_checks(ratings, movies):
    """Return a list of check dicts: name, result, detail, passed."""
    checks = []

    def add(name, result, detail, passed):
        checks.append({"check": name, "result": result, "detail": detail, "passed": bool(passed)})

    n_ratings = ratings.count()
    n_movies = movies.count()
    add("ratings_row_count", n_ratings, "rows in ratings.csv", n_ratings > 0)
    add("movies_row_count", n_movies, "rows in movies.csv", n_movies > 0)

    for col in ratings.columns:
        nulls = ratings.filter(F.col(col).isNull()).count()
        add(f"ratings_nulls_{col}", nulls, f"null values in ratings.{col}", nulls == 0)
    for col in movies.columns:
        nulls = movies.filter(F.col(col).isNull() | (F.trim(F.col(col).cast("string")) == "")).count()
        add(f"movies_nulls_{col}", nulls, f"null/blank values in movies.{col}", nulls == 0)

    dup_ratings = n_ratings - ratings.dropDuplicates(["userId", "movieId"]).count()
    add("duplicate_user_movie_pairs", dup_ratings,
        "same user rating the same movie more than once", dup_ratings == 0)

    dup_movies = n_movies - movies.dropDuplicates(["movieId"]).count()
    add("duplicate_movie_ids", dup_movies, "repeated movieId in movies.csv", dup_movies == 0)

    bad_rating = ratings.filter((F.col("rating") < 0.5) | (F.col("rating") > 5.0)).count()
    add("ratings_outside_0.5_to_5", bad_rating, "MovieLens scale is 0.5-5.0 stars", bad_rating == 0)

    off_step = ratings.filter(F.abs(F.col("rating") * 2 - F.round(F.col("rating") * 2)) > 1e-9).count()
    add("ratings_not_on_half_star_step", off_step, "ratings should be in 0.5 steps", off_step == 0)

    orphans = ratings.join(movies, "movieId", "left_anti").count()
    add("ratings_with_unknown_movie", orphans, "ratings whose movieId is missing from movies.csv", orphans == 0)

    unrated = movies.join(ratings, "movieId", "left_anti").count()
    add("movies_with_no_ratings", unrated,
        "catalogue movies nobody rated (reported, not a failure)", True)

    no_genre = movies.filter(F.col("genres") == "(no genres listed)").count()
    add("movies_with_no_genres_listed", no_genre, "kept as its own category, excluded from genre rankings", True)

    ts = ratings.agg(F.min("timestamp").alias("min_ts"), F.max("timestamp").alias("max_ts")).first()
    add("timestamp_range_epoch_seconds", f"{ts['min_ts']} to {ts['max_ts']}",
        "converted to UTC dates in the analysis", ts["min_ts"] > 0)

    users = ratings.select("userId").distinct().count()
    add("distinct_users", users, "distinct userId values", users > 0)
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/ml-latest-small")
    parser.add_argument("--out", default="results/data_quality_report.json")
    args = parser.parse_args()

    spark = (SparkSession.builder.appName("movie-ratings-data-quality")
             .master("local[*]").config("spark.sql.session.timeZone", "UTC").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    ratings, movies = load_tables(spark, args.data_dir)
    checks = run_checks(ratings, movies)
    for c in checks:
        status = "PASS" if c["passed"] else "FAIL"
        print(f"[{status}] {c['check']}: {c['result']}  ({c['detail']})")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(checks, indent=2), encoding="utf-8")
    print(f"\nWrote {out}")
    failed = [c for c in checks if not c["passed"]]
    spark.stop()
    if failed:
        raise SystemExit(f"{len(failed)} data-quality check(s) failed")


if __name__ == "__main__":
    main()
