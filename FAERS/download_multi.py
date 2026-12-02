# coding: utf-8
"""Download and extract multiple FAERS ASCII quarters into per-quarter folders.

Usage:
    python download_multi.py 2021Q1 2026Q3 [--workers 3] [--keep-zip]

Each quarter goes to  raw/<YYYYQn>/  with DEMO/DRUG/REAC/OUTC/THER/RPSR/INDI txt.
Existing complete quarters are skipped, so the script is resumable.
"""
import argparse
import os
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
URL_FILE = os.path.join(BASE_DIR, "FAERS-data-toolkit", "FaersFilesWebUrls.txt")
SRC_DIR = os.path.join(BASE_DIR, "FAERSsrc")
RAW_DIR = os.path.join(BASE_DIR, "raw")
TABLES = ("DEMO", "DRUG", "REAC", "OUTC", "THER", "RPSR", "INDI")


def quarter_tag(q):
    """2021Q1 -> 21Q1"""
    q = q.upper().replace(" ", "")
    year = q[:4]
    return year[2:] + q[4:]


def load_urls(path):
    urls = {}
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or ":" not in line:
                continue
            key, url = line.split(":", 1)
            urls[key.strip().lower()] = url.strip()
    return urls


def url_for(urls, q):
    key = "ascii_" + q.lower()
    if key not in urls:
        raise SystemExit("No URL for %s" % q)
    return urls[key]


def quarter_dir(q):
    return os.path.join(RAW_DIR, q.upper())


def is_complete(q):
    d = quarter_dir(q)
    if not os.path.isdir(d):
        return False
    tag = quarter_tag(q)
    for t in TABLES:
        p = os.path.join(d, "%s%s.txt" % (t, tag))
        if not os.path.isfile(p) or os.path.getsize(p) < 1024:
            return False
    return True


def download(url, out_path):
    cmd = ["curl.exe", "-L", "-f", "-s", "-S", "--retry", "4",
           "--retry-delay", "3", "--connect-timeout", "60",
           "--max-time", "2400", "-o", out_path, url]
    print("  GET %s" % url, flush=True)
    subprocess.check_call(cmd)
    size = os.path.getsize(out_path)
    if size < 1024:
        raise RuntimeError("too small: %d bytes" % size)
    with open(out_path, "rb") as fh:
        if fh.read(2) != b"PK":
            raise RuntimeError("not a zip")
    return size


def extract(zip_path, q):
    d = quarter_dir(q)
    os.makedirs(d, exist_ok=True)
    tag = quarter_tag(q)
    found = {}
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            base = os.path.basename(info.filename)
            if not base.lower().endswith(".txt"):
                continue
            upper = base.upper()
            table = None
            for t in TABLES:
                if upper.startswith(t):
                    table = t
                    break
            if table is None:
                continue
            target = os.path.join(d, "%s%s.txt" % (table, tag))
            with zf.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            found[table] = os.path.getsize(target)
    missing = [t for t in TABLES if t not in found]
    if missing:
        raise RuntimeError("%s missing tables %s" % (q, missing))
    return found


def process(q, urls, keep_zip):
    if is_complete(q):
        print("[skip] %s already complete" % q, flush=True)
        return q, "skip"
    url = url_for(urls, q)
    os.makedirs(SRC_DIR, exist_ok=True)
    zip_path = os.path.join(SRC_DIR, "faers_ascii_%s.zip" % q.lower())
    if not os.path.isfile(zip_path) or os.path.getsize(zip_path) < 1024:
        mb = download(url, zip_path) / 1024 / 1024
        print("[dl]   %s %.1f MB" % (q, mb), flush=True)
    found = extract(zip_path, q)
    print("[ok]   %s %s" % (q, {k: round(v / 1024 / 1024, 1) for k, v in found.items()}), flush=True)
    if not keep_zip:
        os.remove(zip_path)
    return q, "done"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("start", help="e.g. 2021Q1")
    ap.add_argument("end", help="e.g. 2026Q3")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--keep-zip", action="store_true")
    args = ap.parse_args()

    y0, q0 = int(args.start[:4]), int(args.start[-1])
    y1, q1 = int(args.end[:4]), int(args.end[-1])
    quarters = []
    y, qn = y0, q0
    while (y, qn) <= (y1, q1):
        quarters.append("%dQ%d" % (y, qn))
        qn += 1
        if qn > 4:
            qn = 1
            y += 1

    urls = load_urls(URL_FILE)
    print("Quarters: %s (%d)" % (", ".join(quarters), len(quarters)), flush=True)

    failures = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {pool.submit(process, q, urls, args.keep_zip): q for q in quarters}
        for fut in as_completed(futs):
            q = futs[fut]
            try:
                fut.result()
            except Exception as exc:
                print("[FAIL] %s: %r" % (q, exc), flush=True)
                failures.append(q)

    done = [q for q in quarters if is_complete(q)]
    print("\nComplete: %d/%d" % (len(done), len(quarters)), flush=True)
    if failures:
        print("Failed: %s" % ", ".join(sorted(failures)), flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
