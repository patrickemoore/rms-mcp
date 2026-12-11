"""Pick arguments for any tool from its input schema, aimed at records full of planted PII.

Filling arguments from the schema keeps the leak suite honest as tools are added or renamed: a new
tool is exercised without anyone remembering to add it here.
"""

from typing import Any

WEEK_START, WEEK_END, DAY = "2026-03-01", "2026-03-08", "2026-03-04"
RESERVATIONS = [1001, 1002, 1004, 1006, 1008]
START_WORDS = ("from", "start", "since", "begin")
END_WORDS = ("to", "end", "until")
TARGETED = ("property", "reservation", "date", "day", "from", "to", "start", "end", "query")


def _date(name: str) -> str:
    words = set(name.lower().split("_"))
    if words & set(START_WORDS):
        return WEEK_START
    return WEEK_END if words & set(END_WORDS) else DAY


def _array(name: str) -> list[Any]:
    return [1, 2] if "propert" in name else RESERVATIONS


def _value(name: str, schema: dict[str, Any]) -> Any:
    kinds = {schema.get("type"), *(s.get("type") for s in schema.get("anyOf", []))}
    if "enum" in schema:
        return "arrive" if "arrive" in schema["enum"] else schema["enum"][0]
    if "array" in kinds:
        return _array(name)
    if "propert" in name:
        return 1
    if "reservation" in name or name == "id":
        return (
            str(RESERVATIONS[0])
            if "string" in kinds and "integer" not in kinds
            else RESERVATIONS[0]
        )
    if name == "query":
        return str(RESERVATIONS[0])
    return _date(name) if "string" in kinds else None


def arguments_for(input_schema: dict[str, Any]) -> dict[str, Any]:
    """Arguments for every required parameter and each optional one that narrows to fake records."""
    required = set(input_schema.get("required", []))
    chosen: dict[str, Any] = {}
    for name, schema in input_schema.get("properties", {}).items():
        if name in required or any(word in name.lower() for word in TARGETED):
            value = _value(name, schema)
            if value is not None:
                chosen[name] = value
    return chosen
