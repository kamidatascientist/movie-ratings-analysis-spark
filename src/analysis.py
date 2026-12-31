"""Movie Ratings Analysis Using Apache Spark (PySpark).

Dataset: MovieLens ml-latest-small (GroupLens) - 100,836 ratings,
9,742 movies, 610 users. Download it with scripts/download_data.py.

Run:
    python src/analysis.py --data-dir data/ml-latest-small --output-dir results

Questions answered
------------------
1. Which movies are top-rated (with a minimum-ratings guard and a
   Bayesian weighted rating so one 5-star vote cannot win)?
2. Which single genres and which genre *combinations* are most popular
   and best rated?
3. How do ratings trend over time (year the rating was given, and the
   decade the movie was released)?
4. Are users strict or generous, and how active are they?
5. How much do low-count movies/users distort the headline results?
6. Which movies do users disagree about most (standard deviation)?
7. When do people rate - weekday and hour of day (UTC)?
"""
import argparse
import json
from pathlib import Path

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

from data_quality import load_tables, run_checks

MIN_RATINGS_HEADLINE = 50   # guard against tiny-sample averages
BAYES_M = 50                # prior weight for the weighted rating


def save(df, output_dir, name):
    path = Path(output_dir) / f"{name}.csv"
    df.toPandas().to_csv(path, index=False)
    print(f"  wrote {path}  ({df.count()} rows)")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/ml-latest-small")
    parser.add_argument("--output-dir", default="results")
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    spark = (SparkSession.builder.appName("movie-ratings-analysis")
             .master("local[*]")
             .config("spark.sql.session.timeZone", "UTC")
             .config("spark.sql.shuffle.partitions", "8")
             .config("spark.driver.memory", "1g")
             .getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    print(f"Spark version: {spark.version}")

    ratings, movies = load_tables(spark, args.data_dir)

    print("\n== Data quality ==")
    checks = run_checks(ratings, movies)
    for c in checks:
        print(f"[{'PASS' if c['passed'] else 'FAIL'}] {c['check']}: {c['result']}")
    (out / "data_quality_report.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    assert all(c["passed"] for c in checks), "Data-quality checks failed - see report"

    # ---- Enrich -------------------------------------------------------------
    movies = movies.withColumn(
        "release_year",
        F.regexp_extract(F.col("title"), r"\((\d{4})\)\s*$", 1).cast("int"))
    ratings = (ratings
               .withColumn("rated_at", F.from_unixtime(F.col("timestamp")).cast("timestamp"))
               .withColumn("rating_year", F.year("rated_at"))
               .withColumn("weekday_num", F.dayofweek("rated_at"))  # 1=Sun .. 7=Sat
               .withColumn("hour_utc", F.hour("rated_at")))
    df = ratings.join(movies, "movieId", "inner").cache()

    summary = df.agg(
        F.count("*").alias("n_ratings"),
        F.countDistinct("userId").alias("n_users"),
        F.countDistinct("movieId").alias("n_movies_rated"),
        F.round(F.avg("rating"), 4).alias("global_avg_rating"),
        F.round(F.stddev("rating"), 4).alias("global_stddev"),
        F.min("rated_at").alias("first_rating_utc"),
        F.max("rated_at").alias("last_rating_utc"),
    ).first().asDict()
    summary["n_movies_catalogue"] = movies.count()
    summary["first_rating_utc"] = str(summary["first_rating_utc"])
    summary["last_rating_utc"] = str(summary["last_rating_utc"])
    print("\n== Summary ==")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    global_avg = summary["global_avg_rating"]

    # ---- 1. Top-rated movies -------------------------------------------------
    movie_stats = (df.groupBy("movieId", "title", "genres", "release_year")
                   .agg(F.count("*").alias("n_ratings"),
                        F.round(F.avg("rating"), 4).alias("avg_rating"),
                        F.round(F.stddev("rating"), 4).alias("stddev_rating"),
                        F.min("rating").alias("min_rating"),
                        F.max("rating").alias("max_rating"))
                   .withColumn("weighted_rating", F.round(
                       (F.col("n_ratings") / (F.col("n_ratings") + BAYES_M)) * F.col("avg_rating")
                       + (BAYES_M / (F.col("n_ratings") + BAYES_M)) * F.lit(global_avg), 4)))
    headline = movie_stats.filter(F.col("n_ratings") >= MIN_RATINGS_HEADLINE)
    save(headline.orderBy(F.desc("weighted_rating"), F.desc("n_ratings")).limit(20),
         out, "top_rated_movies_min50")
    save(movie_stats.orderBy(F.desc("n_ratings")).limit(20), out, "most_rated_movies")
    print("\nTop 10 by weighted rating (min 50 ratings):")
    headline.orderBy(F.desc("weighted_rating")).limit(10).show(truncate=45)

    # ---- 2. Genres: single and combinations ---------------------------------
    genre_df = df.withColumn("genre", F.explode(F.split(F.col("genres"), r"\|"))) \
                 .filter(F.col("genre") != "(no genres listed)")
    save(genre_df.groupBy("genre")
         .agg(F.count("*").alias("n_ratings"),
              F.countDistinct("movieId").alias("n_movies"),
              F.round(F.avg("rating"), 4).alias("avg_rating"))
         .orderBy(F.desc("n_ratings")), out, "genre_single")

    combos = (df.filter(F.col("genres") != "(no genres listed)")
              .groupBy("genres")
              .agg(F.count("*").alias("n_ratings"),
                   F.countDistinct("movieId").alias("n_movies"),
                   F.round(F.avg("rating"), 4).alias("avg_rating"))
              .withColumn("n_genres_in_combo", F.size(F.split(F.col("genres"), r"\|"))))
    save(combos.orderBy(F.desc("n_ratings")).limit(20), out, "genre_combinations_most_common")
    save(combos.filter(F.col("n_ratings") >= 200)
         .orderBy(F.desc("avg_rating"), F.desc("n_ratings")).limit(20),
         out, "genre_combinations_best_rated_min200")
    save(combos.groupBy("n_genres_in_combo")
         .agg(F.count("*").alias("n_combinations"),
              F.sum("n_ratings").alias("n_ratings"),
              F.round(F.sum(F.col("avg_rating") * F.col("n_ratings")) / F.sum("n_ratings"), 4)
              .alias("avg_rating"))
         .orderBy("n_genres_in_combo"), out, "genre_combo_size")

    # ---- 3. Trends over time --------------------------------------------------
    save(df.groupBy("rating_year")
         .agg(F.count("*").alias("n_ratings"),
              F.round(F.avg("rating"), 4).alias("avg_rating"),
              F.countDistinct("userId").alias("active_users"))
         .orderBy("rating_year"), out, "rating_trend_by_year")
    save(df.filter(F.col("release_year").isNotNull())
         .withColumn("release_decade", (F.floor(F.col("release_year") / 10) * 10).cast("int"))
         .groupBy("release_decade")
         .agg(F.count("*").alias("n_ratings"),
              F.countDistinct("movieId").alias("n_movies"),
              F.round(F.avg("rating"), 4).alias("avg_rating"))
         .orderBy("release_decade"), out, "ratings_by_release_decade")
    save(df.groupBy("rating").count().withColumnRenamed("count", "n_ratings").orderBy("rating"),
         out, "rating_distribution")

    # ---- 4. Strict vs generous users -----------------------------------------
    user_stats = (df.groupBy("userId")
                  .agg(F.count("*").alias("n_ratings"),
                       F.round(F.avg("rating"), 4).alias("avg_rating"),
                       F.round(F.stddev("rating"), 4).alias("stddev_rating"))
                  .withColumn("strictness",
                              F.when(F.col("avg_rating") <= 3.0, "Strict (avg <= 3.0)")
                               .when(F.col("avg_rating") >= 4.0, "Generous (avg >= 4.0)")
                               .otherwise("Balanced (3.0 < avg < 4.0)"))
                  .withColumn("activity",
                              F.when(F.col("n_ratings") < 50, "Light (<50 ratings)")
                               .when(F.col("n_ratings") < 150, "Regular (50-149)")
                               .otherwise("Power user (150+)")))
    save(user_stats.orderBy("userId"), out, "user_groups")
    save(user_stats.groupBy("strictness", "activity")
         .agg(F.count("*").alias("n_users"),
              F.sum("n_ratings").alias("n_ratings"),
              F.round(F.avg("avg_rating"), 4).alias("mean_of_user_avgs"))
         .orderBy("strictness", "activity"), out, "user_group_summary")
    print("\nUser groups:")
    user_stats.groupBy("strictness").count().orderBy("strictness").show(truncate=False)

    # ---- 5. Low-count sensitivity --------------------------------------------
    def movie_bin(n):
        return (F.when(n == 1, "1 rating").when(n <= 4, "2-4 ratings")
                .when(n <= 9, "5-9 ratings").when(n <= 19, "10-19 ratings")
                .when(n <= 49, "20-49 ratings").otherwise("50+ ratings"))

    save(movie_stats.withColumn("count_bin", movie_bin(F.col("n_ratings")))
         .groupBy("count_bin")
         .agg(F.count("*").alias("n_movies"),
              F.round(F.avg("avg_rating"), 4).alias("mean_movie_avg"),
              F.round(F.avg(F.when(F.col("avg_rating") == 5.0, 1).otherwise(0)) * 100, 2)
              .alias("pct_movies_avg_exactly_5"),
              F.round(F.avg(F.when(F.col("avg_rating") >= 4.5, 1).otherwise(0)) * 100, 2)
              .alias("pct_movies_avg_4_5_plus"))
         .orderBy(F.min("n_ratings")), out, "low_count_movies_sensitivity")

    def user_bin(n):
        return (F.when(n <= 29, "20-29 ratings").when(n <= 49, "30-49 ratings")
                .when(n <= 99, "50-99 ratings").when(n <= 199, "100-199 ratings")
                .otherwise("200+ ratings"))

    save(user_stats.withColumn("count_bin", user_bin(F.col("n_ratings")))
         .groupBy("count_bin")
         .agg(F.count("*").alias("n_users"),
              F.round(F.avg("avg_rating"), 4).alias("mean_user_avg"),
              F.round(F.stddev("avg_rating"), 4).alias("stddev_of_user_avgs"))
         .orderBy(F.min("n_ratings")), out, "low_count_users_sensitivity")

    # Naive top-10 with no minimum, to show the distortion explicitly.
    save(movie_stats.orderBy(F.desc("avg_rating"), F.desc("n_ratings")).limit(10),
         out, "top_rated_naive_no_minimum")

    # ---- 6. Most disagreed-about movies --------------------------------------
    disagreement = (df.groupBy("movieId", "title", "genres")
                    .agg(F.count("*").alias("n_ratings"),
                         F.round(F.avg("rating"), 4).alias("avg_rating"),
                         F.round(F.stddev("rating"), 4).alias("stddev_rating"),
                         F.round(F.avg(F.when(F.col("rating") <= 2.0, 1).otherwise(0)) * 100, 2)
                         .alias("pct_low_2_or_less"),
                         F.round(F.avg(F.when(F.col("rating") >= 4.5, 1).otherwise(0)) * 100, 2)
                         .alias("pct_high_4_5_plus"))
                    .filter(F.col("n_ratings") >= MIN_RATINGS_HEADLINE)
                    .withColumn("polarisation_pct",
                                F.round(F.col("pct_low_2_or_less") + F.col("pct_high_4_5_plus"), 2)))
    save(disagreement.orderBy(F.desc("stddev_rating")).limit(20), out, "most_disagreed_movies_min50")
    save(disagreement.orderBy(F.asc("stddev_rating")).limit(10), out, "most_agreed_movies_min50")
    print("\nMost disagreed-about (min 50 ratings):")
    disagreement.orderBy(F.desc("stddev_rating")).limit(5).show(truncate=45)

    # ---- 7. Weekday and hour (UTC) -------------------------------------------
    weekday_names = {1: "Sunday", 2: "Monday", 3: "Tuesday", 4: "Wednesday",
                     5: "Thursday", 6: "Friday", 7: "Saturday"}
    name_expr = F.create_map([F.lit(x) for kv in weekday_names.items() for x in kv])
    save(df.withColumn("weekday", name_expr[F.col("weekday_num")])
         .groupBy("weekday_num", "weekday")
         .agg(F.count("*").alias("n_ratings"), F.round(F.avg("rating"), 4).alias("avg_rating"))
         .orderBy("weekday_num"), out, "ratings_by_weekday_utc")
    save(df.groupBy("hour_utc")
         .agg(F.count("*").alias("n_ratings"), F.round(F.avg("rating"), 4).alias("avg_rating"))
         .orderBy("hour_utc"), out, "ratings_by_hour_utc")
    save(df.groupBy("weekday_num", "hour_utc").count()
         .withColumnRenamed("count", "n_ratings").orderBy("weekday_num", "hour_utc"),
         out, "ratings_weekday_hour_utc")

    # Rank of each movie inside its (first-listed) genre - window function demo.
    first_genre = df.withColumn("first_genre", F.split(F.col("genres"), r"\|")[0])
    genre_movie = (first_genre.groupBy("first_genre", "movieId", "title")
                   .agg(F.count("*").alias("n_ratings"), F.round(F.avg("rating"), 4).alias("avg_rating"))
                   .filter(F.col("n_ratings") >= 30))
    ranked = genre_movie.withColumn(
        "rank_in_genre",
        F.row_number().over(Window.partitionBy("first_genre")
                            .orderBy(F.desc("avg_rating"), F.desc("n_ratings"))))
    save(ranked.filter(F.col("rank_in_genre") <= 3).orderBy("first_genre", "rank_in_genre"),
         out, "top3_per_first_genre_min30")

    print("\nDone. Result tables are in", out)
    spark.stop()


if __name__ == "__main__":
    main()
