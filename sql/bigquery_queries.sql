-- =====================================================================
-- Movie Ratings Analysis - BigQuery version of the PySpark analysis
-- Project/dataset placeholders: replace `your-project.movie_ratings`
-- with your own Google Cloud project and dataset.
--
-- Load the CSVs first (BigQuery console > Create table > Upload, or):
--   bq load --source_format=CSV --autodetect \
--     your-project:movie_ratings.ratings ratings.csv
--   bq load --source_format=CSV --autodetect \
--     your-project:movie_ratings.movies movies.csv
-- =====================================================================

-- 0. Data-quality checks ------------------------------------------------
SELECT
  COUNT(*)                                   AS rating_rows,
  COUNTIF(userId IS NULL OR movieId IS NULL
          OR rating IS NULL)                 AS null_key_rows,
  COUNTIF(rating < 0.5 OR rating > 5.0)      AS ratings_out_of_range,
  COUNT(DISTINCT userId)                     AS distinct_users,
  COUNT(DISTINCT movieId)                    AS distinct_movies_rated
FROM `your-project.movie_ratings.ratings`;

-- Duplicate user/movie pairs (should return no rows)
SELECT userId, movieId, COUNT(*) AS times_rated
FROM `your-project.movie_ratings.ratings`
GROUP BY userId, movieId
HAVING times_rated > 1;

-- Ratings pointing at a movie that is not in the catalogue (orphans)
SELECT COUNT(*) AS orphan_ratings
FROM `your-project.movie_ratings.ratings` r
LEFT JOIN `your-project.movie_ratings.movies` m USING (movieId)
WHERE m.movieId IS NULL;

-- 1. Top-rated movies (minimum 50 ratings, Bayesian weighted rating) ---
WITH global AS (
  SELECT AVG(rating) AS c FROM `your-project.movie_ratings.ratings`
),
movie_stats AS (
  SELECT m.movieId, m.title, m.genres,
         COUNT(*) AS n_ratings,
         AVG(r.rating) AS avg_rating,
         STDDEV(r.rating) AS stddev_rating
  FROM `your-project.movie_ratings.ratings` r
  JOIN `your-project.movie_ratings.movies` m USING (movieId)
  GROUP BY m.movieId, m.title, m.genres
)
SELECT title, genres, n_ratings,
       ROUND(avg_rating, 4) AS avg_rating,
       ROUND((n_ratings / (n_ratings + 50)) * avg_rating
             + (50 / (n_ratings + 50)) * (SELECT c FROM global), 4)
         AS weighted_rating
FROM movie_stats
WHERE n_ratings >= 50
ORDER BY weighted_rating DESC, n_ratings DESC
LIMIT 20;

-- 2a. Single genres: explode the pipe-separated list -------------------
SELECT genre,
       COUNT(*) AS n_ratings,
       COUNT(DISTINCT m.movieId) AS n_movies,
       ROUND(AVG(r.rating), 4) AS avg_rating
FROM `your-project.movie_ratings.ratings` r
JOIN `your-project.movie_ratings.movies` m USING (movieId),
UNNEST(SPLIT(m.genres, '|')) AS genre
WHERE genre != '(no genres listed)'
GROUP BY genre
ORDER BY n_ratings DESC;

-- 2b. Genre combinations (the full string, e.g. 'Action|Sci-Fi') -------
SELECT m.genres AS genre_combination,
       ARRAY_LENGTH(SPLIT(m.genres, '|')) AS n_genres_in_combo,
       COUNT(*) AS n_ratings,
       COUNT(DISTINCT m.movieId) AS n_movies,
       ROUND(AVG(r.rating), 4) AS avg_rating
FROM `your-project.movie_ratings.ratings` r
JOIN `your-project.movie_ratings.movies` m USING (movieId)
WHERE m.genres != '(no genres listed)'
GROUP BY genre_combination, n_genres_in_combo
HAVING n_ratings >= 200
ORDER BY avg_rating DESC, n_ratings DESC
LIMIT 20;

-- 3. Rating trend by year the rating was given --------------------------
SELECT EXTRACT(YEAR FROM TIMESTAMP_SECONDS(r.timestamp)) AS rating_year,
       COUNT(*) AS n_ratings,
       ROUND(AVG(r.rating), 4) AS avg_rating,
       COUNT(DISTINCT r.userId) AS active_users
