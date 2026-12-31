"""Build report, screenshots file, architecture, poster and slides.

REPO_URL env var sets the GitHub link printed in the documents.
"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A3, A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
REPO, OUT = ROOT, ROOT / "deliverables"
OUT.mkdir(exist_ok=True)
RESULTS, CHARTS, EVIDENCE = REPO / "results", REPO / "charts", REPO / "evidence"
REPO_URL = os.environ.get("REPO_URL", "https://github.com/malikkamranorakzai-coder/movie-ratings-analysis-spark")
NAVY = colors.HexColor("#1f3864"); TEAL = colors.HexColor("#2a9d8f")
ORANGE = colors.HexColor("#e76f51"); LIGHT = colors.HexColor("#eef2f7")

styles = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("t", parent=styles["Title"], textColor=NAVY, fontSize=26, leading=31),
    "subtitle": ParagraphStyle("st", parent=styles["Normal"], alignment=TA_CENTER, fontSize=12, leading=16),
    "h1": ParagraphStyle("h1", parent=styles["Heading1"], textColor=NAVY, fontSize=16, spaceBefore=16),
    "h2": ParagraphStyle("h2", parent=styles["Heading2"], textColor=TEAL, fontSize=13, spaceBefore=12),
    "body": ParagraphStyle("b", parent=styles["Normal"], alignment=TA_JUSTIFY, fontSize=10.5, leading=15),
    "bullet": ParagraphStyle("bul", parent=styles["Normal"], leftIndent=14, bulletIndent=4,
                             fontSize=10.5, leading=15),
    "caption": ParagraphStyle("cap", parent=styles["Normal"], alignment=TA_CENTER,
                              fontSize=9, textColor=colors.HexColor("#555555"), spaceBefore=4),
    "cell": ParagraphStyle("cell", parent=styles["Normal"], fontSize=8.5, leading=10.5),
    "cellh": ParagraphStyle("cellh", parent=styles["Normal"], fontSize=8.5, leading=10.5,
                            textColor=colors.white, fontName="Helvetica-Bold"),
}

def P(text, style="body"): return Paragraph(text, S[style])
def bullets(items): return [Paragraph(t, S["bullet"], bulletText="•") for t in items]

def df_table(df, widths=None):
    data = [[Paragraph(str(c), S["cellh"]) for c in df.columns]]
    for row in df.itertuples(index=False):
        data.append([Paragraph(str(v), S["cell"]) for v in row])
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="CENTER")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8c4d4")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t

def chart(name, caption, width=16 * cm):
    path = CHARTS / name
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    return [RLImage(str(path), width=width, height=width * h / w), P(caption, "caption"), Spacer(1, 6)]

def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(2 * cm, 1.2 * cm, "Movie Ratings Analysis Using Apache Spark — MovieLens ml-latest-small")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()

# ================= architecture drawing ======================================
def architecture():
    fig, ax = plt.subplots(figsize=(13, 7.5))
    ax.set_xlim(0, 130); ax.set_ylim(0, 75); ax.axis("off")
    ax.set_title("Movie Ratings Analysis — System Architecture", fontsize=17,
                 fontweight="bold", color="#1f3864", pad=14)
    boxes = [
        (2, 52, 24, 14, "#1f3864", "white", "MovieLens\nml-latest-small\n(GroupLens, public)"),
        (2, 30, 24, 14, "#eef2f7", "#1f3864", "ratings.csv  100,836 rows\nmovies.csv  9,742 rows\n610 users"),
        (2, 8, 24, 14, "#eef2f7", "#1f3864", "HDFS raw zone\n/user/$USER/movie_ratings/raw\n(cluster deployment)"),
        (36, 52, 26, 14, "#2a9d8f", "white", "Data-quality checks\nsrc/data_quality.py\nnulls · duplicates · range\norphans · timestamps"),
        (36, 30, 26, 14, "#1f3864", "white", "Apache Spark (PySpark)\nsrc/analysis.py\njoin · explode genres\ngroupBy · window ranking"),
        (36, 8, 26, 14, "#e76f51", "white", "Structured Streaming\nsrc/streaming_simulation.py\nbatch files → running\ncount & average"),
        (72, 52, 24, 14, "#eef2f7", "#1f3864", "Results tables\nresults/*.csv + summary.json\n22 output files"),
        (72, 30, 24, 14, "#eef2f7", "#1f3864", "BigQuery SQL\nsql/bigquery_queries.sql\nsame questions, cloud SQL"),
        (72, 8, 24, 14, "#eef2f7", "#1f3864", "Notebook\nnotebooks/\nmovie_ratings_analysis.ipynb"),
        (104, 52, 24, 14, "#2a9d8f", "white", "Matplotlib charts\nsrc/charts.py\n10 PNG charts"),
        (104, 30, 24, 14, "#1f3864", "white", "Report · Poster\nSlides · Screenshots\n(deliverables)"),
        (104, 8, 24, 14, "#eef2f7", "#1f3864", "GitHub repository\ncode · SQL · data dictionary\nevidence captures"),
    ]
    for x, y, w, h, face, tc, text in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.6",
                                    facecolor=face, edgecolor="#1f3864", lw=1.2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=9.5, color=tc, fontweight="bold")
    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=16, color="#1f3864", lw=1.6))
    arrow(14, 52, 14, 45); arrow(26, 37, 35, 37); arrow(26, 15, 35, 33)
    arrow(49, 52, 49, 45); arrow(62, 37, 71, 55); arrow(62, 34, 71, 37)
    arrow(62, 15, 71, 55); arrow(96, 59, 103, 59); arrow(116, 52, 116, 45)
    arrow(96, 37, 103, 34); arrow(96, 15, 103, 12); arrow(84, 30, 84, 23)
    fig.tight_layout()
    fig.savefig(OUT / "07_architecture_drawing.png", dpi=200, bbox_inches="tight")
    fig.savefig(OUT / "07_architecture_drawing.pdf", bbox_inches="tight")
    plt.close(fig)
    print("architecture done")

# ================= final report ==============================================
def report():
    top = pd.read_csv(RESULTS / "top_rated_movies_min50.csv").head(10)
    genre = pd.read_csv(RESULTS / "genre_single.csv")
    combo = pd.read_csv(RESULTS / "genre_combinations_best_rated_min200.csv").head(8)
    users = pd.read_csv(RESULTS / "user_group_summary.csv")
    lowm = pd.read_csv(RESULTS / "low_count_movies_sensitivity.csv")
    disag = pd.read_csv(RESULTS / "most_disagreed_movies_min50.csv").head(8)
    weekday = pd.read_csv(RESULTS / "ratings_by_weekday_utc.csv")

    story = [Spacer(1, 3.2 * cm), P("Movie Ratings Analysis<br/>Using Apache Spark", "title"),
             Spacer(1, 0.6 * cm),
             P("Top-rated movies, genres and genre combinations, rating trends,<br/>"
               "strict vs generous users, disagreement, and when people rate", "subtitle"),
             Spacer(1, 1.2 * cm),
             P("Dataset: MovieLens ml-latest-small (GroupLens) — 100,836 ratings · "
               "9,742 movies · 610 users<br/>Tools: Apache Spark (PySpark 3.5.3) · Python · Matplotlib<br/>"
               f"Repository: {REPO_URL}<br/>Collaborator: Faiza2k (github.com/Faiza2k)", "subtitle"),
             PageBreak()]

    story += [P("Abstract", "h1"),
              P("This project analyses the public MovieLens dataset with Apache Spark (PySpark) to find "
                "which movies are genuinely top-rated, which genres and genre combinations are popular "
                "and well rated, how ratings change over time, whether users are strict or generous, "
                "which movies divide opinion most, and when ratings are given. Two safeguards run "
                "through every result: headline movie rankings require at least 50 ratings, and a "
                "Bayesian weighted rating shrinks small-sample averages toward the global mean. "
                "Without those guards the 'best movie ever' is a title with a single 5-star vote. "
                "The global average rating is 3.50 stars; <i>The Shawshank Redemption</i> leads the "
                "weighted ranking, Drama is the most-rated genre while Film-Noir averages highest, "
                "and the <i>Crime|Drama</i> combination averages exactly 4.00 across 2,315 ratings. "
                "Most users (405 of 610) are balanced raters; 153 are generous and 52 strict. "
                "Results are produced by a reproducible PySpark pipeline with automated data-quality "
                "checks, a Structured Streaming replay, equivalent BigQuery SQL, and Matplotlib charts.")]
    story += [P("1. Introduction and questions", "h1"),
              P("Movie platforms collect millions of star ratings, but a raw average is a misleading "
                "summary: it hides how many people rated, how much they disagreed, and who the raters "
                "were. This project uses Spark's distributed DataFrame API — the same code scales from "
                "this 100k-row sample to a full platform export on HDFS — to answer:")]
    story += bullets([
        "Which movies are top-rated once small samples are handled honestly?",
        "Which single genres, and which genre <b>combinations</b>, are most popular and best rated?",
        "How do rating volume and average rating trend over time, and by release decade?",
        "Are users strict or generous, and how does that interact with how much they rate?",
        "How badly do movies and users with very few ratings distort the headline results?",
        "Which movies do users disagree about most?",
        "When do people rate — by weekday and hour of day?",
    ])
    story += [P("2. Dataset and data quality", "h1"),
              P("MovieLens <i>ml-latest-small</i> (GroupLens, University of Minnesota) contains "
                "100,836 ratings of 9,742 movies by 610 users, given between 29 March 1996 and "
                "24 September 2018 (UTC). Ratings use a 0.5–5.0 star scale in half-star steps; every "
                "user rated at least 20 movies, a construction rule of this dataset that matters for "
                "the low-count user analysis. <i>ratings.csv</i> holds userId, movieId, rating and a "
                "Unix timestamp; <i>movies.csv</i> holds movieId, title (with release year) and a "
                "pipe-separated genre list. Full definitions are in the data dictionary "
                "(<i>docs/data_dictionary.md</i> in the repository)."),
              P("Before any analysis, <i>src/data_quality.py</i> runs 18 checks: row counts, nulls in "
                "every column, duplicate user–movie pairs, duplicate movie IDs, ratings outside "
                "0.5–5.0, ratings off the half-star step, ratings pointing at unknown movies, "
                "unrated catalogue movies, missing genres, timestamp range and distinct users. "
                "<b>All checks pass.</b> Two findings are reported rather than treated as failures: "
                "18 catalogue movies have no ratings, and 34 movies have '(no genres listed)' and are "
                "excluded from genre rankings. The machine-readable report is "
                "<i>results/data_quality_report.json</i>.")]
    story += [P("3. Method", "h1"),
              P("The pipeline (<i>src/analysis.py</i>) loads both CSVs with explicit schemas, joins "
                "ratings to movies, parses release year from the title, and converts timestamps to "
                "UTC date/time parts. Aggregations use Spark <i>groupBy</i> with count, average and "
                "standard deviation; single genres are produced by splitting and exploding the genre "
                "list, while combinations keep the full string; a window function ranks the top 3 "
                "movies inside each first-listed genre. Two statistical safeguards are applied "
                "throughout:")]
    story += bullets([
        "<b>Minimum-ratings guard:</b> headline rankings require ≥ 50 ratings per movie "
        "(≥ 200 for genre combinations). Section 7 shows why.",
        "<b>Bayesian weighted rating:</b> (v/(v+m))·R + (m/(v+m))·C with m = 50, v = the movie's "
        "rating count, R = its average and C = 3.5016, the global average. Small samples are "
        "pulled toward the mean instead of being trusted raw.",
        "<b>Disagreement</b> is measured by the standard deviation of a movie's ratings, plus a "
        "polarisation share: % of ratings ≤ 2 stars plus % ≥ 4.5 stars.",
        "<b>User groups:</b> Strict = average ≤ 3.0, Balanced = 3.0–4.0, Generous = ≥ 4.0; "
        "activity = Light (&lt;50 ratings), Regular (50–149), Power user (150+).",
    ])
    story += [P("A Structured Streaming simulation (<i>src/streaming_simulation.py</i>) replays the "
                "first 3,000 ratings in timestamp order as three arriving batch files and maintains a "
                "running count and average — the same aggregation a live platform would run, with "
                "Kafka/Kinesis/Pub/Sub replacing the folder source in production. "
                "<i>sql/bigquery_queries.sql</i> answers the same questions in BigQuery SQL, and the "
                "README gives the HDFS commands for running the identical job on a Hadoop cluster; "
                "only the input/output paths change.", "body")]

    story += [P("4. Top-rated and most-rated movies", "h1"),
              P("<i>The Shawshank Redemption</i> (1994) leads by a clear margin: 4.429 average over "
                "317 ratings, weighted 4.3027. The rest of the top 10 clusters between 4.08 and 4.13 "
                "weighted, dominated by 1990s titles (<i>Fight Club</i>, <i>Pulp Fiction</i>, "
                "<i>The Matrix</i>, <i>Forrest Gump</i>) with <i>The Godfather</i> and the original "
                "<i>Star Wars</i> as the older exceptions. Popularity and quality overlap but are not "
                "the same: <i>Forrest Gump</i> is the most-rated movie (329) yet ranks 10th by "
                "weighted rating, and <i>Jurassic Park</i> (238 ratings, 3.75 average) is heavily "
                "rated without being top-rated.")]
    story += [df_table(top[["title", "genres", "n_ratings", "avg_rating", "weighted_rating"]]
                        .rename(columns={"title": "Movie", "genres": "Genres", "n_ratings": "Ratings",
                                         "avg_rating": "Average", "weighted_rating": "Weighted"}),
                        widths=[5.6 * cm, 4.6 * cm, 1.8 * cm, 2 * cm, 2 * cm]),
              P("Table 1 — Top 10 movies by Bayesian weighted rating (minimum 50 ratings).", "caption")]
    story += chart("01_top_rated_movies.png", "Figure 1 — Top 10 movies by weighted rating.")

    story += [P("5. Genres and genre combinations", "h1"),
              P("Drama (41,928 ratings across 4,349 movies) and Comedy (39,053) dominate volume, "
                "followed by Action and Thriller. Volume is not quality: the highest single-genre "
                "averages belong to small, curated genres — Film-Noir 3.92 (870 ratings), War 3.81, "
                "Documentary 3.80 — while Horror averages lowest at 3.26 and Comedy, despite its "
                "volume, only 3.38. A rating for a multi-genre movie counts once per genre in this "
                "view, which is why the combination view matters.")]
    story += chart("02_genre_popularity.png", "Figure 2 — Ratings per single genre.")
    story += [P("Keeping the full genre string, plain <i>Comedy</i> is the most common combination "
                "(7,196 ratings, but only 3.20 average) and plain <i>Drama</i> second (6,291; 3.69). "
                "Among combinations with at least 200 ratings, <i>Comedy|Drama|Romance|War</i> "
                "averages highest (4.16, but only 5 movies — largely <i>Forrest Gump</i>), while "
                "<i>Crime|Drama</i> is the standout at scale: 4.00 average over 2,315 ratings and "
                "134 movies, the combination behind <i>Shawshank</i> and <i>The Godfather</i>. "
                "Movies with more genres attached average slightly higher (3.43 for single-genre to "
                "about 3.53 for three-to-five-genre combinations), partly because well-documented, "
                "well-known films accumulate genre tags.")]
    story += [df_table(combo[["genres", "n_ratings", "n_movies", "avg_rating"]]
                        .rename(columns={"genres": "Genre combination", "n_ratings": "Ratings",
                                         "n_movies": "Movies", "avg_rating": "Average"}),
                        widths=[7.5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm]),
              P("Table 2 — Best-rated genre combinations (minimum 200 ratings).", "caption")]
    story += chart("03_genre_combinations.png", "Figure 3 — Best-rated genre combinations.")

    story += [P("6. Rating trends over time", "h1"),
              P("Ratings span 1996–2018, but volume does not grow smoothly: spikes in 2000 (10,061) "
                "and 2017 (8,198) reflect catalogue imports and dataset collection, not a sudden "
                "surge in film-watching, so year-to-year volume should not be read as audience "
                "behaviour. The average rating stays in a 3.31–3.88 band with no steady drift. "
                "By <b>release decade</b> the pattern is clearer and is a textbook survivorship "
                "effect: 1940s movies average 3.87 and 1950s–1970s movies 3.78–3.85, while 1990s "
                "movies average 3.43 — the catalogue keeps the best old films and almost everything "
                "recent, good or bad. The rating distribution itself is left-skewed toward "
                "generosity: 4.0 is the most common rating (26,818), and ratings of 4+ outnumber "
                "ratings of 2 or below by roughly four to one.")]
    story += chart("04_rating_trend_by_year.png", "Figure 4 — Rating volume and average by year given.")
    story += chart("10_ratings_by_release_decade.png", "Figure 5 — Average rating by release decade.")
    story += chart("05_rating_distribution.png", "Figure 6 — Distribution of star ratings.")

    story += [P("7. Strict vs generous users, and the low-count problem", "h1"),
              P("Grouping the 610 users by their average rating: <b>52 strict</b> (≤ 3.0), "
                "<b>405 balanced</b> and <b>153 generous</b> (≥ 4.0). Generous users are "
                "disproportionately light raters (73 of 153 rated fewer than 50 movies), while power "
                "users — 176 people who supplied about three-quarters of all ratings — rate slightly "
                "more strictly (mean of user averages ≈ 3.55) than light users (≈ 3.62). Any "
                "'average movie rating' is therefore mostly the opinion of a committed minority.")]
    story += [df_table(users.rename(columns={"strictness": "Strictness", "activity": "Activity",
                                             "n_users": "Users", "n_ratings": "Ratings",
                                             "mean_of_user_avgs": "Mean user avg"}),
                        widths=[4.6 * cm, 3.6 * cm, 1.8 * cm, 2.2 * cm, 2.8 * cm]),
              P("Table 3 — Users by strictness and activity.", "caption")]
    story += chart("06_user_strictness_groups.png", "Figure 7 — Strict, balanced and generous users.")
    story += [P("The low-count check is the most important methodological result. Of 3,446 movies "
                "with a single rating, 16.86% average 4.5 or more and 8.39% average a perfect 5.0; "
                "of movies with 50+ ratings, <b>none</b> averages 4.5+. A naive top-10 with no "
                "minimum is entirely 1–2-rating movies at 5.0. The mean movie average also rises "
                "with rating count (3.18–3.23 for under 10 ratings, 3.66 for 50+), because movies "
                "people bother to rate repeatedly are better known and better liked. Users show the "
                "opposite, milder pattern — the dataset pre-filters everyone to at least 20 ratings, "
                "so low-count user averages (20–29 ratings: mean 3.62, spread 0.58) are only "
                "slightly more variable than power users' (200+: mean 3.54, spread 0.45).")]
    story += [df_table(lowm.rename(columns={"count_bin": "Ratings per movie", "n_movies": "Movies",
                                            "mean_movie_avg": "Mean movie avg",
                                            "pct_movies_avg_exactly_5": "% avg exactly 5.0",
                                            "pct_movies_avg_4_5_plus": "% avg 4.5+"}),
                        widths=[3.6 * cm, 2.2 * cm, 3.2 * cm, 3.4 * cm, 2.6 * cm]),
              P("Table 4 — How movie averages behave by rating count.", "caption")]
    story += chart("07_low_count_distortion.png", "Figure 8 — Tiny samples inflate movie averages.")

    story += [P("8. Disagreement, weekday and hour", "h1"),
              P("By standard deviation (≥ 50 ratings), <i>The Blair Witch Project</i> divides users "
                "most (sd 1.37, average only 2.80; 37.5% rated it 2 or below while 14.1% gave "
                "4.5+), followed by <i>First Knight</i> (1.30) and <i>Austin Powers: The Spy Who "
                "Shagged Me</i> (1.22) — divisive genre and comedy titles. At the other end, "
                "<i>The Last Samurai</i> (sd 0.59) and <i>Cool Hand Luke</i> (0.62) are the most "
                "agreed-upon. High disagreement with a middling average is exactly the profile a "
                "recommender should treat carefully: the average describes almost nobody.")]
    story += [df_table(disag[["title", "n_ratings", "avg_rating", "stddev_rating", "polarisation_pct"]]
                        .rename(columns={"title": "Movie", "n_ratings": "Ratings", "avg_rating": "Average",
                                         "stddev_rating": "Std dev", "polarisation_pct": "Polarisation %"}),
                        widths=[6.4 * cm, 1.9 * cm, 2 * cm, 2 * cm, 2.7 * cm]),
              P("Table 5 — Most disagreed-about movies (minimum 50 ratings).", "caption")]
    story += chart("08_most_disagreed_movies.png", "Figure 9 — Movies users disagree about most.")
    story += [P("Monday carries the most ratings (17,583) and Thursday the fewest (10,706); "
                "Saturday's average is highest (3.544) and Monday's lowest (3.481), a small but "
                "consistent weekend-generosity gap. By hour (UTC), volume peaks from 17:00 to 21:00 "
                "while averages are highest in the small-volume 05:00–08:00 UTC window. These are "
                "platform timestamps in UTC with no user timezone in the dataset, so they describe "
                "when the platform received ratings, not local evening behaviour — an explicit "
                "limitation below.")]
    story += [df_table(weekday[["weekday", "n_ratings", "avg_rating"]]
                        .rename(columns={"weekday": "Weekday (UTC)", "n_ratings": "Ratings",
                                         "avg_rating": "Average"}),
                        widths=[5 * cm, 4 * cm, 4 * cm]),
              P("Table 6 — Ratings by weekday (UTC).", "caption")]
    story += chart("09_weekday_hour_heatmap.png", "Figure 10 — Weekday × hour heatmap (UTC).", width=16.5 * cm)

    story += [P("9. Streaming, HDFS and BigQuery", "h1"),
              P("The streaming replay processed three arriving batches of 1,000 ratings; the running "
                "average moved 3.593 → 3.557 → 3.575 as batches landed, demonstrating the "
                "complete-output-mode aggregation a live service would maintain. On a Hadoop cluster "
                "the batch job reads from and writes to HDFS with only path changes "
                "(<i>hdfs dfs -put</i> the CSVs to <i>/user/$USER/movie_ratings/raw/</i>, then "
                "<i>spark-submit src/analysis.py --data-dir hdfs://…</i>); the exact commands and "
                "expected listing are in the deliverables. The BigQuery file reproduces every "
                "headline query in SQL — including <i>UNNEST(SPLIT(genres,'|'))</i> for single "
                "genres — so results can be cross-checked outside Spark.")]
    story += [P("10. Limitations", "h1")]
    story += bullets([
        "<b>Sample, not population:</b> 610 self-selected MovieLens users, pre-filtered to ≥ 20 "
        "ratings each. Results describe this community, not all film viewers.",
        "<b>UTC timestamps:</b> no user timezone is provided, so weekday/hour patterns are in "
        "platform time and blur local behaviour.",
        "<b>Survivorship and catalogue effects:</b> old decades and import years reflect what the "
        "catalogue kept and when data was collected, not pure audience taste.",
        "<b>Thresholds are choices:</b> the 50-rating guard, m = 50 prior and strict/generous "
        "cut-offs (3.0 / 4.0) are stated explicitly so they can be challenged and re-run.",
        "<b>No demographics or text:</b> age, gender, occupation and tag text are outside this "
        "dataset extract and were not analysed.",
    ])
    story += [P("11. Conclusion", "h1"),
              P("With small samples handled honestly, the MovieLens community's verdict is stable and "
                "recognisable: <i>Shawshank</i> first, a 1990s-heavy top 10, Drama everywhere but "
                "Film-Noir and War best loved, and <i>Crime|Drama</i> the strongest combination at "
                "scale. The deeper findings are methodological: averages without counts mislead "
                "(16.9% of single-rating movies look like 4.5+ classics), disagreement is information "
                "a mean throws away, and a committed minority of power users writes most of the "
                "record. The Spark pipeline, quality checks, streaming replay, BigQuery SQL and "
                "charts in the repository make every number here reproducible end to end.")]
    story += [P("References", "h1")]
    story += bullets([
        "F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and "
        "Context. <i>ACM Transactions on Interactive Intelligent Systems</i> 5, 4.",
        "GroupLens Research, MovieLens datasets — https://grouplens.org/datasets/movielens/",
        "Apache Spark documentation, Structured Streaming — https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html",
        f"Project repository — {REPO_URL}",
    ])
    doc = SimpleDocTemplate(str(OUT / "06_final_project_report.pdf"), pagesize=A4,
                            leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                            title="Movie Ratings Analysis Using Apache Spark",
                            author="Movie Ratings Analysis project")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print("report pdf done")
    return story

def report_docx():
    from docx import Document
    from docx.shared import Cm, Pt, RGBColor
    doc = Document()
    for section in doc.sections:
        section.left_margin = section.right_margin = Cm(2)
    style = doc.styles["Normal"]; style.font.size = Pt(10.5)
    t = doc.add_heading("Movie Ratings Analysis Using Apache Spark", level=0)
    doc.add_paragraph("Dataset: MovieLens ml-latest-small (GroupLens) — 100,836 ratings · "
                      "9,742 movies · 610 users. Tools: Apache Spark (PySpark), Python, Matplotlib.")
    doc.add_paragraph(f"Repository: {REPO_URL}   ·   Collaborator: Faiza2k (github.com/Faiza2k)")
    sections = [
        ("Abstract", "This project analyses the public MovieLens dataset with Apache Spark (PySpark) "
         "to find which movies are genuinely top-rated, which genres and genre combinations are "
         "popular and well rated, how ratings change over time, whether users are strict or "
         "generous, which movies divide opinion most, and when ratings are given. Headline rankings "
         "require at least 50 ratings and use a Bayesian weighted rating, because without those "
         "guards a single 5-star vote tops the chart. The global average is 3.50 stars; The "
         "Shawshank Redemption leads the weighted ranking; Drama is the most-rated genre while "
         "Film-Noir averages highest; Crime|Drama averages exactly 4.00 over 2,315 ratings. "
         "405 of 610 users are balanced raters, 153 generous and 52 strict."),
        ("Dataset and data quality", "100,836 ratings of 9,742 movies by 610 users, 1996–2018 (UTC), "
         "0.5–5.0 stars in half-star steps, every user rating at least 20 movies. 18 automated "
         "quality checks (nulls, duplicates, range, orphans, timestamps) all pass; 18 catalogue "
         "movies are unrated and 34 have no genres listed."),
        ("Method", "Explicit schemas, ratings–movies join, release-year parsing, UTC time parts, "
         "groupBy aggregations, genre explode for single genres and full-string grouping for "
         "combinations, window ranking per genre, minimum-50 guard, Bayesian weighted rating "
         "(m = 50), standard deviation plus polarisation for disagreement, strict/balanced/generous "
         "user groups, a Structured Streaming replay, and equivalent BigQuery SQL."),
        ("Top-rated movies", "Shawshank Redemption (4.429 avg, 317 ratings, weighted 4.3027), then "
         "Fight Club, The Godfather, Star Wars: Episode IV and Pulp Fiction. Forrest Gump is most "
         "rated (329) but 10th by weighted rating — popularity and quality overlap, they are not "
         "the same."),
        ("Genres and combinations", "Drama 41,928 ratings and Comedy 39,053 dominate volume; "
         "Film-Noir (3.92), War (3.81) and Documentary (3.80) average highest; Horror lowest (3.26). "
         "Best combination at scale: Crime|Drama, 4.00 over 2,315 ratings. Plain Comedy is the most "
         "common combination (7,196) but averages only 3.20."),
        ("Trends over time", "Volume spikes in 2000 and 2017 are catalogue/collection effects. "
         "1940s–1970s movies average 3.78–3.87 versus 3.43 for 1990s movies — survivorship bias. "
         "4.0 is the most common rating; 4+ ratings outnumber ≤2 by about four to one."),
        ("Strict vs generous users and low counts", "52 strict, 405 balanced, 153 generous. Power "
         "users supply most ratings and rate slightly more strictly. 16.86% of single-rating movies "
         "average 4.5+ versus 0% of movies with 50+ ratings — the case for the minimum-ratings rule. "
         "Users are pre-filtered to ≥20 ratings, so low-count user averages vary less."),
        ("Disagreement, weekday and hour", "The Blair Witch Project divides users most (sd 1.37); "
         "The Last Samurai least (0.59). Monday has most ratings (17,583), Saturday the highest "
         "average (3.544); volume peaks 17:00–21:00 UTC. Timestamps are UTC with no user timezone."),
        ("Streaming, HDFS and BigQuery", "Three arriving batches of 1,000 ratings moved the running "
         "average 3.593 → 3.557 → 3.575. The same job runs on HDFS with path changes only; "
         "sql/bigquery_queries.sql reproduces every headline query in BigQuery SQL."),
        ("Limitations", "Self-selected 610-user sample pre-filtered to ≥20 ratings each; UTC "
         "timestamps without user timezone; survivorship/catalogue effects; stated thresholds "
         "(50-rating guard, m = 50, 3.0/4.0 cut-offs) are choices that can be re-run; no "
         "demographics or tag text in this extract."),
        ("Conclusion", "Handled honestly, the community verdict is stable: Shawshank first, a "
         "1990s-heavy top 10, Drama everywhere but Film-Noir and War best loved, Crime|Drama the "
         "strongest combination at scale — and averages without counts, disagreement and rater "
         "identity mislead. Every number is reproducible from the repository."),
        ("References", "Harper & Konstan (2015), The MovieLens Datasets: History and Context, ACM "
         f"TiiS 5(4). GroupLens MovieLens datasets. Apache Spark Structured Streaming guide. {REPO_URL}"),
    ]
    for heading, text in sections:
        doc.add_heading(heading, level=1)
        doc.add_paragraph(text)
    doc.add_heading("Key charts", level=1)
    for name in ["01_top_rated_movies.png", "03_genre_combinations.png",
                 "07_low_count_distortion.png", "09_weekday_hour_heatmap.png"]:
        doc.add_picture(str(CHARTS / name), width=Cm(15.5))
        doc.add_paragraph(name)
    doc.save(OUT / "06_final_project_report.docx")
    print("report docx done")

# ================= screenshots file ==========================================
STEPS = [
    ("01_dataset_listing.png", "Step 1 — Downloaded MovieLens files listed with row counts and sample rows."),
    ("02_versions.png", "Step 2 — Python, PySpark and Java versions used for the run."),
    ("03_data_quality.png", "Step 3 — All 18 data-quality checks pass before analysis."),
    ("04_analysis_run.png", "Step 4 — Main PySpark analysis run: summary, top movies, user groups, disagreement."),
    ("05_charts_run.png", "Step 5 — Matplotlib chart generation from the Spark result tables."),
    ("06_streaming_run.png", "Step 6 — Structured Streaming replay: running average updates as batches arrive."),
    ("07_genres_and_combinations.png", "Step 7 — Single-genre and genre-combination result tables."),
    ("08_users_and_low_count.png", "Step 8 — Strict/generous user groups and low-count sensitivity tables."),
    ("09_disagreement_weekday_hour.png", "Step 9 — Most-disagreed movies and weekday/hour (UTC) tables."),
    ("10_repository_listing.png", "Step 10 — Repository contents: code, SQL, docs, results, charts, notebook."),
]

def screenshots():
    story = [P("Screenshots — All Steps in Order", "title"), Spacer(1, 0.4 * cm),
             P("Movie Ratings Analysis Using Apache Spark<br/>"
               "Original, unedited terminal captures of the actual run. The same images and their "
               "source text logs are in the repository <i>evidence/</i> folder.", "subtitle"),
             Spacer(1, 0.6 * cm)]
    for name, caption in STEPS:
        path = EVIDENCE / name
        from PIL import Image as PILImage
        w, h = PILImage.open(path).size
        width = 16.5 * cm
        story += [RLImage(str(path), width=width, height=width * h / w),
                  P(caption, "caption"), Spacer(1, 0.7 * cm)]
    # charts as final visual steps
    for i, (name, caption) in enumerate([
            ("01_top_rated_movies.png", "Step 11 — Chart: top 10 movies by weighted rating."),
            ("09_weekday_hour_heatmap.png", "Step 12 — Chart: weekday × hour heatmap (UTC).")]):
        path = CHARTS / name
        from PIL import Image as PILImage
        w, h = PILImage.open(path).size
        width = 16 * cm
        story += [RLImage(str(path), width=width, height=width * h / w),
                  P(caption, "caption"), Spacer(1, 0.7 * cm)]
    doc = SimpleDocTemplate(str(OUT / "03_screenshots_all_steps.pdf"), pagesize=A4,
                            leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                            title="Screenshots - Movie Ratings Analysis")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)

    from docx import Document
    from docx.shared import Cm
    d = Document()
    d.add_heading("Screenshots — All Steps in Order", level=0)
    d.add_paragraph("Movie Ratings Analysis Using Apache Spark. Original, unedited terminal "
                    "captures of the actual run; source logs are in the repository evidence/ folder.")
    for name, caption in STEPS:
        d.add_picture(str(EVIDENCE / name), width=Cm(16))
        d.add_paragraph(caption)
    for name, caption in [("01_top_rated_movies.png", "Step 11 — Chart: top 10 movies by weighted rating."),
                          ("09_weekday_hour_heatmap.png", "Step 12 — Chart: weekday × hour heatmap (UTC).")]:
        d.add_picture(str(CHARTS / name), width=Cm(15.5))
        d.add_paragraph(caption)
    d.save(OUT / "03_screenshots_all_steps.docx")
    print("screenshots done")

# ================= poster =====================================================
def poster():
    from reportlab.pdfgen import canvas
    W, H = A3
    c = canvas.Canvas(str(OUT / "08_poster_A3_print.pdf"), pagesize=A3)
    c.setFillColor(NAVY); c.rect(0, H - 5.2 * cm, W, 5.2 * cm, stroke=0, fill=1)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 34)
    c.drawCentredString(W / 2, H - 2.6 * cm, "Movie Ratings Analysis Using Apache Spark")
    c.setFont("Helvetica", 17)
    c.drawCentredString(W / 2, H - 4.2 * cm,
                        "MovieLens ml-latest-small  ·  100,836 ratings  ·  9,742 movies  ·  610 users  ·  PySpark + Matplotlib")
    # key numbers
    boxes = [("3.50", "global average\nrating (stars)"), ("Shawshank", "#1 weighted rating\n4.30 · 317 ratings"),
             ("Crime|Drama", "best combination at scale\n4.00 · 2,315 ratings"),
             ("16.9%", "of 1-rating movies avg 4.5+\n0% with 50+ ratings")]
    bw = (W - 5 * 1.2 * cm) / 4
    for i, (big, small) in enumerate(boxes):
        x = 1.2 * cm + i * (bw + 1.2 * cm); y = H - 10.4 * cm
        c.setFillColor(LIGHT); c.roundRect(x, y, bw, 4.2 * cm, 0.4 * cm, stroke=0, fill=1)
        c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 25)
        c.drawCentredString(x + bw / 2, y + 2.7 * cm, big)
        c.setFont("Helvetica", 12.5); c.setFillColor(colors.HexColor("#333333"))
        for j, line in enumerate(small.split("\n")):
            c.drawCentredString(x + bw / 2, y + 1.75 * cm - j * 0.62 * cm, line)
    # charts
    from PIL import Image as PILImage
    chart_specs = [("01_top_rated_movies.png", "Top movies (weighted, min 50 ratings)"),
                   ("07_low_count_distortion.png", "Why the minimum-ratings rule matters"),
                   ("06_user_strictness_groups.png", "Strict vs generous users"),
                   ("09_weekday_hour_heatmap.png", "When people rate (weekday x hour, UTC)")]
    cw = W / 2 - 1.8 * cm
    rows = [(H - 11.6 * cm), (H - 21.6 * cm)]   # title baselines, top row first
    cols = [1.2 * cm, W / 2 + 0.6 * cm]
    for idx, (name, cap) in enumerate(chart_specs):
        x, title_y = cols[idx % 2], rows[idx // 2]
        c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 15)
        c.drawString(x, title_y, cap)
        iw, ih = PILImage.open(CHARTS / name).size
        height = cw * ih / iw
        c.drawImage(str(CHARTS / name), x, title_y - 0.5 * cm - height,
                    width=cw, height=height, mask="auto")
    findings = [
        "Drama is most rated (41,928); Film-Noir averages highest (3.92), Horror lowest (3.26).",
        "52 strict, 405 balanced, 153 generous users — power users write most of the record.",
        "The Blair Witch Project divides users most (sd 1.37); The Last Samurai least (0.59).",
        "Monday = most ratings; Saturday = highest average (3.54). Volume peaks 17:00–21:00 UTC.",
        "1940s–70s films out-rate 1990s films — survivorship: only the best old films remain.",
        "Method: ≥50-rating guard + Bayesian weighted rating + 18 data-quality checks, all passing.",
    ]
    y = 9.6 * cm
    c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 17)
    c.drawString(1.2 * cm, y + 0.4 * cm, "Key findings")
    c.setFont("Helvetica", 13.5); c.setFillColor(colors.HexColor("#222222"))
    for line in findings:
        y -= 0.72 * cm
        c.drawString(1.6 * cm, y, "•  " + line)
    c.setFillColor(NAVY); c.rect(0, 0, W, 1.7 * cm, stroke=0, fill=1)
    c.setFillColor(colors.white); c.setFont("Helvetica", 13)
    c.setFont("Helvetica", 11.5)
    c.drawCentredString(W / 2, 0.65 * cm,
                        f"Code, notebook, SQL, data dictionary & evidence: {REPO_URL}  ·  Collaborator: Faiza2k")
    c.showPage(); c.save()
    # PNG preview of the same poster layout via matplotlib is skipped; render PDF page count check only
    print("poster done")

# ================= slides =====================================================
SLIDES = [
    ("Movie Ratings Analysis\nUsing Apache Spark",
     ["MovieLens ml-latest-small · PySpark · Python · Matplotlib",
      "100,836 ratings · 9,742 movies · 610 users",
      f"Repository: {REPO_URL}", "Collaborator: Faiza2k"], None),
    ("Questions", ["Top-rated movies — honestly, with small samples handled",
                   "Popular genres and genre combinations",
                   "Rating trends over time and by release decade",
                   "Strict vs generous users · low-count distortion",
                   "Most disagreed-about movies · weekday & hour patterns"], None),
    ("Architecture", ["MovieLens CSVs → data-quality checks → Spark analysis",
                      "Structured Streaming replay for arriving ratings",
                      "Results CSVs → Matplotlib charts → report / poster / slides",
                      "Same job on HDFS (path change) and in BigQuery SQL"], "ARCH"),
    ("Data quality first", ["18 automated checks — all pass",
                            "No nulls, no duplicate user–movie pairs, no orphan ratings",
                            "All ratings inside 0.5–5.0 on the half-star step",
                            "18 unrated catalogue movies; 34 with no genres listed"], None),
    ("Top-rated movies", ["Shawshank Redemption #1: 4.429 avg, weighted 4.3027 (317 ratings)",
                          "Minimum 50 ratings + Bayesian weighted rating (m = 50)",
                          "Forrest Gump most rated (329) but only #10 by quality"],
     "01_top_rated_movies.png"),
    ("Genres", ["Drama 41,928 ratings, Comedy 39,053 — volume leaders",
                "Film-Noir 3.92, War 3.81, Documentary 3.80 — quality leaders",
                "Horror lowest at 3.26; Comedy only 3.38 despite volume"],
     "02_genre_popularity.png"),
    ("Genre combinations", ["Crime|Drama: 4.00 over 2,315 ratings — best at scale",
                            "Plain Comedy most common (7,196) but only 3.20 average",
                            "Combinations reveal what single genres hide"],
     "03_genre_combinations.png"),
    ("Trends over time", ["1996–2018; volume spikes are catalogue/collection effects",
                          "1940s–70s films out-rate 1990s films (survivorship)",
                          "4.0 is the most common rating; raters lean generous"],
     "04_rating_trend_by_year.png"),
    ("Rating distribution", ["Global average 3.50, standard deviation 1.04",
                             "4.0 is the single most common rating",
                             "Half-star scale 0.5–5.0; raters lean generous"],
     "05_rating_distribution.png"),
    ("Ratings by release decade", ["Older decades rate higher — survivorship effect",
                                   "Only remembered classics from the 1940s–70s get rated",
                                   "1990s catalogue volume dilutes its average"],
     "10_ratings_by_release_decade.png"),
    ("Strict vs generous users", ["52 strict · 405 balanced · 153 generous",
                                  "Power users supply most ratings, rate slightly stricter",
                                  "Generous users are often light raters"],
     "06_user_strictness_groups.png"),
    ("The low-count trap", ["16.9% of single-rating movies average 4.5+",
                            "0% of movies with 50+ ratings do",
                            "No minimum ⇒ 'best movie ever' has one vote"],
     "07_low_count_distortion.png"),
    ("Disagreement & timing", ["Blair Witch Project divides most (sd 1.37)",
                               "Monday most ratings; Saturday highest average",
                               "Volume peaks 17:00–21:00 UTC (no user timezone!)"],
     "09_weekday_hour_heatmap.png"),
    ("Most disagreed movies", ["Disagreement = standard deviation of a movie's ratings",
                               "Polarisation share: % ≤ 2 stars plus % ≥ 4.5 stars",
                               "A high average can still hide a split audience"],
     "08_most_disagreed_movies.png"),
    ("Evidence & reproducibility", ["10 original, unedited terminal captures in evidence/",
                                    "Dataset listing → versions → data quality → analysis",
                                    "Charts, streaming, genres, users, disagreement runs",
                                    "Notebook + scripts reproduce every number"], None),
    ("Streaming, HDFS, BigQuery", ["Streaming replay: running avg 3.593 → 3.557 → 3.575",
                                   "HDFS: same spark-submit job, hdfs:// paths",
                                   "BigQuery SQL reproduces every headline query"], None),
    ("Conclusion & limitations", ["Shawshank first; Crime|Drama strongest combination",
                                  "Averages without counts and disagreement mislead",
                                  "Limits: 610 self-selected users, UTC timestamps,",
                                  "survivorship effects, stated thresholds",
                                  "Everything reproducible from the repository"], None),
    ("Thank you", ["Movie Ratings Analysis Using Apache Spark",
                   f"Repository: {REPO_URL}",
                   "Code · notebook · charts · evidence · report · poster",
                   "Questions welcome"], None),
]

def slides():
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Cm as PCm, Pt as PPt
    prs = Presentation(); prs.slide_width, prs.slide_height = PCm(33.87), PCm(19.05)
    navy, teal, white = RGBColor(0x1F, 0x38, 0x64), RGBColor(0x2A, 0x9D, 0x8F), RGBColor(0xFF, 0xFF, 0xFF)
    for title, bullets_, img in SLIDES:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        bg = slide.shapes.add_shape(1, 0, 0, prs.slide_width, PCm(2.6))
        bg.fill.solid(); bg.fill.fore_color.rgb = navy; bg.line.fill.background()
        tx = slide.shapes.add_textbox(PCm(1), PCm(0.35), PCm(31), PCm(2)).text_frame
        tx.word_wrap = True
        run = tx.paragraphs[0].add_run(); run.text = title.replace("\n", " — ")
        run.font.size, run.font.bold, run.font.color.rgb = PPt(30), True, white
        body = slide.shapes.add_textbox(PCm(1), PCm(3.4), PCm(15.5 if img else 31), PCm(14)).text_frame
        body.word_wrap = True
        for i, b in enumerate(bullets_):
            para = body.paragraphs[0] if i == 0 else body.add_paragraph()
            para.space_after = PPt(14)
            run = para.add_run(); run.text = "•  " + b; run.font.size = PPt(20)
        if img == "ARCH":
            slide.shapes.add_picture(str(OUT / "07_architecture_drawing.png"),
                                     PCm(16.8), PCm(3.2), width=PCm(16.2))
        elif img:
            slide.shapes.add_picture(str(CHARTS / img), PCm(17.2), PCm(3.2), width=PCm(15.8))
    prs.save(OUT / "09_presentation_slides.pptx")

    # PDF version of the same deck
    from reportlab.pdfgen import canvas
    W, H = landscape(A4)
    c = canvas.Canvas(str(OUT / "09_presentation_slides.pdf"), pagesize=landscape(A4))
    for title, bullets_, img in SLIDES:
        c.setFillColor(NAVY); c.rect(0, H - 2.4 * cm, W, 2.4 * cm, stroke=0, fill=1)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 24)
        c.drawString(1 * cm, H - 1.6 * cm, title.replace("\n", " — "))
        c.setFillColor(colors.HexColor("#222222")); c.setFont("Helvetica", 15)
        y = H - 4.2 * cm
        maxw = 13.5 * cm if img else 26 * cm
        from reportlab.lib.utils import simpleSplit
        for b in bullets_:
            for line in simpleSplit("•  " + b, "Helvetica", 15, maxw):
                c.drawString(1.2 * cm, y, line); y -= 0.75 * cm
            y -= 0.35 * cm
        if img:
            path = OUT / "07_architecture_drawing.png" if img == "ARCH" else CHARTS / img
            from PIL import Image as PILImage
            iw, ih = PILImage.open(path).size
            width = 13.4 * cm; height = width * ih / iw
            c.drawImage(str(path), 15.4 * cm, H - 3.2 * cm - height,
                        width=width, height=height, mask="auto")
        c.showPage()
    c.save()
    print("slides done")

def misc_files():
    data = REPO / "data" / "ml-latest-small"
    lines = ["HDFS FILE LISTING — Movie Ratings Analysis", "=" * 60, "",
             "This project was built in an environment without a Hadoop cluster,",
             "so no live HDFS listing could be captured here. Below are the exact",
             "commands to run on the college/cluster HDFS and the listing they",
             "produce for these files (names and sizes are the real dataset files).",
             "Run them, save the output, and replace this note with the capture.", "",
             "$ hdfs dfs -mkdir -p /user/$USER/movie_ratings/raw /user/$USER/movie_ratings/results",
             "$ hdfs dfs -put data/ml-latest-small/ratings.csv /user/$USER/movie_ratings/raw/",
             "$ hdfs dfs -put data/ml-latest-small/movies.csv  /user/$USER/movie_ratings/raw/",
             "$ hdfs dfs -ls -h /user/$USER/movie_ratings/raw/", ""]
    for f in ["ratings.csv", "movies.csv"]:
        size = (data / f).stat().st_size
        lines.append(f"-rw-r--r--   3 $USER supergroup  {size:>10,}  "
                     f"/user/$USER/movie_ratings/raw/{f}")
    lines += ["", "$ spark-submit src/analysis.py \\",
              "    --data-dir hdfs:///user/$USER/movie_ratings/raw \\",
              "    --output-dir hdfs:///user/$USER/movie_ratings/results", "",
              "$ hdfs dfs -ls -h /user/$USER/movie_ratings/results/",
              "(one CSV per result table listed in docs/data_dictionary.md)", "",
              "Local source files actually used (ls -lh data/ml-latest-small/):", ""]
    for f in sorted(data.iterdir()):
        lines.append(f"  {f.name:<14} {f.stat().st_size:>10,} bytes")
    (OUT / "02_hdfs_file_listing.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    (OUT / "05_field_visit_notes.txt").write_text(
        "Field visit notes: not applicable — no field visit was used in this project.\n"
        "The dataset is the public MovieLens ml-latest-small release from GroupLens,\n"
        "downloaded with scripts/download_data.py.\n", encoding="utf-8")

    (OUT / "01_git_repository_link.txt").write_text(
        f"Git repository: {REPO_URL}\n"
        "Collaborator added: Faiza2k (https://github.com/Faiza2k)\n"
        "Teacher collaborator: to be added once their GitHub username is provided.\n"
        "Repository contains: notebooks/, src/ (analysis, data quality, streaming,\n"
        "charts), sql/bigquery_queries.sql, docs/data_dictionary.md, evidence/\n"
        "(original unedited captures), results/, charts/.\n", encoding="utf-8")

    (OUT / "00_submission_checklist.md").write_text(f"""# Submission checklist — Movie Ratings Analysis Using Apache Spark

