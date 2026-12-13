"""FR-33, AD-7: the progress figures."""

from datetime import date

from pts.domain.progress import Share, progress

D = date(2026, 11, 1)


def test_fr33_shares_are_rounded_half_up():
    assert [Share(1, 8).percent, Share(1, 3).percent, Share(2, 3).percent] == [13, 33, 67]
    assert Share(0, 0).percent == 0


def test_fr33_open_and_delivered_jobs_count_and_room_progress_is_dates_of_six():
    jobs = (
        {"room": "1", "material": D, "welded": D, "blasted": D, "painted": D},
        {"room": "1", "material": D, "welded": D},
        {"room": "2", "delivered_date": D},
        {"room": "3", "welded": D, "closed_by_hand": True},
        {"room": "4", "painted": D, "delivered_date": D, "closed_by_hand": True},
    )
    figures = progress(jobs)
    assert figures.total == 4
    assert figures.welded == Share(2, 4)
    assert figures.surface_treated == Share(1, 4)  # painted alone is not enough
    assert figures.delivered == Share(2, 4)
    assert dict(figures.stages)["material"] == Share(2, 4)
    assert figures.rooms == (("1", Share(6, 12)), ("2", Share(0, 6)), ("4", Share(1, 6)))
