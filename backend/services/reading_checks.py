"""Sanity checks for a freshly detected meter reading.

The YOLO model can misread a digit, miss one, or pick up an extra one. These
checks compare the new reading against the model's own confidence and the
reading history, and return human-readable warnings so the user can confirm or
correct the value right after uploading.
"""

LOW_CONFIDENCE_THRESHOLD = 0.75
SPIKE_FACTOR = 3.0
SPIKE_MIN_HISTORY = 2
SPIKE_HISTORY_WINDOW = 3


def predicted_text(conf_array: list[dict] | None) -> str:
    """The raw string the model read, e.g. "005718.13" (keeps leading zeros)."""
    return "".join(str(item.get("char", "")) for item in (conf_array or []))


def _fmt(value: float) -> str:
    """5718.130 -> "5718.13", 5700.0 -> "5700" (no significant-digit rounding like :g)."""
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _integer_digits(value: float) -> int:
    return len(str(int(abs(value))))


def check_reading(total_kwh: float, conf_array: list[dict] | None, previous_totals: list[float]) -> list[dict]:
    """Return warnings for a new reading.

    previous_totals: earlier meter readings (cumulative kWh), oldest first.
    """
    warnings: list[dict] = []

    low_digits = [
        index for index, item in enumerate(conf_array or [])
        if float(item.get("conf", 1.0)) < LOW_CONFIDENCE_THRESHOLD
    ]
    if low_digits:
        chars = ", ".join(f'"{conf_array[i].get("char")}"' for i in low_digits)
        warnings.append({
            "code": "low_confidence",
            "message": f"The model wasn't sure about {len(low_digits)} digit(s): {chars}. Please double-check them.",
            "digits": low_digits,
        })

    if not previous_totals:
        return warnings

    previous = previous_totals[-1]

    if total_kwh < previous:
        warnings.append({
            "code": "lower_than_previous",
            "message": f"The reading ({_fmt(total_kwh)}) is lower than your previous reading ({_fmt(previous)}). "
                       f"A meter can't go backwards, so a digit was probably misread.",
        })
        return warnings

    if previous >= 1 and _integer_digits(total_kwh) != _integer_digits(previous):
        warnings.append({
            "code": "digit_count_changed",
            "message": f"The reading has {_integer_digits(total_kwh)} whole digits but the previous one had "
                       f"{_integer_digits(previous)}. A digit may have been missed or added.",
        })

    usages = [b - a for a, b in zip(previous_totals, previous_totals[1:]) if b >= a]
    recent = usages[-SPIKE_HISTORY_WINDOW:]
    if len(recent) >= SPIKE_MIN_HISTORY:
        average = sum(recent) / len(recent)
        usage = total_kwh - previous
        if average > 0 and usage > average * SPIKE_FACTOR:
            warnings.append({
                "code": "usage_spike",
                "message": f"This period's usage ({_fmt(usage)} kWh) is {usage / average:.1f}× your recent average "
                           f"({_fmt(average)} kWh). Please make sure the reading is correct.",
            })

    return warnings
