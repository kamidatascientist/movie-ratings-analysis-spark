"""Structured Streaming simulation: ratings arriving in batches.

Real platforms receive ratings continuously, not as one CSV. This script
replays the first 3,000 MovieLens ratings (in timestamp order) as three
batch files dropped into a folder, then a Spark Structured Streaming query
maintains a running count and average rating as each file lands.

Run:
    python src/streaming_simulation.py --data-dir data/ml-latest-small

In production the folder source would be replaced by Kafka / Kinesis /
Pub/Sub; the aggregation code stays the same.
"""
import argparse
import csv
import shutil
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from data_quality import RATINGS_SCHEMA


def make_batches(data_dir, stream_dir, n_rows=3000, n_batches=3):
    rows = list(csv.DictReader(open(Path(data_dir) / "ratings.csv", encoding="utf-8")))
    rows.sort(key=lambda r: int(r["timestamp"]))          # replay in time order
    rows = rows[:n_rows]
    if stream_dir.exists():
        shutil.rmtree(stream_dir)
    stream_dir.mkdir(parents=True)
    per = len(rows) // n_batches
    files = []
    for i in range(n_batches):
        chunk = rows[i * per:(i + 1) * per] if i < n_batches - 1 else rows[i * per:]
        path = stream_dir / f"ratings_batch_{i + 1}.csv"
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=["userId", "movieId", "rating", "timestamp"])
            writer.writeheader()
            writer.writerows(chunk)
        files.append(path)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/ml-latest-small")
    parser.add_argument("--stream-dir", default="data/stream_input")
    parser.add_argument("--checkpoint-dir", default="data/stream_checkpoint")
    args = parser.parse_args()

    stream_dir = Path(args.stream_dir)
    batch_files = make_batches(args.data_dir, stream_dir)
    # Hold batches 2 and 3 back so we can watch the query react to new files.
    # Hold later batches in a *separate* folder: Spark's file stream source
    # reads every file in the watched folder, whatever its extension.
    pending_dir = stream_dir.parent / "stream_pending"
    if pending_dir.exists():
        shutil.rmtree(pending_dir)
    pending_dir.mkdir(parents=True)
    held = []
    for path in batch_files[1:]:
        held_path = pending_dir / path.name
        path.rename(held_path)
        held.append((held_path, path))

    if Path(args.checkpoint_dir).exists():
        shutil.rmtree(args.checkpoint_dir)

    spark = (SparkSession.builder.appName("movie-ratings-streaming-simulation")
             .master("local[*]").config("spark.sql.session.timeZone", "UTC")
             .config("spark.sql.shuffle.partitions", "4").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")

    stream = (spark.readStream.schema(RATINGS_SCHEMA)
              .option("header", True).option("maxFilesPerTrigger", 1)
              .csv(str(stream_dir)))
    running = (stream
               .withColumn("rated_at", F.from_unixtime(F.col("timestamp")).cast("timestamp"))
               .agg(F.count("*").alias("ratings_seen"),
                    F.round(F.avg("rating"), 4).alias("running_avg_rating"),
                    F.approx_count_distinct("userId").alias("approx_users_seen"),
                    F.approx_count_distinct("movieId").alias("approx_movies_seen")))

    query = (running.writeStream.outputMode("complete").format("memory")
             .queryName("running_ratings")
             .option("checkpointLocation", args.checkpoint_dir)
             .trigger(processingTime="2 seconds").start())

    for step in range(len(batch_files)):
        query.processAllAvailable()   # wait until the arrived file is processed
        print(f"\n--- After batch {step + 1} of {len(batch_files)} ---")
        spark.sql("SELECT * FROM running_ratings").show(truncate=False)
        if held:
            held_path, path = held.pop(0)
            held_path.rename(path)      # next batch "arrives"
            print(f"New file arrived: {path.name}")

    query.stop()
    print("Streaming simulation finished: the running average updated as each batch landed.")
    spark.stop()


if __name__ == "__main__":
    main()
