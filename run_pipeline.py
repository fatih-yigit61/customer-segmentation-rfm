"""
ETL Pipeline Runner
===================
Executes all notebooks in sequence, measures elapsed time per step,
captures errors, and produces a summary report.

Usage:
    python run_pipeline.py              # Full pipeline
    python run_pipeline.py --from 3     # Start from NB03
    python run_pipeline.py --only 5 6   # Run only NB05 and NB06
    python run_pipeline.py --dry-run    # Show execution order without running
"""

import argparse
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor, CellExecutionError

PROJECT_ROOT = Path(__file__).parent
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
LOG_FILE = PROJECT_ROOT / "pipeline.log"

NOTEBOOK_ORDER = [
    (1, "01_data_ingestion_and_database.ipynb",  "Data Ingestion & OLTP Database"),
    (2, "02_data_cleaning_and_quality.ipynb",     "Data Cleaning & Quality Control"),
    (3, "03_indexing_and_query_optimization.ipynb","Indexing & Query Optimization"),
    (4, "04_star_schema_warehouse.ipynb",         "Star Schema & OLAP Warehouse"),
    (5, "05_eda_and_rfm.ipynb",                   "EDA & RFM Analysis"),
    (6, "06_clustering_and_segmentation.ipynb",   "Clustering & Segmentation"),
    (7, "07_data_privacy_and_security.ipynb",     "Data Privacy & Security"),
    (8, "08_visualization_and_insights.ipynb",    "Visualization & Business Insights"),
]


def setup_logger():
    logger = logging.getLogger("pipeline")
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    return logger


def run_notebook(nb_path: Path, timeout: int = 600) -> dict:
    """Execute a notebook and return {status, elapsed, error}."""
    with open(nb_path, "r", encoding="utf-8") as f:
        nb = nbformat.read(f, as_version=4)

    ep = ExecutePreprocessor(
        timeout=timeout,
        kernel_name="python3",
        allow_errors=False,
    )

    start = time.perf_counter()
    try:
        ep.preprocess(nb, {"metadata": {"path": str(nb_path.parent)}})
        elapsed = time.perf_counter() - start
        with open(nb_path, "w", encoding="utf-8") as f:
            nbformat.write(nb, f)
        return {"status": "OK", "elapsed": elapsed, "error": None}
    except CellExecutionError as e:
        elapsed = time.perf_counter() - start
        short_err = str(e).split("\n")[-1][:200] if str(e) else "Unknown error"
        return {"status": "FAIL", "elapsed": elapsed, "error": short_err}
    except Exception as e:
        elapsed = time.perf_counter() - start
        return {"status": "FAIL", "elapsed": elapsed, "error": str(e)[:200]}


def run_pipeline(notebook_nums: list[int], dry_run: bool = False):
    logger = setup_logger()
    selected = [(n, fname, desc) for n, fname, desc in NOTEBOOK_ORDER if n in notebook_nums]

    if not selected:
        logger.error("No notebooks selected.")
        return

    separator = "=" * 70
    logger.info(separator)
    logger.info("PIPELINE STARTED")
    logger.info(f"Date        : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"To execute  : {len(selected)} notebooks")
    logger.info(separator)

    if dry_run:
        logger.info("[DRY RUN] Notebook order:")
        for n, fname, desc in selected:
            logger.info(f"  [{n}/8] {fname} — {desc}")
        logger.info("Dry run complete. No notebooks executed.")
        return

    results = []
    pipeline_start = time.perf_counter()
    failed = False

    for n, fname, desc in selected:
        nb_path = NOTEBOOKS_DIR / fname
        if not nb_path.exists():
            logger.error(f"  [{n}/8] FILE NOT FOUND: {fname}")
            results.append((n, fname, desc, "SKIP", 0, "File not found"))
            continue

        logger.info(f"  [{n}/8] {desc} — starting...")

        result = run_notebook(nb_path)
        status = result["status"]
        elapsed = result["elapsed"]
        error = result["error"]

        m, s = divmod(int(elapsed), 60)
        time_str = f"{m}m {s}s"

        if status == "OK":
            logger.info(f"  [{n}/8] OK — {time_str}")
        else:
            logger.error(f"  [{n}/8] ERROR — {time_str}")
            logger.error(f"         {error}")
            failed = True

        results.append((n, fname, desc, status, elapsed, error))

        if failed:
            logger.warning("Pipeline stopped due to error.")
            break

    pipeline_elapsed = time.perf_counter() - pipeline_start
    pm, ps = divmod(int(pipeline_elapsed), 60)

    logger.info("")
    logger.info(separator)
    logger.info("PIPELINE SUMMARY REPORT")
    logger.info(separator)
    logger.info(f"{'#':>3}  {'Status':>6}  {'Time':>10}  Description")
    logger.info(f"{'-'*3}  {'-'*6}  {'-'*10}  {'-'*40}")

    total_ok = 0
    total_fail = 0
    for n, fname, desc, status, elapsed, error in results:
        m, s = divmod(int(elapsed), 60)
        time_str = f"{m:2d}m {s:02d}s"
        status_icon = "  OK  " if status == "OK" else " FAIL "
        line = f"{n:3d}  {status_icon}  {time_str}  {desc}"
        if status == "FAIL" and error:
            line += f"\n{'':>24}{error[:80]}"
        logger.info(line)
        if status == "OK":
            total_ok += 1
        else:
            total_fail += 1

    logger.info(separator)
    logger.info(f"Total time  : {pm}m {ps}s")
    logger.info(f"Succeeded   : {total_ok}/{len(results)}")
    if total_fail:
        logger.info(f"Failed      : {total_fail}/{len(results)}")
    logger.info(f"Status      : {'SUCCESS' if total_fail == 0 else 'FAILED'}")
    logger.info(separator)

    return total_fail == 0


def main():
    parser = argparse.ArgumentParser(
        description="ETL Pipeline — Execute all notebooks in sequence."
    )
    parser.add_argument(
        "--from", dest="from_nb", type=int, default=1,
        help="Start from this notebook number (1-8, default: 1)"
    )
    parser.add_argument(
        "--only", nargs="+", type=int, default=None,
        help="Run only specific notebooks (e.g. --only 5 6)"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Show execution order without running"
    )
    args = parser.parse_args()

    if args.only:
        notebook_nums = args.only
    else:
        notebook_nums = list(range(args.from_nb, 9))

    success = run_pipeline(notebook_nums, dry_run=args.dry_run)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
