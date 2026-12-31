"""Matplotlib charts from the Spark result tables in results/.

Run after src/analysis.py:
    python src/charts.py --results-dir results --charts-dir charts
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

NAVY, TEAL, ORANGE, GREY = "#1f3864", "#2a9d8f", "#e76f51", "#8d99ae"
plt.rcParams.update({"figure.dpi": 150, "font.size": 10, "axes.titlesize": 12,
                     "axes.titleweight": "bold", "axes.edgecolor": GREY})


def save(fig, charts_dir, name):
    fig.tight_layout()
    fig.savefig(Path(charts_dir) / name, bbox_inches="tight")
    plt.close(fig)
    print("  wrote", Path(charts_dir) / name)


def short(title, n=34):
    return title if len(title) <= n else title[:n - 1] + "…"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--charts-dir", default="charts")
    args = parser.parse_args()
    r, c = Path(args.results_dir), Path(args.charts_dir)
    c.mkdir(parents=True, exist_ok=True)

    # 1. Top-rated movies (weighted rating, min 50 ratings)
    d = pd.read_csv(r / "top_rated_movies_min50.csv").head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh([short(t) for t in d.title], d.weighted_rating, color=NAVY)
    for i, (w, n) in enumerate(zip(d.weighted_rating, d.n_ratings)):
        ax.text(w + 0.02, i, f"{w:.2f}  (n={n})", va="center", fontsize=8)
    ax.set_xlim(3.8, 5.0); ax.set_xlabel("Bayesian weighted rating (prior weight m=50)")
    ax.set_title("Top 10 movies by weighted rating (at least 50 ratings)")
    save(fig, c, "01_top_rated_movies.png")

    # 2. Single genres: popularity vs average rating
    d = pd.read_csv(r / "genre_single.csv")
    fig, ax = plt.subplots(figsize=(9, 5))
    colours = [TEAL if v >= d.avg_rating.median() else GREY for v in d.avg_rating]
    ax.barh(d.genre.iloc[::-1], d.n_ratings.iloc[::-1], color=colours[::-1])
    ax.set_xlabel("Number of ratings"); ax.set_title("Ratings per single genre (teal = above-median average)")
    save(fig, c, "02_genre_popularity.png")

    # 3. Genre combinations: best rated (min 200 ratings)
    d = pd.read_csv(r / "genre_combinations_best_rated_min200.csv").head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh([short(g, 42) for g in d.genres], d.avg_rating, color=ORANGE)
    for i, (a, n) in enumerate(zip(d.avg_rating, d.n_ratings)):
        ax.text(a + 0.02, i, f"{a:.2f}  (n={n})", va="center", fontsize=8)
    ax.set_xlim(3.4, 4.6); ax.set_xlabel("Average rating")
    ax.set_title("Best-rated genre combinations (at least 200 ratings)")
    save(fig, c, "03_genre_combinations.png")

    # 4. Rating trend by year the rating was given
    d = pd.read_csv(r / "rating_trend_by_year.csv")
    fig, ax1 = plt.subplots(figsize=(9, 4.6))
    ax1.bar(d.rating_year, d.n_ratings, color=GREY, alpha=0.55, label="Ratings per year")
    ax1.set_xlabel("Year rating was given"); ax1.set_ylabel("Ratings")
    ax2 = ax1.twinx()
    ax2.plot(d.rating_year, d.avg_rating, color=NAVY, marker="o", lw=2, label="Average rating")
    ax2.set_ylabel("Average rating"); ax2.set_ylim(3.0, 4.0)
    ax1.set_title("Rating volume and average rating over time")
    save(fig, c, "04_rating_trend_by_year.png")

    # 5. Rating distribution
    d = pd.read_csv(r / "rating_distribution.csv")
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.bar(d.rating.astype(str), d.n_ratings, color=TEAL)
    ax.set_xlabel("Stars"); ax.set_ylabel("Ratings"); ax.set_title("Distribution of ratings (0.5-5.0 stars)")
    save(fig, c, "05_rating_distribution.png")

    # 6. Strict / balanced / generous users
    d = pd.read_csv(r / "user_group_summary.csv").groupby("strictness", as_index=False).n_users.sum()
    order = ["Strict (avg <= 3.0)", "Balanced (3.0 < avg < 4.0)", "Generous (avg >= 4.0)"]
    d = d.set_index("strictness").reindex(order).reset_index()
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.bar(["Strict\n(avg ≤ 3.0)", "Balanced\n(3.0–4.0)", "Generous\n(avg ≥ 4.0)"],
           d.n_users, color=[ORANGE, GREY, TEAL])
    for i, v in enumerate(d.n_users):
        ax.text(i, v + 4, str(int(v)), ha="center", fontweight="bold")
    ax.set_ylabel("Users"); ax.set_title("Users grouped by how strictly they rate (610 users)")
    save(fig, c, "06_user_strictness_groups.png")

    # 7. Low-count distortion: share of movies averaging 4.5+ by rating count
    d = pd.read_csv(r / "low_count_movies_sensitivity.csv")
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    ax.bar(d.count_bin, d["pct_movies_avg_4_5_plus"], color=ORANGE)
    for i, v in enumerate(d["pct_movies_avg_4_5_plus"]):
        ax.text(i, v + 0.7, f"{v:.1f}%", ha="center", fontsize=9)
    ax.set_ylabel("% of movies with average ≥ 4.5")
    ax.set_xlabel("Ratings per movie")
    ax.set_title("Why a minimum-ratings rule matters: tiny samples inflate averages")
    plt.setp(ax.get_xticklabels(), rotation=18, ha="right")
    save(fig, c, "07_low_count_distortion.png")

    # 8. Most disagreed-about movies (standard deviation)
    d = pd.read_csv(r / "most_disagreed_movies_min50.csv").head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh([short(t) for t in d.title], d.stddev_rating, color=NAVY)
    for i, (s, a) in enumerate(zip(d.stddev_rating, d.avg_rating)):
        ax.text(s + 0.02, i, f"sd={s:.2f}, avg={a:.2f}", va="center", fontsize=8)
    ax.set_xlim(0, d.stddev_rating.max() * 1.3)
    ax.set_xlabel("Standard deviation of ratings")
    ax.set_title("Movies users disagree about most (at least 50 ratings)")
    save(fig, c, "08_most_disagreed_movies.png")

    # 9. Weekday and hour heatmap (UTC)
    d = pd.read_csv(r / "ratings_weekday_hour_utc.csv")
    pivot = d.pivot(index="weekday_num", columns="hour_utc", values="n_ratings").fillna(0)
    fig, ax = plt.subplots(figsize=(10, 4.2))
    img = ax.imshow(pivot.values, aspect="auto", cmap="YlGnBu")
    ax.set_yticks(range(7), ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"])
    ax.set_xticks(range(0, 24, 2), [f"{h:02d}:00" for h in range(0, 24, 2)])
    ax.set_xlabel("Hour of day (UTC)"); ax.set_title("When ratings are given: weekday × hour (UTC)")
    fig.colorbar(img, ax=ax, label="Ratings")
    save(fig, c, "09_weekday_hour_heatmap.png")

    # 10. Average rating by release decade
    d = pd.read_csv(r / "ratings_by_release_decade.csv")
    d = d[d.release_decade >= 1930]
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    ax.bar(d.release_decade.astype(str) + "s", d.avg_rating, color=TEAL)
    ax.set_ylim(3.0, 4.2); ax.set_ylabel("Average rating"); ax.set_xlabel("Movie release decade")
    ax.set_title("Older movies that survive in the catalogue are rated higher")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    save(fig, c, "10_ratings_by_release_decade.png")


if __name__ == "__main__":
    main()
