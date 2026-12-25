"""Download the public source into ignored local storage only on explicit request."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
EXPECTED = "bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980"
BOOK = Path(__file__).resolve().parent / "data/online_retail_II.xlsx"


def fetch(destination):
    if destination.exists():
        content = destination.read_bytes()
    else:
        with urlopen(URL, timeout=120) as response:
            archive = BytesIO(response.read())
        with ZipFile(archive) as source:
            content = source.read("online_retail_II.xlsx")
    if sha256(content).hexdigest() != EXPECTED:
        raise ValueError("Workbook differs from the original study. Check the source before proceeding.")
    if not destination.exists():
        destination.parent.mkdir(exist_ok=True, parents=True)
        with destination.open("xb") as stream:
            stream.write(content)
    print("Verified Online Retail II workbook.")


if __name__ == "__main__":
    fetch(BOOK)
