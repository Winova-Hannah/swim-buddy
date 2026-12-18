"""Buddy matching rules, kept separate from the web pages.

This is the part you will improve over time (for example with AI ranking).
Because it is a plain function that takes swimmers in and gives a ranked list
out, you can replace how it scores people without touching any page.
"""


def _norm(text):
    return (text or "").strip().lower()


def _prefs_allow(a, b):
    """Both people's buddy preferences must allow each other."""
    def allows(viewer, other):
        if viewer.buddy_pref == "women":
            return other.gender == "woman"
        if viewer.buddy_pref == "men":
            return other.gender == "man"
        return True
    return allows(a, b) and allows(b, a)


def score(me, other, mode):
    """Return a score (higher = better match), or None if they don't match."""
    if other.id == me.id or not _prefs_allow(me, other):
        return None
    level_gap = abs((other.level or 0) - (me.level or 0))
    if level_gap > 1:
        return None

    shared_times = set(me.free_times or []) & set(other.free_times or [])
    points = 10 - level_gap * 3

    if mode == "local":
        if _norm(other.city) != _norm(me.city) or other.country != me.country:
            return None
        if not shared_times:
            return None
        points += len(shared_times) * 2
    elif mode == "global":
        # Anywhere in the world: match on goal. Other countries rank higher,
        # because meeting the world is the point of global mode.
        if other.goal != me.goal:
            return None
        if other.country != me.country:
            points += 3
    else:
        raise ValueError(f"Unknown mode: {mode}")

    if other.goal == me.goal:
        points += 2
    return points


def find_buddies(me, swimmers, mode="local", limit=50):
    scored = []
    for other in swimmers:
        s = score(me, other, mode)
        if s is not None:
            scored.append((s, other))
    scored.sort(key=lambda pair: (-pair[0], pair[1].name.lower()))
    return [other for _, other in scored[:limit]]


def find_travel_buddies(me, swimmers, city, country, limit=50):
    """Swimmers in a city you are visiting. Times don't need to match."""
    results = []
    for other in swimmers:
        if other.id == me.id or not _prefs_allow(me, other):
            continue
        if _norm(other.city) == _norm(city) and other.country == country:
            results.append(other)
    results.sort(key=lambda o: (abs((o.level or 0) - (me.level or 0)), o.name.lower()))
    return results[:limit]
