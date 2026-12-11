"""Backend ETL CLI runner delegating to the root `etl.pipeline` orchestrator."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from etl.pipeline import run_pipeline


def main() -> int:
    stats = run_pipeline()
    print(
        f"ETL Summary -> extracted={stats.extracted}, rejected={stats.rejected}, "
        f"transformed={stats.transformed}, loaded={stats.loaded}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
