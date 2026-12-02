from backend.services.reading_checks import check_reading, predicted_text


def conf(text, low=()):
    return [{"char": c, "conf": 0.5 if i in low else 0.95} for i, c in enumerate(text)]


def codes(warnings):
    return [w["code"] for w in warnings]


def test_predicted_text_keeps_leading_zeros():
    assert predicted_text(conf("005718.13")) == "005718.13"
    assert predicted_text(None) == ""


def test_clean_reading_has_no_warnings():
    assert check_reading(5300, conf("5300"), [5000, 5100, 5200]) == []


def test_first_reading_only_checks_confidence():
    assert check_reading(5000, conf("5000"), []) == []
    warnings = check_reading(5000, conf("5000", low={1}), [])
    assert codes(warnings) == ["low_confidence"]
    assert warnings[0]["digits"] == [1]


def test_low_confidence_lists_every_uncertain_digit():
    warnings = check_reading(5718.13, conf("5718.13", low={0, 5}), [5600])
    assert warnings[0]["code"] == "low_confidence"
    assert warnings[0]["digits"] == [0, 5]
    assert '"5"' in warnings[0]["message"] and '"1"' in warnings[0]["message"]


def test_lower_than_previous_is_flagged_and_skips_other_history_checks():
    warnings = check_reading(5100, conf("5100"), [4000, 4500, 5200])
    assert codes(warnings) == ["lower_than_previous"]
    assert "5200" in warnings[0]["message"]


def test_messages_keep_full_precision():
    message = check_reading(0.3, conf("0.3"), [11684.26])[0]["message"]
    assert "11684.26" in message and "(0.3)" in message


def test_digit_count_change_is_flagged():
    # a misread extra digit: 5200 -> 52300
    assert "digit_count_changed" in codes(check_reading(52300, conf("52300"), [5200]))


def test_spike_needs_enough_history():
    assert check_reading(9000, conf("9000"), [5000, 5100]) == []


def test_usage_spike_against_recent_average():
    warnings = check_reading(5700, conf("5700"), [5000, 5100, 5200, 5300])
    assert codes(warnings) == ["usage_spike"]
    assert "4.0×" in warnings[0]["message"]


def test_normal_increase_is_not_a_spike():
    assert check_reading(5550, conf("5550"), [5000, 5100, 5200, 5300]) == []
