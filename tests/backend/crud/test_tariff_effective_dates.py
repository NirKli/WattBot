"""Which tariff a reading is charged at: past, current and future tariffs, and periods that cross a change."""
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from backend.services.crud.crud_monthly_consumption import (
    calculate_price_for_custom_date,
    calculate_price_from_current_consumption_from_last_month,
)
from backend.services.exception.NoObjectHasFoundException import NoObjectHasFoundException

# Deliberately not in date order: the result must not depend on insertion order.
TARIFFS = [
    {"date": "2027-01-01", "price": 0.6464, "is_default": False},
    {"date": "2026-01-01", "price": 0.6432, "is_default": False},
    {"date": "2026-07-01", "price": 0.6352, "is_default": True},
]


@pytest.fixture
def cost():
    """cost(previous reading, new reading) -> price, through both the upload and the edit path."""
    with patch("backend.services.crud.crud_monthly_consumption.get_db") as get_db, \
            patch("backend.services.crud.crud_monthly_consumption.get_setting_from_db") as settings:
        settings.return_value.calculate_price = True
        readings, tariffs = MagicMock(), MagicMock()
        tariffs.find.return_value = TARIFFS
        get_db.return_value = {"monthly_consumptions": readings, "electricity-prices": tariffs}

        def _cost(previous, current):
            readings.find_one.return_value = previous and {"date": previous[0], "total_kwh_consumed": previous[1]}
            uploaded = calculate_price_from_current_consumption_from_last_month(current[1], current[0])
            edited = calculate_price_for_custom_date(current[0], current[1])
            assert uploaded == edited
            return uploaded

        yield _cost


@pytest.mark.parametrize("previous, current, expected", [
    ((datetime(2026, 6, 30, 10, 45), 12236.04), (datetime(2026, 7, 31, 21, 54), 12413.02), 112.42),
    ((datetime(2026, 7, 31, 21, 54), 12413.02), (datetime(2026, 8, 31, 18, 44), 12516.24), 65.57),
    ((datetime(2026, 8, 31, 18, 44), 12516.24), (datetime(2026, 9, 30, 8, 59), 12650.55), 85.31),
    ((datetime(2026, 9, 30, 8, 59), 12650.55), (datetime(2026, 11, 1, 17, 30), 12840.36), 120.57),
    ((datetime(2026, 11, 1, 17, 30), 12840.36), (datetime(2026, 12, 1, 8, 40), 13103.73), 167.29),
])
def test_july_2026_tariff(cost, previous, current, expected):
    assert cost(previous, current) == expected


def test_later_tariff_of_the_same_year_does_not_apply_early(cost):
    # Regression: "2026-07-01" sorted before "2026/06/30", so June readings got the July tariff.
    assert cost((datetime(2026, 5, 31), 1000), (datetime(2026, 6, 30), 1100)) == 64.32


def test_future_tariff_is_not_used_before_its_date(cost):
    # Regression: uploads used the newest tariff, even one that hadn't started.
    assert cost((datetime(2026, 11, 30), 1000), (datetime(2026, 12, 31, 23, 59), 1100)) == 63.52


@pytest.mark.parametrize("previous_day, reading_day, expected", [
    (datetime(2026, 6, 29), datetime(2026, 6, 30), 643.2),    # last day of the old tariff
    (datetime(2026, 6, 30), datetime(2026, 7, 1), 635.2),     # first day of the new one
    (datetime(2026, 12, 30), datetime(2026, 12, 31), 635.2),
    (datetime(2026, 12, 31), datetime(2027, 1, 1), 646.4),
])
def test_effective_date_boundaries(cost, previous_day, reading_day, expected):
    assert cost((previous_day, 1000), (reading_day, 2000)) == expected


def test_period_crossing_a_tariff_change_is_split_by_days(cost):
    # 21-31 December (11 days) at 0.6352, 1-10 January (10 days) at 0.6464.
    expected = round(1000 * (11 * 0.6352 + 10 * 0.6464) / 21, 2)
    assert cost((datetime(2026, 12, 20), 1000), (datetime(2027, 1, 10), 2000)) == expected == 640.53


def test_period_spanning_three_tariffs(cost):
    # 1 day at 0.6432, all 184 days of the July tariff, 1 day at 0.6464.
    expected = round(1000 * (0.6432 + 184 * 0.6352 + 0.6464) / 186, 2)
    assert cost((datetime(2026, 6, 29), 1000), (datetime(2027, 1, 1), 2000)) == expected


def test_days_before_the_first_tariff_use_the_first_tariff(cost):
    assert cost((datetime(2025, 12, 1), 1000), (datetime(2026, 1, 31), 1100)) == 64.32


def test_first_reading_uses_the_tariff_of_its_own_day(cost):
    assert cost(None, (datetime(2026, 7, 1), 100)) == 63.52


def test_reading_before_any_tariff_raises(cost):
    with pytest.raises(NoObjectHasFoundException):
        cost((datetime(2025, 11, 30), 1000), (datetime(2025, 12, 31), 1100))


def test_two_readings_on_the_same_day(cost):
    assert cost((datetime(2026, 7, 1, 8), 1000), (datetime(2026, 7, 1, 20), 1100)) == 63.52


def test_half_agora_is_rounded_up(cost):
    # 0.6352 * 3.125 = 1.985 exactly; binary floats would lose the half.
    assert cost((datetime(2026, 8, 1), 1000), (datetime(2026, 8, 2), 1003.125)) == 1.99
