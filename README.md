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

## Charts

### 1. Top-rated movies
![Top-rated movies](charts/01_top_rated_movies.png)

### 2. Genre popularity
![Genre popularity](charts/02_genre_popularity.png)

### 3. Genre combinations
![Genre combinations](charts/03_genre_combinations.png)

### 4. Rating trend by year
![Rating trend by year](charts/04_rating_trend_by_year.png)

### 5. Rating distribution
![Rating distribution](charts/05_rating_distribution.png)

### 6. User strictness groups
![User strictness groups](charts/06_user_strictness_groups.png)

### 7. Low-count distortion
![Low-count distortion](charts/07_low_count_distortion.png)

### 8. Most disagreed movies
![Most disagreed movies](charts/08_most_disagreed_movies.png)

### 9. Weekday / hour heatmap
![Weekday hour heatmap](charts/09_weekday_hour_heatmap.png)

### 10. Ratings by release decade
![Ratings by release decade](charts/10_ratings_by_release_decade.png)

## Evidence (original terminal captures)

### 1. Dataset listing
![Dataset listing](evidence/01_dataset_listing.png)

### 2. Versions
![Versions](evidence/02_versions.png)

### 3. Data quality
![Data quality](evidence/03_data_quality.png)

### 4. Analysis run
![Analysis run](evidence/04_analysis_run.png)

### 5. Charts run
![Charts run](evidence/05_charts_run.png)

### 6. Streaming run
![Streaming run](evidence/06_streaming_run.png)

### 7. Genres and combinations
![Genres and combinations](evidence/07_genres_and_combinations.png)

### 8. Users and low count
![Users and low count](evidence/08_users_and_low_count.png)

### 9. Disagreement, weekday and hour
![Disagreement weekday hour](evidence/09_disagreement_weekday_hour.png)

### 10. Repository listing
![Repository listing](evidence/10_repository_listing.png)

## Architecture

![Architecture drawing](deliverables/07_architecture_drawing.png)

## Deliverables

- [Submission checklist](deliverables/00_submission_checklist.md)
- [Git repository link](deliverables/01_git_repository_link.txt)
- [HDFS file listing](deliverables/02_hdfs_file_listing.txt)
- [Screenshots of all steps (PDF)](deliverables/03_screenshots_all_steps.pdf)
- [Screenshots of all steps (Word)](deliverables/03_screenshots_all_steps.docx)
- [Field visit notes](deliverables/05_field_visit_notes.txt)
- [Final project report (PDF)](deliverables/06_final_project_report.pdf)
- [Final project report (Word)](deliverables/06_final_project_report.docx)
- [Architecture drawing (PDF)](deliverables/07_architecture_drawing.pdf)
- [Poster A3 print (PDF)](deliverables/08_poster_A3_print.pdf)
- [Presentation slides (PDF)](deliverables/09_presentation_slides.pdf)
- [Presentation slides (PowerPoint)](deliverables/09_presentation_slides.pptx)

## Results tables

All result tables are in [`results/`](results/) — including
`top_rated_movies_min50.csv`, `genre_single.csv`,
`genre_combinations_most_common.csv`, `rating_trend_by_year.csv`,
`rating_distribution.csv`, `user_group_summary.csv`,
`most_disagreed_movies_min50.csv`, `ratings_weekday_hour_utc.csv`,
`ratings_by_release_decade.csv`, `summary.json` and
`data_quality_report.json`.

## Data source and licence

F. Maxwell Harper and Joseph A. Konstan. 2015. *The MovieLens Datasets:
History and Context.* ACM Transactions on Interactive Intelligent
Systems (TiiS) 5, 4. Dataset: https://grouplens.org/datasets/movielens/
