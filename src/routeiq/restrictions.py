"""Conservative interpretation of supported OSM access and turn restrictions."""
from datetime import datetime
import re

DAYS = ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")
SCHEDULE = re.compile(r"(?:(Mo|Tu|We|Th|Fr|Sa|Su)(?:-(Mo|Tu|We|Th|Fr|Sa|Su))? )?"
                      r"(\d{2}):(\d{2})-(\d{2}):(\d{2})")
PUBLIC = {"yes", "designated", "permissive", "official"}
UNDIRECTED = {"no", "false", "0"}
FORWARD = {"yes", "true", "1"}
BACKWARD = {"-1", "reverse"}


def modes(vehicle):
    mode = vehicle.access_mode or ("hgv" if vehicle.commercial else "motorcar")
    return (mode, "motor_vehicle", "vehicle")


def parse_departure(value):
    if value is None:
        return None
    try:
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?", value):
            raise ValueError("Expected a local timestamp without offset")
        return datetime.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise ValueError("Departure must be an ISO date and local time") from error


def schedule_matches(condition, departure):
    match = SCHEDULE.fullmatch(condition.strip().removeprefix("(").removesuffix(")").strip())
    if not match or departure is None:
        return None
    first, last, h1, m1, h2, m2 = match.groups()
    h1, m1, h2, m2 = map(int, (h1, m1, h2, m2))
    if h1 > 23 or h2 > 24 or m1 > 59 or m2 > 59 or (h2 == 24 and m2):
        return None
    start, end = h1 * 60 + m1, h2 * 60 + m2
    if start == end:
        return None
    day = departure.weekday()
    minute = departure.hour * 60 + departure.minute
    if start > end:
        if minute < end:
            day = (day - 1) % 7
        active = minute >= start or minute < end
    else:
        active = start <= minute < end
    if first:
        begin, finish = DAYS.index(first), DAYS.index(last or first)
        active &= (day - begin) % 7 <= (finish - begin) % 7
    return active


def possibilities(tags, keys, departure, default=None):
    """Return all potentially effective values, in descending specificity.

    A supported active mode-specific rule overrides generic tags. Unresolved
    alternatives are retained so callers can enforce the most restrictive case.
    """
    candidates = set()
    for key in keys:
        conditional = tags.get(key + ":conditional")
        if conditional:
            active = set()
            for clause in conditional.split(";"):
                value, separator, expression = clause.partition("@")
                result = schedule_matches(expression, departure) if separator else None
                value = value.strip().lower() if separator and value.strip() else "__unknown__"
                if result is True:
                    active.add(value)
                elif result is None:
                    candidates.add(value)
            if active:
                return candidates | active
        static = tags.get(key)
        if static is not None:
            return candidates | {static.strip().lower()}
    return candidates | {default}


def default_direction(tags):
    return "yes" if (tags.get("highway") == "motorway"
                     or tags.get("junction") == "roundabout") else "no"


def direction_allowed(edge, vehicle, departure):
    if edge.direction is None:
        return True
    keys = tuple("oneway:" + mode for mode in modes(vehicle)) + ("oneway",)
    possible = possibilities(edge.tags, keys, departure, default_direction(edge.tags))
    permitted = UNDIRECTED | (FORWARD if edge.direction == "forward" else BACKWARD)
    return possible <= permitted


def access_allowed(tags, vehicle, departure):
    values = possibilities(tags, (*modes(vehicle), "access"), departure)
    return all(value is None or all(token.strip() in PUBLIC for token in value.split(";"))
               for value in values)


def turn_allowed(restriction, incoming, outgoing, vehicle, departure):
    if incoming.way_id != restriction.from_way:
        return True
    tags = restriction.tags
    keys = tuple("restriction:" + mode for mode in modes(vehicle))
    if not set(modes(vehicle)).intersection({m.strip() for m in tags.get("except", "").split(";")}):
        keys += ("restriction",)
    values = possibilities(tags, keys, departure)
    for value in values:
        if value in {None, "none", "no"}:
            continue
        matches = outgoing.way_id == restriction.to_way
        if restriction.from_way == restriction.to_way:
            if value.endswith("u_turn"):
                matches &= outgoing.target == incoming.origin
            elif value.endswith("straight_on"):
                matches &= outgoing.target != incoming.origin
        if value.startswith("only_"):
            if not matches:
                return False
        elif matches:
            return False
    return True
