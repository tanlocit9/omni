import gzip
import pathlib
import shutil
import tempfile
import urllib.request

import duckdb

with duckdb.connect() as db, tempfile.TemporaryDirectory() as scratch:
    version = db.execute("SELECT version()").fetchone()[0]
    platform = db.execute("PRAGMA platform").fetchone()[0]
    url = (
        f"https://extensions.duckdb.org/{version}/{platform}/httpfs.duckdb_extension.gz"
    )
    extension = pathlib.Path(scratch) / "httpfs.duckdb_extension"
    request = urllib.request.Request(
        url, headers={"User-Agent": "Omni-Query-Image-Build/1.0"}
    )
    with (
        urllib.request.urlopen(request, timeout=30) as response,
        gzip.GzipFile(fileobj=response) as data,
        extension.open("wb") as output,
    ):
        shutil.copyfileobj(data, output)
    db.execute("SET autoinstall_known_extensions=false")
    db.install_extension(str(extension))
    db.load_extension("httpfs")  # DuckDB validates the official extension signature.
