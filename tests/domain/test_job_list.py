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
    ready = job("PTS-5", None, "2", date(2026, 12, 1), supplier="B") | {
        "material": date(2026, 11, 1),
        "welded": date(2026, 11, 2),
    }
    new = job("PTS-6", None, "1", date(2026, 12, 1)) | {"new_revision_mark": True}
    by_hand = job("PTS-7", None, "1", date(2026, 12, 1)) | {"closed_by_hand": True}
    jobs = (stopped, late, marked, closed, ready, new, by_hand)
    ids = lambda wanted: [j["job_id"] for j in jobs if matches(j, wanted, TODAY)]  # noqa: E731
    assert ids(JobFilter()) == ["PTS-1", "PTS-2", "PTS-3", "PTS-5", "PTS-6"]
    assert ids(JobFilter(include_closed=True)) == [f"PTS-{n}" for n in range(1, 8)]
    assert ids(JobFilter(action="stopped")) == ["PTS-1"]
    assert ids(JobFilter(action="ready")) == ["PTS-5"]
    assert ids(JobFilter(action="delayed")) == ["PTS-2"]
    assert ids(JobFilter(action="revision")) == ["PTS-3", "PTS-6"]
    assert ids(JobFilter(action="nonsense")) == []
    everything = {"stopped": 1, "ready": 1, "delayed": 1, "revision": 2}
    assert action_counts(jobs, JobFilter(action="stopped"), TODAY) == everything
    of_b = {"stopped": 0, "ready": 1, "delayed": 0, "revision": 0}
    assert action_counts(jobs, JobFilter(supplier="B"), TODAY) == of_b
    assert action_counts(jobs, JobFilter(include_closed=True), TODAY)["stopped"] == 2


def test_fr34_search_matches_part_of_four_fields_ignoring_case():
    jobs = (
        job("PTS-0001", None, "0101", date(2026, 12, 1)) | {"drawing_number": "DEMO-9"},
        job("PTS-0002", None, "A200", date(2026, 12, 1)) | {"comment": "Venter på ØVRE rør"},
    )
    found = lambda text: [  # noqa: E731
        j["job_id"] for j in jobs if matches(j, JobFilter(search=text), TODAY)
    ]
    assert found("øvre") == ["PTS-0002"]
    assert found("demo-9") == ["PTS-0001"]
    assert found(" a20 ") == ["PTS-0002"]
    assert found("0001") == ["PTS-0001"]
    assert found("") == ["PTS-0001", "PTS-0002"]
    assert found("finnes ikke") == []
    both = JobFilter(search="øvre", room="0101")  # each matches one job, together none
    assert [j["job_id"] for j in jobs if matches(j, both, TODAY)] == []
