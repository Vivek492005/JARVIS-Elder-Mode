"""Test runner — stdlib only (no pytest needed).

    python run_tests.py
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from elder_mode import demo_data, store  # noqa: E402
from tests.test_flows import run_flow_tests  # noqa: E402
from tests.test_matcher import run_matcher_tests  # noqa: E402

if __name__ == "__main__":
    tmp = Path(tempfile.mkdtemp(prefix="elder-mode-test-"))
    store.DATA_DIR = tmp
    demo_data.DATA_DIR = tmp
    results = run_matcher_tests() + run_flow_tests(tmp)
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"run_tests: {len(results) - len(failed)}/{len(results)} passed")
    raise SystemExit(0 if not failed else 1)
