from __future__ import annotations

from app.integrations.intra42 import parsing

CORE = {"cursus_id": 21, "cursus": {"slug": "42cursus"}, "level": 7.421, "grade": "Member"}
PISCINE = {"cursus_id": 9, "cursus": {"slug": "c-piscine"}, "level": 3.0, "grade": "Pisciner"}


def _project(name, status, cursus=21, marked_at=None, mark=None):
    return {"status": status, "cursus_ids": [cursus], "marked_at": marked_at,
            "final_mark": mark, "validated?": bool(mark), "project": {"name": name}}


def test_common_core_wins_over_piscine():
    assert parsing.parse_cursus({"cursus_users": [PISCINE, CORE]}) == (7.42, "Member")
    assert parsing.parse_cursus({"cursus_users": [PISCINE]}) == (None, None)
    assert parsing.parse_cursus({}) == (None, None)


def test_projects_are_core_only_ongoing_then_newest():
    data = {
        "cursus_users": [CORE],
        "projects_users": [
            _project("libft", "finished", marked_at="2025-01-01", mark=125),
            _project("minishell", "in_progress"),
            _project("so_long", "finished", marked_at="2025-02-01"),
            _project("Exam Piscine", "finished", cursus=9),
            _project("pipex", "creating_group"),
        ],
    }
    projects = parsing.parse_projects(data)
    assert [p.name for p in projects] == ["minishell", "so_long", "libft", "pipex"]
    assert (projects[2].mark, projects[2].validated) == (125, True)
    assert parsing.parse_projects({"cursus_users": [PISCINE]}) == ()


def test_achievements_are_deduplicated():
    data = {"achievements": [{"name": "Welcome"}, {"name": "Welcome"}, {"name": "Rush"}, {}]}
    assert parsing.parse_achievements(data) == ("Welcome", "Rush")


def test_blackhole_active_fallen_and_graduated():
    def core(**kw):
        return {"cursus_users": [{"cursus": {"slug": "42cursus"}, **kw}]}

    past = "2020-01-01T00:00:00.000Z"
    at, fell = parsing.parse_blackhole(core(blackholed_at="2099-01-01T00:00:00Z"))
    assert at is not None and fell is False
    assert parsing.parse_blackhole(core(blackholed_at=past, end_at=past))[1] is True
    assert parsing.parse_blackhole(core(blackholed_at=past, end_at=past, grade="Member"))[1] is False
    assert parsing.parse_blackhole({}) == (None, False)


def test_campus_primary_name_and_all_ids():
    data = {
        "campus": [{"id": 1, "name": "Paris"}, {"id": 61, "name": "Roma"}],
        "campus_users": [{"campus_id": 61, "is_primary": True}, {"campus_id": 7}],
    }
    assert parsing.parse_campus(data) == ("Roma", frozenset({1, 7, 61}))
    assert parsing.parse_campus({}) == (None, frozenset())


def test_external_events_and_durations():
    assert parsing.event_is_internal("conference", "Cluster 1") is True
    assert parsing.event_is_internal("extern", "Cluster 1") is False
    assert parsing.event_is_internal("meet", "Via del Corso 1") is False
    assert parsing.parse_duration("01:02:03.5") == 3723
    assert parsing.parse_duration("nope") == 0
