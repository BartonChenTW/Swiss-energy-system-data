"""Run processors.

    python -m pipeline.process                  # every module in pipeline/process/
    python -m pipeline.process buildings_gwr    # just one

If a source could not be downloaded, every processor that reads it is skipped. If a processor
fails, for example because a publisher changed a file format, its files are put back as they
were. Either way the data keeps its last good state, the other processors go on, and the exit
code is non-zero. data/raw/_report.md says what was updated and what was not, and why; in
GitHub Actions it is also the run summary and the text of the pull request.
"""
import importlib
import json
import os
import pkgutil
import sys
import traceback

import pipeline.process as package

from ..common import FAILED_NAME, PROCESSED_DIR, RAW_DIR, all_or_nothing, input_sources, load_yaml

REPORT = RAW_DIR / "_report.md"


def datasets_by_processor() -> dict[str, list]:
    """Processor name -> CSV paths of its datasets, from their provenance records."""
    datasets = {}
    for meta in sorted(PROCESSED_DIR.rglob("*.meta.json")):
        name = json.loads(meta.read_text(encoding="utf-8")).get("processor", "").rpartition(".")[2]
        datasets.setdefault(name, []).append(meta.with_name(meta.name.removesuffix(".meta.json") + ".csv"))
    return datasets


def report(updated: set, not_updated: dict, absent: set, datasets: dict) -> str:
    """The outcome as Markdown, for the pull request and the GitHub run summary."""
    titles = {s["id"]: s["name"] for s in load_yaml("sources.yml")["sources"]}
    lines = [f"Sources downloaded and processed: {len(updated)}. Not updated: {len(not_updated)}."]
    if updated:
        lines += ["", "Review the changes in `data/processed/` (CSVs and `.meta.json` provenance) before merging them."]
    if not_updated:
        lines += ["", "**Not updated.** These sources keep the data they had before:", ""]
    for sid, reason in not_updated.items():
        kept = ", ".join(f"`{csv.relative_to(PROCESSED_DIR).with_suffix('').as_posix()}`" for csv in datasets.get(sid, []))
        lines.append(f"- **{sid}** ({titles.get(sid, 'not in the catalog')}): {reason}."
                     + (f" Datasets: {kept}." if kept else ""))
    if absent:
        lines += ["", f"**Never downloaded here:** {', '.join(sorted(absent))}."]
    return "\n".join(lines) + "\n"


def tell_github(variable: str, text: str) -> None:
    """Append to a file GitHub Actions reads (run summary, step outputs); does nothing elsewhere."""
    if os.environ.get(variable):
        with open(os.environ[variable], "a", encoding="utf-8") as f:
            f.write(text)


def main(names: list[str]) -> None:
    if not names:
        names = [m.name for m in pkgutil.iter_modules(package.__path__) if not m.name.startswith("_")]
    datasets = datasets_by_processor()
    updated, not_updated, absent = set(), {}, set()  # not_updated: source id -> reason
    for name in names:
        print(f"[{name}]")
        reads = {name: None} | {s: None for csv in datasets.get(name, []) for s in input_sources(csv)}
        failed = {s: (RAW_DIR / s / FAILED_NAME) for s in reads if (RAW_DIR / s / FAILED_NAME).exists()}
        if failed:
            not_updated |= {s: f"download failed: {path.read_text(encoding='utf-8')}" for s, path in failed.items()}
            if name not in failed:
                not_updated[name] = f"not processed, because it also reads {', '.join(failed)}"
            print("  skipped, download failed; try again: python -m pipeline.fetch" + "".join(f" --source {s}" for s in failed))
            continue
        try:
            with all_or_nothing():
                importlib.import_module(f"pipeline.process.{name}").run()
        except Exception as e:
            sys.stdout.flush()
            traceback.print_exc()
            print("  FAILED, its datasets stay as they were", flush=True)
            message = f"{type(e).__name__}: {e}".splitlines()[0][:300].replace("`", "'")
            not_updated[name] = f"downloaded but not processed, perhaps because the file format changed: `{message}`"
            continue
        missing = {s for s in reads if not any((RAW_DIR / s).glob("[!_]*"))}
        absent |= missing
        if not missing:
            updated |= set(reads)
    updated -= set(not_updated)

    text = report(updated, not_updated, absent, datasets)
    REPORT.write_text(text, encoding="utf-8")
    tell_github("GITHUB_STEP_SUMMARY", text)
    tell_github("GITHUB_OUTPUT", f"updated={'true' if updated else 'false'}\n")
    if not_updated:
        sys.exit("Sources that were not updated:\n  " + "\n  ".join(f"{s}: {reason}" for s, reason in not_updated.items()))


if __name__ == "__main__":
    main(sys.argv[1:])
