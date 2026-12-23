import pytest

from mobile.otp_engine import account_window, time_counter


def test_first_account_window_starts_at_30_seconds():
    created_at = 1000.0
    counter, remaining = account_window(created_at, created_at)

    assert counter == int(created_at // 30)
    assert remaining == pytest.approx(30.0)


def test_countdown_and_counter_change_together_at_30_seconds():
    created_at = 1000.0
    first_counter, first_remaining = account_window(
        created_at + 10, created_at)
    next_counter, next_remaining = account_window(
        created_at + 30, created_at)

    assert first_remaining == pytest.approx(20.0)
    assert next_counter == first_counter + 1
    assert next_remaining == pytest.approx(30.0)


def test_global_boundary_does_not_reset_account_countdown():
    created_at = 1000.0
    before_counter, before_remaining = account_window(
        created_at + 19.9, created_at)
    after_counter, after_remaining = account_window(
        created_at + 20.1, created_at)

    assert after_counter == before_counter
    assert after_remaining < before_remaining


def test_account_counter_stays_within_verifier_drift():
    for phase in (0, 1, 10, 29):
        created_at = 300 + phase
        for elapsed in (0, 1, 29.9, 30, 31, 59.9, 60, 61):
            timestamp = created_at + elapsed
            counter, _ = account_window(timestamp, created_at)
            assert abs(counter - time_counter(timestamp)) <= 1


def test_missing_creation_date_uses_existing_global_window():
    counter, remaining = account_window(timestamp=61, created_at=None)

    assert counter == time_counter(61)
    assert remaining == pytest.approx(29.0)
