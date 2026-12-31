# Data Dictionary

Source: MovieLens `ml-latest-small`, published by GroupLens Research
(University of Minnesota) — https://grouplens.org/datasets/movielens/.
Downloaded with `scripts/download_data.py`. The dataset files themselves
are not committed to this repository (see `.gitignore`); the result tables
derived from them are in `results/`.

## `ratings.csv` — one row per rating (100,836 rows)

| Column | Type | Description | Example | Notes |
|---|---|---|---|---|
| `userId` | integer | Anonymous user identifier | `1` | 610 distinct users; every user rated at least 20 movies (dataset construction rule) |
| `movieId` | integer | Movie identifier, joins to `movies.movieId` | `1` | No orphan ratings found in quality checks |
| `rating` | double | Star rating | `4.0` | Scale 0.5–5.0 in 0.5 steps; global mean ≈ 3.50 |
| `timestamp` | long | When the rating was given, seconds since Unix epoch (UTC) | `964982703` | Converted with `from_unixtime`; weekday/hour analysis is therefore in UTC, not local time |

## `movies.csv` — one row per movie (9,742 rows)

| Column | Type | Description | Example | Notes |
|---|---|---|---|---|
| `movieId` | integer | Movie identifier (primary key) | `1` | No duplicates found |
| `title` | string | Title with release year in brackets | `Toy Story (1995)` | Release year extracted with a regular expression; a few titles have no year |
| `genres` | string | Pipe-separated genre list | `Adventure\|Animation\|Children\|Comedy\|Fantasy` | Split/exploded for single-genre analysis; kept whole for genre-combination analysis; `(no genres listed)` is excluded from genre rankings |

## `links.csv` and `tags.csv` (in the download, not used in this analysis)

| File | Columns | Description |
|---|---|---|
| `links.csv` | `movieId`, `imdbId`, `tmdbId` | Cross-reference IDs for IMDb / TMDB |
| `tags.csv` | `userId`, `movieId`, `tag`, `timestamp` | Free-text tags applied by users (3,683 rows) |

## Derived fields created in `src/analysis.py`

| Field | Definition |
|---|---|
| `release_year` | Year parsed from the end of `title` |
| `rated_at`, `rating_year`, `weekday_num`, `hour_utc` | Rating timestamp converted to UTC date/time parts (`weekday_num`: 1 = Sunday … 7 = Saturday, Spark convention) |
| `weighted_rating` | Bayesian average: `(v/(v+m))·R + (m/(v+m))·C`, where `v` = ratings for the movie, `R` = its average, `C` = global average, `m = 50`. Shrinks small-sample averages toward the global mean |
| `strictness` | User group from their average rating: Strict ≤ 3.0, Balanced 3.0–4.0, Generous ≥ 4.0 |
| `activity` | User group from rating count: Light < 50, Regular 50–149, Power user 150+ |
| `stddev_rating` | Standard deviation of a movie's ratings — the disagreement measure |
| `polarisation_pct` | % of ratings ≤ 2.0 plus % ≥ 4.5 for a movie |

## Result tables (`results/`)

| File | Contents |
|---|---|
| `summary.json` | Headline counts, global average, date range |
| `data_quality_report.json` | Every quality check, its result and pass/fail |
| `top_rated_movies_min50.csv` | Top 20 by weighted rating (≥ 50 ratings) |
| `most_rated_movies.csv` | Top 20 by number of ratings |
| `top_rated_naive_no_minimum.csv` | Top 10 by raw average with no minimum — shown to demonstrate small-sample distortion |
| `genre_single.csv` | Ratings, movies and average per single genre |
| `genre_combinations_most_common.csv` / `genre_combinations_best_rated_min200.csv` | Full genre-string combinations, by volume and by average (≥ 200 ratings) |
| `genre_combo_size.csv` | Results grouped by how many genres a combination contains |
| `rating_trend_by_year.csv` | Volume, average and active users per rating year |
| `ratings_by_release_decade.csv` | Ratings and average by movie release decade |
| `rating_distribution.csv` | Count per star value |
| `user_groups.csv` / `user_group_summary.csv` | Per-user strictness/activity and the grouped summary |
| `low_count_movies_sensitivity.csv` / `low_count_users_sensitivity.csv` | How averages behave for movies/users with very few ratings |
| `most_disagreed_movies_min50.csv` / `most_agreed_movies_min50.csv` | Highest/lowest rating standard deviation (≥ 50 ratings) |
| `ratings_by_weekday_utc.csv`, `ratings_by_hour_utc.csv`, `ratings_weekday_hour_utc.csv` | When ratings are given (UTC) |
| `top3_per_first_genre_min30.csv` | Window-function ranking inside each first-listed genre |