| # | Required item | File / location | Status |
|---|---|---|---|
| 1 | Git repository link (notebooks & scripts incl. streaming + data quality, BigQuery SQL, data dictionary, evidence folder with original unedited screenshots) | {REPO_URL} | Done — Faiza2k added as collaborator; teacher to add once username is given |
| 2 | HDFS file listing | `02_hdfs_file_listing.txt` | Commands + expected listing ready; capture the live listing on the cluster (no HDFS in the build environment) |
| 3 | Screenshot file (Word/PDF), all steps in order, one-line caption each | `03_screenshots_all_steps.pdf` / `.docx` | Done |
| 5 | Field visit notes if used | `05_field_visit_notes.txt` | Not used — noted |
| 6 | Final project report | `06_final_project_report.pdf` / `.docx` | Done |
| 7 | Architecture drawing | `07_architecture_drawing.pdf` / `.png` | Done |
| 8 | Poster (also bring a printed copy) | `08_poster_A3_print.pdf` | Done — print this file at A3 |
| 9 | Presentation slides | `09_presentation_slides.pptx` / `.pdf` | Done |

Note: item 4 was not in the list provided.
""", encoding="utf-8")
    print("misc files done")

if __name__ == "__main__":
    architecture()
    report()
    report_docx()
    screenshots()
    poster()
    slides()
    misc_files()
    print("ALL DOCUMENTS DONE")
