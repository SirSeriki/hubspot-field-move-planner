"""Finds how each workflow uses a field. Works on the JSON that HubSpot's workflows API returns."""

import re
from dataclasses import dataclass

WRITE, TRIGGER, READ, CODE = "writes", "starts on", "reads", "code"
SET_PROPERTY = "0-5"
IGNORED = {"name", "description"}  # a title can mention a field without using it


@dataclass(frozen=True)
class Use:
    kind: str
    where: str


def scan(flow: dict, field: str) -> list[Use]:
    word = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(field)}(?![A-Za-z0-9_])")
    return list(_walk(flow, word, "", sets_property=False))


def _walk(node, word, path, sets_property):
    if isinstance(node, list):
        for i, item in enumerate(node):
            yield from _walk(item, word, f"{path}[{i}]", sets_property)
    elif isinstance(node, dict):
        sets_property = sets_property or node.get("actionTypeId") == SET_PROPERTY
        for key, value in node.items():
            here = f"{path}.{key}" if path else key
            if not isinstance(value, str):
                yield from _walk(value, word, here, sets_property)
            elif key in IGNORED or not word.search(value):
                continue
            elif key == "sourceCode":
                yield Use(CODE, here)
            elif key == "property_name" and sets_property:
                yield Use(WRITE, here)
            elif here.startswith("enrollmentCriteria"):
                yield Use(TRIGGER, here)
            else:
                yield Use(READ, here)
