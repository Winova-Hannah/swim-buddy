from types import SimpleNamespace

from app.matching import find_buddies, find_travel_buddies


def person(id, city="Chennai", country="IN", level=2, times=("we_morning",), goal="fitness",
           gender="", pref="any", name=None):
    return SimpleNamespace(id=id, name=name or f"P{id}", city=city, country=country, level=level,
                           free_times=list(times), goal=goal, gender=gender, buddy_pref=pref)


def test_local_needs_same_city_and_shared_time():
    me = person(1)
    same = person(2)
    other_city = person(3, city="Madurai")
    no_time = person(4, times=("wd_evening",))
    assert find_buddies(me, [same, other_city, no_time], "local") == [same]


def test_city_match_ignores_case_and_spaces():
    me = person(1, city="Chennai")
    assert find_buddies(me, [person(2, city=" chennai ")], "local")


def test_level_gap_over_one_is_excluded():
    me = person(1, level=2)
    assert find_buddies(me, [person(2, level=4)], "local") == []


def test_global_matches_goal_anywhere_and_prefers_other_countries():
    me = person(1, goal="social")
    home = person(2, goal="social", name="Home")
    abroad = person(3, country="ES", city="Madrid", goal="social", times=("wd_evening",), name="Abroad")
    wrong_goal = person(4, country="MY", goal="distance")
    assert find_buddies(me, [home, abroad, wrong_goal], "global") == [abroad, home]


def test_buddy_preferences_respected_both_ways():
    me = person(1, gender="woman", pref="women")
    man = person(2, gender="man")
    woman = person(3, gender="woman")
    assert find_buddies(me, [man, woman], "local") == [woman]
    picky_man = person(4, gender="man", pref="men")
    assert find_buddies(person(5, gender="woman"), [picky_man], "local") == []


def test_travel_finds_people_in_destination():
    me = person(1)
    kl = person(2, city="Kuala Lumpur", country="MY", times=("wd_evening",), level=5)
    assert find_travel_buddies(me, [kl, person(3)], "kuala lumpur", "MY") == [kl]


def test_never_matches_yourself():
    me = person(1)
    assert find_buddies(me, [me], "local") == []
