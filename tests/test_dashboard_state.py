import pytest

from dashboard_state import LIVE_MODE, SAVED_MODE, prompt_selector_update


@pytest.mark.parametrize("mode,expected", [(SAVED_MODE, False), (LIVE_MODE, True)])
def test_prompt_selector_update(mode, expected):
    assert prompt_selector_update(mode).interactive is expected
