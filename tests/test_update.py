"""Tests of the monthly update (pipeline.fetch, then pipeline.process) when something fails.

    python -m unittest

No internet and no server: every request gets a prepared answer, pauses are only recorded, and
the tests of the time limits shorten them to less than a second.
Each test works in a temporary project with three sources and their processors:
alpha (files a1.csv and a2.csv, one dataset each), beta (b.csv), and gamma (g.csv, and also reads b.csv).
"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest import mock

import requests
import urllib3

import pipeline.process as package
from pipeline import common, fetch
from pipeline.process import __main__ as process

SOURCES = {"alpha": ["a1.csv", "a2.csv"], "beta": ["b.csv"], "gamma": ["g.csv"]}
READS = {  # processor -> dataset: input files
    "alpha": {"national/a1": ["alpha/a1.csv"], "national/a2": ["alpha/a2.csv"]},
    "beta": {"national/b": ["beta/b.csv"]},
    "gamma": {"national/g": ["gamma/g.csv"], "national/g_per_b": ["gamma/g.csv", "beta/b.csv"]},
}
PROCESSOR = '''
import pandas as pd
from ..common import RAW_DIR, write_tidy

def run():
    for dataset, files in {reads!r}.items():
        paths = [RAW_DIR / f for f in files]
        if not all(p.exists() for p in paths):
            print("  not found")
            return
        write_tidy(pd.concat([pd.read_csv(p) for p in paths]), dataset, paths, __name__)
'''


def csv(value: int, file: str) -> bytes:
    return f"year,category,value,unit\n2024,{file},{value},GWh\n".encode()


class Trickle(io.BytesIO):
    """Content that arrives one byte at a time: about 2 s for one of these files."""

    def read(self, size=-1):
        threading.Event().wait(0.05)  # time.sleep only records pauses here
        return super().read(1)


class UpdateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.raw, self.processed = self.root / "data/raw", self.root / "data/processed"
        for folder in ("catalog", "processors", "data/raw", "data/processed"):
            (self.root / folder).mkdir(parents=True)
        catalog = self.catalog = {sid: {"id": sid, "name": f"Source {sid}",
                         "downloads": [{"url": f"https://{sid}.example/{f}", "filename": f} for f in files]}
                   for sid, files in SOURCES.items()}
        (self.root / "catalog/sources.yml").write_text(json.dumps({"sources": list(catalog.values())}), encoding="utf-8")
        for name, reads in READS.items():
            (self.root / f"processors/{name}.py").write_text(PROCESSOR.format(reads=reads), encoding="utf-8")

        self.pauses, self.requested, self.answers = [], [], {}
        self.github = {v: str(self.root / v) for v in ("GITHUB_STEP_SUMMARY", "GITHUB_OUTPUT")}
        for patch in (
            mock.patch.multiple(common, ROOT=self.root, CATALOG_DIR=self.root / "catalog", RAW_DIR=self.raw, PROCESSED_DIR=self.processed),
            mock.patch.multiple(fetch, RAW_DIR=self.raw, load_catalog=lambda: (catalog, [], [])),
            mock.patch.multiple(process, RAW_DIR=self.raw, PROCESSED_DIR=self.processed, REPORT=self.raw / "_report.md"),
            mock.patch.object(package, "__path__", [str(self.root / "processors")]),
            mock.patch.object(requests, "get", self.get),
            mock.patch.object(fetch.time, "sleep", self.pauses.append),
            mock.patch.dict(os.environ, self.github),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(self.forget_processors)

        self.publish(1)  # the state before each test: version 1 of all data is committed
        self.assertEqual(self.update(), (0, 0))
        self.before = self.files(self.processed)
        self.publish(2)
        self.requested.clear()

    def forget_processors(self):
        for name in SOURCES:
            sys.modules.pop(f"pipeline.process.{name}", None)

    def publish(self, value: int):
        """All publishers now offer data with this value."""
        self.answers = {f"https://{sid}.example/{f}": [csv(value, f)] for sid, files in SOURCES.items() for f in files}

    def get(self, url, stream, timeout):
        """In place of requests.get: the next prepared answer for `url`; the last one repeats.

        An answer is the content, an exception, (status, headers, content), or a function that returns one of these.
        """
        self.requested.append(url)
        answers = self.answers[url]
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if callable(answer):
            answer = answer()
        if isinstance(answer, Exception):
            raise answer
        status, headers, body = answer if isinstance(answer, tuple) else (200, {}, answer)
        raw = urllib3.HTTPResponse(body if isinstance(body, Trickle) else io.BytesIO(body), headers, status, preload_content=False)
        return requests.adapters.HTTPAdapter().build_response(requests.Request("GET", url).prepare(), raw)

    def run_step(self, main, args) -> int:
        """Run one command; its exit code. What it prints is kept in self.log."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                main(args)
                code = 0
            except SystemExit as e:
                code = 1
                print(e.code)
        self.log = out.getvalue()
        return code

    def update(self, *fetch_args) -> tuple[int, int]:
        """The two steps of the workflow; their exit codes."""
        for path in self.github.values():
            Path(path).unlink(missing_ok=True)
        codes = self.run_step(fetch.main, list(fetch_args) or ["--force"]), self.run_step(process.main, [])
        self.report = (self.raw / "_report.md").read_text(encoding="utf-8")
        self.assertEqual(Path(self.github["GITHUB_STEP_SUMMARY"]).read_text(encoding="utf-8"), self.report)
        self.output = Path(self.github["GITHUB_OUTPUT"]).read_text(encoding="utf-8")
        return codes

    @staticmethod
    def files(folder: Path) -> dict[str, bytes]:
        return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}

    def assert_updated(self, *datasets):
        """Exactly these datasets have version 2, with provenance that matches; the others are as before."""
        now = self.files(self.processed)
        self.assertEqual(set(now), set(self.before))
        for sid, outputs in READS.items():
            for dataset, inputs in outputs.items():
                for file in (f"{dataset}.csv", f"{dataset}.meta.json"):
                    (self.assertNotEqual if dataset in datasets else self.assertEqual)(now[file], self.before[file], file)
                if dataset in datasets:
                    self.assertIn(b",2,GWh", now[f"{dataset}.csv"])
                    recorded = [i["sha256"] for i in json.loads(now[f"{dataset}.meta.json"])["inputs"]]
                    self.assertEqual(recorded, [common.sha256(self.raw / f) for f in inputs])

    # ---------- downloads ----------

    def test_all_good(self):
        self.assertEqual(self.update(), (0, 0))
        self.assert_updated("national/a1", "national/a2", "national/b", "national/g", "national/g_per_b")
        self.assertIn("Sources downloaded and processed: 3. Not updated: 0.", self.report)
        self.assertEqual(self.output, "updated=true\n")

    def test_success_after_retries(self):
        url = "https://beta.example/b.csv"
        self.answers[url] = [(503, {}, b""), requests.ReadTimeout(), requests.ConnectionError(), csv(2, "b.csv")]
        self.assertEqual(self.update(), (0, 0))
        self.assertEqual(self.requested.count(url), 4)
        self.assertEqual(self.pauses, [10, 60, 180])
        self.assert_updated("national/a1", "national/a2", "national/b", "national/g", "national/g_per_b")

    def test_download_cut_short_is_retried(self):
        self.answers["https://beta.example/b.csv"] = [(200, {"Content-Length": "500"}, csv(2, "b.csv")), csv(2, "b.csv")]
        self.assertEqual(self.update(), (0, 0))
        self.assertEqual(self.pauses, [10])

    def test_retry_after(self):
        url = "https://beta.example/b.csv"
        in_two_minutes = format_datetime(datetime.now(timezone.utc) + timedelta(minutes=2), usegmt=True)
        for header, pause in (("45", 45), ("3", 10), (in_two_minutes, 120), ("nonsense", 10)):
            self.pauses.clear()
            self.answers[url] = [(429, {"Retry-After": header}, b""), csv(2, "b.csv")]
            self.assertEqual(self.run_step(fetch.main, ["--force", "--source", "beta"]), 0)
            self.assertEqual(len(self.pauses), 1)
            self.assertAlmostEqual(self.pauses[0], pause, delta=5)

    def test_retry_after_too_long(self):
        self.answers["https://beta.example/b.csv"] = [(429, {"Retry-After": "7200"}, b"")]
        self.assertEqual(self.run_step(fetch.main, ["--force", "--source", "beta"]), 1)
        self.assertEqual((len(self.requested), self.pauses), (1, []))
        self.assertIn("too many requests (HTTP 429) at beta.example, which asks to wait 120 minutes", self.log)

    def test_404_is_not_retried(self):
        url = "https://alpha.example/a1.csv"
        self.answers[url] = [(404, {}, b"")]
        self.assertEqual(self.update(), (1, 1))
        self.assertEqual((self.requested.count(url), self.pauses), (1, []))
        self.assertIn("a1.csv: file not found (HTTP 404) at alpha.example", self.report)
        self.assert_updated("national/b", "national/g", "national/g_per_b")

    def test_one_source_fails_for_good(self):
        self.answers["https://beta.example/b.csv"] = [(503, {}, b"")]
        self.assertEqual(self.update(), (1, 1))
        self.assertEqual(self.pauses, [10, 60, 180])
        self.assert_updated("national/a1", "national/a2")  # gamma also reads beta
        for text in (self.report, self.log):
            self.assertIn("download failed: b.csv: server error (HTTP 503) at beta.example, tried 4 times", text)
            self.assertIn("not processed, because it also reads beta", text)
        self.assertIn("Sources downloaded and processed: 1. Not updated: 2.", self.report)
        self.assertEqual(self.output, "updated=true\n")

    def test_one_of_several_files_fails(self):
        raw = self.files(self.raw / "alpha")
        self.answers["https://alpha.example/a2.csv"] = [(404, {}, b"")]
        self.assertEqual(self.update(), (1, 1))
        self.assert_updated("national/b", "national/g", "national/g_per_b")
        now = self.files(self.raw / "alpha")
        self.assertIn(b"a2.csv", now.pop("_failed.txt"))
        self.assertEqual(now, raw)  # the new a1.csv is not kept, and no temporary file is left

        self.answers["https://alpha.example/a2.csv"] = [csv(2, "a2.csv")]
        self.requested.clear()
        self.assertEqual(self.update("--source", "alpha"), (0, 0))  # tries both files again without --force
        self.assertEqual(self.requested, ["https://alpha.example/a1.csv", "https://alpha.example/a2.csv"])
        self.assert_updated("national/a1", "national/a2", "national/b", "national/g", "national/g_per_b")

    def test_interrupted_download(self):
        with mock.patch.object(requests, "get", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.run_step(fetch.main, ["--force", "--source", "beta"])
        self.assertEqual(self.run_step(process.main, ["beta"]), 1)
        self.assertIn("the download was interrupted", self.log)
        self.assert_updated()

    # ---------- time limits ----------

    def use_one_host(self):
        """All files now come from one.example."""
        for source in self.catalog.values():
            for item in source["downloads"]:
                item["url"] = f"https://one.example/{item['filename']}"
        self.answers = {url.replace(url.split("/")[2], "one.example"): a for url, a in self.answers.items()}

    def limits(self, **seconds):
        return mock.patch.multiple(fetch, create=True, **seconds)

    def test_normal_download_is_logged_with_size_and_time(self):
        content = b"x" * 3_000_000
        self.answers["https://beta.example/b.csv"] = [(200, {"Last-Modified": "yesterday"}, content)]
        self.assertEqual(self.run_step(fetch.main, ["--force", "--source", "beta"]), 0)
        self.assertRegex(self.log, r"\[beta\] 3\.000 MB in \d+\.\d s")
        self.assertEqual((self.raw / "beta/b.csv").read_bytes(), content)
        record = common.read_manifest(self.raw / "beta")["b.csv"]
        self.assertEqual((record["bytes"], record["sha256"], record["last_modified"]),
                         (len(content), common.sha256(self.raw / "beta/b.csv"), "yesterday"))

    def test_trickling_download_is_stopped(self):
        """It is not tried again, and a file whose announced size needs longer gets that time."""
        self.use_one_host()
        a1 = csv(2, "a1.csv")
        self.answers["https://one.example/a1.csv"] = [(200, {"Content-Length": str(len(a1))}, Trickle(a1))]
        for f in ("b.csv", "g.csv"):
            self.answers[f"https://one.example/{f}"] = [(200, {}, Trickle(csv(2, f)))]
        with self.limits(TRY_LIMIT=0.5, SHORT_LIMIT=0.5, MIN_SPEED=5):
            self.assertEqual(self.update(), (1, 1))
        self.assert_updated("national/a1", "national/a2")
        self.assertEqual((len(self.requested), self.pauses), (4, []))
        self.assertRegex(self.report, r"b\.csv: download too slow \(0\.0 MB in \d s\) at one\.example\.")
        self.assertRegex(self.report, r"g\.csv: download too slow .* at one\.example, tried only once because this host had failed before")
        self.assertEqual(list(self.raw.rglob("*.part")), [])

    def test_server_that_never_starts_to_answer(self):
        """For example one that sends its headers a byte at a time, which no timeout of requests notices."""
        def answer():
            threading.Event().wait(2)
            return csv(2, "b.csv")
        self.answers["https://beta.example/b.csv"] = [answer]
        with self.limits(TRY_LIMIT=0.5):
            self.assertEqual(self.update(), (1, 1))
        self.assert_updated("national/a1", "national/a2")
        self.assertIn("b.csv: no answer in time (0.0 MB in ", self.report)

    def test_silent_host_gets_all_tries_only_once(self):
        self.use_one_host()
        for f in ("a1.csv", "g.csv"):
            self.answers[f"https://one.example/{f}"] = [requests.ConnectTimeout()]
        self.assertEqual(self.update(), (1, 1))
        self.assertEqual([url.rpartition("/")[2] for url in self.requested], ["a1.csv"] * 4 + ["b.csv", "g.csv"])
        self.assertEqual(self.pauses, [10, 60, 180])
        self.assert_updated("national/b")  # its only try worked
        self.assertIn("a1.csv: no answer in time at one.example, tried 4 times", self.report)
        self.assertIn("g.csv: no answer in time at one.example, tried only once because this host had failed before", self.report)

    def test_time_for_all_downloads_is_up(self):
        """Sources that were not reached are reported like any other failure; what has arrived is processed."""
        self.answers["https://beta.example/b.csv"] = [(200, {}, Trickle(csv(2, "b.csv")))]
        with self.limits(RUN_LIMIT=1):
            self.assertEqual(self.update(), (1, 1))
        self.assertNotIn("https://gamma.example/g.csv", self.requested)
        self.assert_updated("national/a1", "national/a2")
        self.assertRegex(self.report, r"\*\*beta\*\* .*: download failed: b\.csv: not finished within the \d+ minutes for all downloads")
        self.assertRegex(self.report, r"\*\*gamma\*\* .*: download failed: g\.csv: not reached within the \d+ minutes for all downloads")
        self.assertNotIn("Never downloaded here", self.report)
        self.assertEqual(self.output, "updated=true\n")

    def test_no_pause_beyond_the_time_for_all_downloads(self):
        self.answers["https://beta.example/b.csv"] = [(503, {}, b"")]
        with self.limits(RUN_LIMIT=30):
            self.assertEqual(self.update(), (1, 1))
        self.assertEqual(self.pauses, [10])
        self.assertIn("server error (HTTP 503) at beta.example, and no time left to try again", self.report)

    # ---------- processors ----------

    def test_processor_fails(self):
        """alpha's second file has a new format: its first dataset, already written, is put back."""
        edited = self.processed / "national/a1.csv"
        edited.write_bytes(edited.read_bytes() + b"2025,uncommitted edit,3,GWh\n")
        self.before = self.files(self.processed)
        self.answers["https://alpha.example/a2.csv"] = [b"Jahr;Wert\n2024;2\n"]
        self.assertEqual(self.update(), (0, 1))
        self.assert_updated("national/b", "national/g", "national/g_per_b")
        self.assertRegex(self.report, r"\*\*alpha\*\* \(Source alpha\): downloaded but not processed, .*`\w+Error: .*`"
                                      r".* Datasets: `national/a1`, `national/a2`\.")
        self.assertIn("Traceback", self.log)

    def test_processor_fails_on_first_run(self):
        """No committed data yet: nothing half-finished is left behind."""
        for f in self.processed.rglob("a*.*"):
            f.unlink()
        self.before = self.files(self.processed)
        self.answers["https://alpha.example/a2.csv"] = [b"Jahr;Wert\n2024;2\n"]
        self.assertEqual(self.update(), (0, 1))
        self.assertEqual(set(self.files(self.processed)), set(self.before))

    def test_everything_fails(self):
        for url in self.answers:
            self.answers[url] = [requests.ConnectTimeout()]
        self.assertEqual(self.update(), (1, 1))
        self.assert_updated()
        self.assertIn("Sources downloaded and processed: 0. Not updated: 3.", self.report)
        for sid in SOURCES:
            self.assertRegex(self.report, rf"\*\*{sid}\*\* .*no answer in time at {sid}\.example, tried 4 times")
        self.assertEqual(self.output, "updated=false\n")  # the workflow then opens no pull request

    def test_nothing_downloaded_yet(self):
        """Processing by hand without the raw files is not an error, as before."""
        for sid in SOURCES:
            for f in (self.raw / sid).iterdir():
                f.unlink()
        self.assertEqual(self.run_step(process.main, []), 0)
        self.assert_updated()
        self.assertIn("Never downloaded here:** alpha, beta, gamma", (self.raw / "_report.md").read_text(encoding="utf-8"))


class RealProcessorsTest(unittest.TestCase):
    def test_every_source_a_processor_reads_is_in_its_provenance(self):
        """pipeline.process skips a processor if any source it reads failed, and takes these from the provenance."""
        datasets = process.datasets_by_processor()
        for path in (common.ROOT / "pipeline/process").glob("[!_]*.py"):
            in_code = set(re.findall(r'RAW_DIR / "(\w+)"', path.read_text(encoding="utf-8")))
            in_provenance = {s for csv in datasets[path.stem] for s in common.input_sources(csv)}
            self.assertLessEqual(in_code | {path.stem}, in_provenance, path.name)


if __name__ == "__main__":
    unittest.main()