FROM `your-project.movie_ratings.ratings` r
GROUP BY rating_year
ORDER BY rating_year;

-- 4. Strict / balanced / generous users ---------------------------------
WITH user_stats AS (
  SELECT userId,
         COUNT(*) AS n_ratings,
         AVG(rating) AS avg_rating
  FROM `your-project.movie_ratings.ratings`
  GROUP BY userId
)
SELECT
  CASE WHEN avg_rating <= 3.0 THEN 'Strict (avg <= 3.0)'
       WHEN avg_rating >= 4.0 THEN 'Generous (avg >= 4.0)'
       ELSE 'Balanced (3.0 < avg < 4.0)' END AS strictness,
  CASE WHEN n_ratings < 50  THEN 'Light (<50 ratings)'
       WHEN n_ratings < 150 THEN 'Regular (50-149)'
       ELSE 'Power user (150+)' END AS activity,
  COUNT(*) AS n_users,
  SUM(n_ratings) AS n_ratings,
  ROUND(AVG(avg_rating), 4) AS mean_of_user_avgs
FROM user_stats
GROUP BY strictness, activity
ORDER BY strictness, activity;

-- 5. Low-count sensitivity: how tiny samples inflate movie averages ----
WITH movie_stats AS (
  SELECT movieId, COUNT(*) AS n_ratings, AVG(rating) AS avg_rating
  FROM `your-project.movie_ratings.ratings`
  GROUP BY movieId
)
SELECT
  CASE WHEN n_ratings = 1 THEN '1 rating'
       WHEN n_ratings <= 4 THEN '2-4 ratings'
       WHEN n_ratings <= 9 THEN '5-9 ratings'
       WHEN n_ratings <= 19 THEN '10-19 ratings'
       WHEN n_ratings <= 49 THEN '20-49 ratings'
       ELSE '50+ ratings' END AS count_bin,
  COUNT(*) AS n_movies,
  ROUND(AVG(avg_rating), 4) AS mean_movie_avg,
  ROUND(AVG(IF(avg_rating = 5.0, 1, 0)) * 100, 2) AS pct_movies_avg_exactly_5,
  ROUND(AVG(IF(avg_rating >= 4.5, 1, 0)) * 100, 2) AS pct_movies_avg_4_5_plus
FROM movie_stats
GROUP BY count_bin
ORDER BY MIN(n_ratings);

-- 6. Movies users disagree about most (min 50 ratings) ------------------
SELECT m.title, m.genres,
       COUNT(*) AS n_ratings,
       ROUND(AVG(r.rating), 4) AS avg_rating,
       ROUND(STDDEV(r.rating), 4) AS stddev_rating,
       ROUND(AVG(IF(r.rating <= 2.0, 1, 0)) * 100, 2) AS pct_low_2_or_less,
       ROUND(AVG(IF(r.rating >= 4.5, 1, 0)) * 100, 2) AS pct_high_4_5_plus
FROM `your-project.movie_ratings.ratings` r
JOIN `your-project.movie_ratings.movies` m USING (movieId)
GROUP BY m.title, m.genres
HAVING n_ratings >= 50
ORDER BY stddev_rating DESC
LIMIT 20;

-- 7. Weekday and hour of day (timestamps are UTC) -----------------------
SELECT FORMAT_TIMESTAMP('%A', TIMESTAMP_SECONDS(timestamp)) AS weekday,
       EXTRACT(DAYOFWEEK FROM TIMESTAMP_SECONDS(timestamp)) AS weekday_num,
       COUNT(*) AS n_ratings,
       ROUND(AVG(rating), 4) AS avg_rating
FROM `your-project.movie_ratings.ratings`
GROUP BY weekday, weekday_num
ORDER BY weekday_num;

SELECT EXTRACT(HOUR FROM TIMESTAMP_SECONDS(timestamp)) AS hour_utc,
       COUNT(*) AS n_ratings,
       ROUND(AVG(rating), 4) AS avg_rating
FROM `your-project.movie_ratings.ratings`
GROUP BY hour_utc
ORDER BY hour_utc;
