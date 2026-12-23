"""Download raw source files listed under `downloads:` in catalog/sources.yml.

    python -m pipeline.fetch                 # all sources
    python -m pipeline.fetch --source bfs_gwr
    python -m pipeline.fetch --force         # re-download existing files

A download may carry a `post:` JSON body, sent as a POST instead of a GET.
Each download is recorded (url, retrieved, Last-Modified, sha256, bytes) in
data/raw/<source>/_manifest.json, which processors turn into provenance.

A download that fails for a passing reason is tried again. If it still fails, the source keeps
its earlier files, data/raw/<source>/_failed.txt gives the reason (processors then skip the
source, and the next fetch tries it again), and the other sources go on. Exits non-zero if any
source failed.
"""
import argparse
import hashlib
import sys
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

import requests

from .common import FAILED_NAME, RAW_DIR, load_catalog, now_utc, read_manifest, write_manifest

PAUSES = (10, 60, 180)  # seconds before the 2nd, 3rd and 4th try
MAX_RETRY_AFTER = 600   # a server that asks for a longer pause (seconds) is not asked again in this run
HTTP_REASONS = {401: "access refused", 403: "access refused", 404: "file not found", 410: "file removed",
                429: "too many requests"}


def download(url: str, dest, post: dict | None = None) -> dict:
    """GET `url` (or POST the JSON body `post`, for query APIs such as PXWeb) into `dest`."""
    h = hashlib.sha256()
    size = 0
    request = requests.post(url, json=post, stream=True, timeout=300) if post else requests.get(url, stream=True, timeout=60)
    with request as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
                h.update(chunk)
                size += len(chunk)
        last_modified = r.headers.get("Last-Modified")
    record = {"url": url, "retrieved": now_utc(), "last_modified": last_modified, "sha256": h.hexdigest(), "bytes": size}
    if post:
        record["post"] = post
    return record


def is_temporary(e: Exception) -> bool:
    """Whether the same request may work a little later: timeouts, lost connections, HTTP 429 and 5xx."""
    if isinstance(e, requests.HTTPError):
        return e.response.status_code == 429 or e.response.status_code >= 500
    return isinstance(e, (requests.Timeout, requests.ConnectionError, requests.exceptions.ChunkedEncodingError))


def retry_after(e: Exception) -> float:
    """Seconds the server asks to wait (`Retry-After`, a number or a date); 0 if it doesn't say."""
    response = getattr(e, "response", None)
    value = response.headers.get("Retry-After", "") if response is not None else ""
    if value.strip().isdigit():
        return int(value)
    try:
        when = parsedate_to_datetime(value)
    except ValueError:
        return 0
    return max(0, (when.replace(tzinfo=when.tzinfo or timezone.utc) - datetime.now(timezone.utc)).total_seconds())


def explain(e: Exception) -> str:
    """The reason for a failed download in plain words."""
    if isinstance(e, requests.HTTPError):
        code = e.response.status_code
        return f"{HTTP_REASONS.get(code, 'server error' if code >= 500 else 'request refused')} (HTTP {code})"
    if isinstance(e, requests.Timeout):
        return "no answer in time"
    if isinstance(e, requests.exceptions.SSLError):
        return "no secure connection (certificate problem)"
    if isinstance(e, requests.ConnectionError):
        return "no connection, or connection lost"
    if isinstance(e, requests.exceptions.ChunkedEncodingError):
        return "connection lost during the download"
    return f"{type(e).__name__}: {e}"


def download_with_retries(url: str, dest, post: dict | None = None) -> dict:
    """download(), tried again after each of PAUSES if the failure looks temporary."""
    for attempt, pause in enumerate((*PAUSES, None), start=1):
        try:
            return download(url, dest, post)
        except requests.RequestException as e:
            reason = f"{explain(e)} at {urlsplit(url).netloc}"
            asked = retry_after(e)
            if not is_temporary(e):
                raise RuntimeError(reason) from e
            if pause is None:
                raise RuntimeError(f"{reason}, tried {attempt} times") from e
            if asked > MAX_RETRY_AFTER:
                raise RuntimeError(f"{reason}, which asks to wait {asked / 60:.0f} minutes") from e
            pause = max(pause, asked)
            print(f"  {reason}, trying again in {pause:.0f} s", flush=True)
            time.sleep(pause)


def fetch_source(sid: str, downloads: list[dict], force: bool) -> None:
    """Download the files of one source. They replace the earlier ones only once all have arrived."""
    source_dir = RAW_DIR / sid
    source_dir.mkdir(parents=True, exist_ok=True)
    failed = source_dir / FAILED_NAME
    force = force or failed.exists()
    manifest = read_manifest(source_dir)
    new = {}  # filename -> (temporary file, manifest record)
    failed.write_text("the download was interrupted", encoding="utf-8")
    try:
        for item in downloads:
            name = item["filename"]
            if (source_dir / name).exists() and name in manifest and not force:
                print(f"[{sid}] {name} exists, skipping (use --force)")
                continue
            print(f"[{sid}] downloading {item['url']}", flush=True)
            tmp = source_dir / f"{name}.part"
            new[name] = tmp, None
            try:
                new[name] = tmp, download_with_retries(item["url"], tmp, item.get("post"))
            except RuntimeError as e:
                raise RuntimeError(f"{name}: {e}") from e
        for name, (tmp, _) in new.items():
            tmp.replace(source_dir / name)
        if new:
            write_manifest(source_dir, {**manifest, **{name: record for name, (_, record) in new.items()}})
    except Exception as e:
        failed.write_text(str(e), encoding="utf-8")
        raise
    finally:
        for tmp, _ in new.values():
            tmp.unlink(missing_ok=True)
    failed.unlink()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", action="append", help="source id (repeatable); default: all")
    parser.add_argument("--force", action="store_true", help="re-download files that already exist")
    args = parser.parse_args(argv)

    sources, _, _ = load_catalog()
    errors = []
    for sid in args.source or list(sources):
        if sources[sid].get("status") == "planned":
            print(f"[{sid}] planned source, not downloaded (set status: active in catalog/sources.yml)")
            continue
        downloads = sources[sid].get("downloads") or []
        if not downloads:
            print(f"[{sid}] no automatic downloads configured, skipping")
            continue
        try:
            fetch_source(sid, downloads, args.force)
        except Exception as e:
            errors.append(f"{sid}: {e}")
            print(f"[{sid}] FAILED: {e}", flush=True)
    if errors:
        sys.exit("Sources that could not be downloaded:\n  " + "\n  ".join(errors))


if __name__ == "__main__":
    main()
