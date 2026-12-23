"""The release workflow's smoke test, run here too so a change can't first break at publish time."""

import smoke_test


def test_smoke():
    assert smoke_test.main() == 0
