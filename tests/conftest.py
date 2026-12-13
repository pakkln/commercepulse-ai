import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(scope="session")
def database():
    db_path = ROOT / "data" / "commercepulse.duckdb"

    if not db_path.exists():
        subprocess.run(
            [sys.executable, str(ROOT / "data" / "generate_data.py")],
            cwd=ROOT,
            check=True
        )

    return db_path
