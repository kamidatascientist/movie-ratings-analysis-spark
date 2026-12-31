# Movie Ratings Analysis Using Apache Spark

Analysis of the public **MovieLens** dataset (`ml-latest-small`) with
**PySpark**, **Python** and **Matplotlib**: top-rated movies, popular
genres and genre combinations, rating trends over time, strict vs
generous users, low-count sensitivity, most-disagreed-about movies, and
rating patterns by weekday and hour of day.

- Dataset: 100,836 ratings · 9,742 movies · 610 users (GroupLens)
- Collaborator: [@Faiza2k](https://github.com/Faiza2k)

## Repository layout

```
notebooks/   movie_ratings_analysis.ipynb  - narrated notebook version
src/         analysis.py                   - main PySpark analysis
             data_quality.py               - data-quality checks (also standalone)
             streaming_simulation.py       - Structured Streaming replay
             charts.py                     - Matplotlib charts from results/
scripts/     download_data.py              - fetch MovieLens from GroupLens
             make_notebook_evidence.py    - build notebook + evidence captures
             make_documents.py            - build report/poster/slides/screenshots
sql/         bigquery_queries.sql          - same questions in BigQuery SQL
docs/        data_dictionary.md            - every column and result table
results/     CSV/JSON output tables from the Spark run
charts/      PNG charts
evidence/    original, unedited terminal captures of each step
data/        MovieLens ml-latest-small files (GroupLens licence, see data/ml-latest-small/README.txt)
deliverables/ report, screenshots file, architecture, poster, slides, checklist
```

## How to run

Requires Python 3.10+ and Java 8/11/17 (Spark needs a JVM).

```bash
pip install -r requirements.txt
python scripts/download_data.py                 # -> data/ml-latest-small/
python src/data_quality.py --data-dir data/ml-latest-small
python src/analysis.py     --data-dir data/ml-latest-small --output-dir results
python src/charts.py       --results-dir results --charts-dir charts
python src/streaming_simulation.py --data-dir data/ml-latest-small
```

Or open `notebooks/movie_ratings_analysis.ipynb` and run it top to bottom.

## Method notes (the parts that change the answer)

- **Minimum-ratings guard:** headline movie rankings require ≥ 50 ratings.
  Without it, movies with a single 5-star vote top the chart — see
  `results/low_count_movies_sensitivity.csv` and
  `results/top_rated_naive_no_minimum.csv`.
- **Bayesian weighted rating** (prior weight m = 50) shrinks small-sample
  averages toward the global mean instead of trusting them raw.
- **Genre combinations** are analysed as the full string
  (e.g. `Crime|Drama`) as well as exploded single genres.
- **Disagreement** is the standard deviation of a movie's ratings, with a
  polarisation share (% ≤ 2 stars plus % ≥ 4.5 stars).
- **Timestamps are UTC.** Weekday/hour patterns are in UTC, not in each
  user's local timezone, which the dataset does not provide.
- **Users are pre-filtered:** MovieLens small only includes users with at
  least 20 ratings, so "low-count user" results start at 20.

## HDFS version

On a Hadoop cluster the same job reads from HDFS — only the paths change:

```bash
hdfs dfs -mkdir -p /user/$USER/movie_ratings/raw
hdfs dfs -put data/ml-latest-small/ratings.csv /user/$USER/movie_ratings/raw/
hdfs dfs -put data/ml-latest-small/movies.csv  /user/$USER/movie_ratings/raw/
hdfs dfs -ls -h /user/$USER/movie_ratings/raw/
spark-submit src/analysis.py \
  --data-dir hdfs:///user/$USER/movie_ratings/raw \
  --output-dir hdfs:///user/$USER/movie_ratings/results
```

## BigQuery version

`sql/bigquery_queries.sql` answers the same questions in BigQuery SQL
(replace `your-project.movie_ratings` with your project/dataset).

## Data source and licence

F. Maxwell Harper and Joseph A. Konstan. 2015. *The MovieLens Datasets:
History and Context.* ACM Transactions on Interactive Intelligent
Systems (TiiS) 5, 4. Dataset: https://grouplens.org/datasets/movielens/
