"""Download public dataset archives and record provenance; refuse HTML login pages."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from urllib.request import urlopen
from zipfile import is_zipfile, ZipFile


SOURCES = {
    "ddos_sdn": {
        "url": "https://www.kaggle.com/api/v1/datasets/download/aikenkazin/ddos-sdn-dataset",
        "member": "dataset_sdn.csv",
        "destination": "data/raw/ddos_sdn/dataset_sdn.csv",
    },
    "ddos_sdn_tree_multiclass": {
        "url": "https://data.mendeley.com/public-files/datasets/8rngxmn7dz/files/10a05f1c-1722-42ea-a269-db57f3ffa6db/file_downloaded",
        "member": "DDoS_sdn_tree_multiclass.csv",
        "destination": "data/raw/ddos_sdn_tree_multiclass/DDoS_sdn_tree_multiclass.csv"
    }
}


def download(name, root):
    source = SOURCES[name]
    destination = Path(root) / source["destination"]
    if destination.exists():
        raise ValueError(f"Already exists: {destination}; move it first to download a fresh copy")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile() as archive:
        with urlopen(source["url"], timeout=60) as response:
            if "accounts.google.com" in response.url or "text/html" in response.headers.get("Content-Type", ""):
                raise ValueError("Source returned a login/error page, not a dataset")
            shutil.copyfileobj(response, archive)
        archive.seek(0)
        if not is_zipfile(archive):
            raise ValueError("Source did not return a valid ZIP archive")
        archive.seek(0)
        with ZipFile(archive) as bundle:
            # Select one named member; never extract arbitrary archive paths.
            content = bundle.read(source["member"])
    if content.lstrip().lower().startswith((b"<!doctype html", b"<html")):
        raise ValueError("Archive member is HTML, not CSV")
    destination.write_bytes(content)
    destination.with_suffix(".source.json").write_text(json.dumps({
        **source, "downloaded_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content),
    }, indent=2) + "\n")
    print(f"Downloaded {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=SOURCES)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        download(args.dataset, args.root)
    except Exception as exc:
        parser.exit(1, f"Download failed: {exc}\n")
