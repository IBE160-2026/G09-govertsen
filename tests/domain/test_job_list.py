"""FR-23, AD-7: filtering, grouping and sorting the job list."""

from datetime import date

from pts.domain.job_list import JobFilter, group_jobs, matches


def job(job_id, area, room, due, supplier="A"):
    return {"job_id": job_id, "area": area, "room": room, "due_date": due, "supplier": supplier}


JOBS = (
    job("PTS-0001", None, "0001", date(2026, 12, 1)),
    job("PTS-0002", "B", "0200", date(2026, 12, 9)),
    job("PTS-0003", "a", "0300", date(2026, 12, 9)),
    job("PTS-0004", "a", "0100", date(2026, 12, 9)),
    job("PTS-0005", "a", "0100", date(2026, 12, 1), supplier="B"),
)


def test_fr23_groups_by_area_then_room_with_no_area_last_and_sorted_by_due_date():
    groups = group_jobs(JOBS)
    assert [(g.area, g.room) for g in groups] == [
        ("a", "0100"),
        ("a", "0300"),
        ("B", "0200"),
        (None, "0001"),
    ]
    assert [j["job_id"] for j in groups[0].jobs] == ["PTS-0005", "PTS-0004"]


def test_fr23_filters_combine_and_empty_area_means_no_area():
    found = [j["job_id"] for j in JOBS if matches(j, JobFilter(supplier="A", area="a"))]
    assert found == ["PTS-0003", "PTS-0004"]
    assert [j["job_id"] for j in JOBS if matches(j, JobFilter(area=""))] == ["PTS-0001"]
    assert [j for j in JOBS if matches(j, JobFilter(room="9999"))] == []
