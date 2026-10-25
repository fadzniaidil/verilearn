"""Agreement and calibration metrics.

These are the payoff of per-reference verdicts: until they existed the project
could not compute four of its own success metrics. The tests here are mostly
about what the numbers must NOT say - a rate over an empty denominator is not a
measurement, and an unjudged reference is not an agreed one.
"""

import pytest

from app.services.supervisors import dashboard


def test_agreement_rate_is_none_when_nobody_took_a_side() -> None:
    """An empty denominator produces no rate, not a flattering zero or one."""
    assert dashboard._rate(0, 0) is None


def test_unsure_is_excluded_from_the_denominator() -> None:
    """"Not settled" is not the same as "the check was wrong"."""
    # 3 agree, 1 disagree, and any number of unsure verdicts -> 0.75.
    assert dashboard._rate(3, 1) == 0.75


def test_agreement_rate_reports_disagreement_honestly() -> None:
    assert dashboard._rate(0, 4) == 0.0
    assert dashboard._rate(4, 0) == 1.0


def test_confidence_bands_cover_the_whole_range_without_overlap() -> None:
    """Every confidence value falls in exactly one band.

    A case that lands in no band would silently vanish from calibration, and one
    that lands in two would be counted twice.
    """
    for value in [0.0, 0.1, 0.39, 0.4, 0.5, 0.61, 0.62, 0.7, 0.81, 0.82, 0.9, 1.0]:
        matches = [
            label for label, lower, upper in dashboard.CONFIDENCE_BANDS if lower <= value < upper
        ]
        assert len(matches) == 1, f"confidence {value} matched {matches}"


def test_the_routing_threshold_is_a_band_boundary() -> None:
    """Calibration is only useful if it separates auto-approvable from not.

    0.82 is HIGH_CONFIDENCE_THRESHOLD in scoring/routing.py - the value that
    decides whether a low-risk draft is approved without a human.
    """
    from app.services.scoring.routing import HIGH_CONFIDENCE_THRESHOLD

    boundaries = {lower for _, lower, _ in dashboard.CONFIDENCE_BANDS}
    assert HIGH_CONFIDENCE_THRESHOLD in boundaries
