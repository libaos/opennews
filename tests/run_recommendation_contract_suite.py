from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
NPM = "npm.cmd" if os.name == "nt" else "npm"


def run_command(command: list[str], *, env: dict[str, str] | None = None) -> None:
    print(f"$ {' '.join(command)}", flush=True)
    subprocess.run(
        command,
        cwd=REPO_ROOT,
        env=env,
        check=True,
    )


def main() -> int:
    python_env = os.environ.copy()
    python_env["PYTHONPATH"] = str(REPO_ROOT / "src")

    run_command(
        [
            PYTHON,
            "-m",
            "unittest",
            "tests.test_recommendation_models",
            "tests.test_stock_universe",
            "tests.test_recommendation_agent",
            "tests.test_record_api_recommendation_contract",
            "tests.test_frontend_recommendation_types_contract",
            "tests.test_detail_panel_recommendation_render_contract",
            "tests.test_detail_panel_recommendation_empty_state_contract",
        ],
        env=python_env,
    )
    run_command([NPM, "--prefix", "web", "run", "build"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
