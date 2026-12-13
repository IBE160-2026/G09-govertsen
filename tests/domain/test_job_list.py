"""FR-23, AD-7: filtering, grouping and sorting the job list."""

from datetime import date

from pts.domain.job_list import JobFilter, action_counts, group_jobs, matches

TODAY = date(2026, 11, 27)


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
    found = [j["job_id"] for j in JOBS if matches(j, JobFilter(supplier="A", area="a"), TODAY)]
    assert found == ["PTS-0003", "PTS-0004"]
    assert [j["job_id"] for j in JOBS if matches(j, JobFilter(area=""), TODAY)] == ["PTS-0001"]
    assert [j for j in JOBS if matches(j, JobFilter(room="9999"), TODAY)] == []


def test_fr25_action_filters_counts_and_closed_jobs():
    stopped = job("PTS-1", None, "1", date(2026, 12, 1)) | {"stopped": True}
    late = job("PTS-2", None, "1", date(2026, 11, 1))
    marked = job("PTS-3", None, "1", date(2026, 12, 1)) | {"revision_mismatch_flag": True}
    closed = stopped | {"job_id": "PTS-4", "delivered_date": date(2026, 11, 20)}
    jobs = (stopped, late, marked, closed)
    ids = lambda wanted: [j["job_id"] for j in jobs if matches(j, wanted, TODAY)]  # noqa: E731
    assert ids(JobFilter()) == ["PTS-1", "PTS-2", "PTS-3"]
    assert ids(JobFilter(include_closed=True)) == ["PTS-1", "PTS-2", "PTS-3", "PTS-4"]
    assert ids(JobFilter(action="stopped")) == ["PTS-1"]
    assert ids(JobFilter(action="revision")) == ["PTS-3"]
    assert ids(JobFilter(action="nonsense")) == []
    assert action_counts(jobs, JobFilter(action="stopped"), TODAY) == {
        "stopped": 1,
        "ready": 0,
        "delayed": 1,
        "revision": 1,
    }
