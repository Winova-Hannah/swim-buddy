"""Countries are stored as 2-letter ISO codes (IN, MY, ES...), the world standard.
That keeps data clean in any language and works with maps and flags later."""
import pycountry

COUNTRIES = sorted(((c.alpha_2, c.name) for c in pycountry.countries), key=lambda x: x[1])
_NAMES = dict(COUNTRIES)


def country_name(code):
    return _NAMES.get(code or "", code or "")


def is_valid_country(code):
    return code in _NAMES
