from app.services.broll_policy import apply_broll_policy


def test_skip_policy_continues_without_broll():
    assert apply_broll_policy("skip", missing=True) == {"render": True, "warning": True}


def test_placeholder_policy_keeps_gap_visible():
    assert apply_broll_policy("placeholder", missing=True) == {"render": True, "warning": True, "placeholder": True}


def test_error_policy_blocks_render():
    assert apply_broll_policy("error", missing=True) == {"render": False, "warning": True}
