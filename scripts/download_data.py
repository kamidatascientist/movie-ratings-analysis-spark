"""Download the public MovieLens ml-latest-small dataset from GroupLens."""
import urllib.request
import zipfile
from pathlib import Path

URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
DEST = Path(__file__).resolve().parent.parent / "data"


def main():
    DEST.mkdir(exist_ok=True)
    zip_path = DEST / "ml-latest-small.zip"
    print(f"Downloading {URL}")
    urllib.request.urlretrieve(URL, zip_path)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(DEST)
    print(f"Extracted to {DEST / 'ml-latest-small'}")
    for f in sorted((DEST / "ml-latest-small").iterdir()):
        print(f"  {f.name}: {f.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
