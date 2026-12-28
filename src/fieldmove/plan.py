"""Puts the workflows in an order that keeps live ones working while the field moves."""

from dataclasses import dataclass

from .scan import CODE, READ, TRIGGER, WRITE, Use, scan

STEPS = {
    1: "Read the code by hand. The tool can't tell whether it reads or writes the field",
    2: "Write to both the old and the new field, then copy existing values across",
    3: "Switch to reading the new field",
    4: "Switch the start condition, and check who would be enrolled before turning it on",
    5: "Turned off. Delete it, or update it last",
}


@dataclass(frozen=True)
class Item:
    step: int
    flow_id: str
    name: str
    uses: tuple[Use, ...]


def make_plan(flows: list[dict], field: str) -> list[Item]:
    items = []
    for flow in flows:
        uses = scan(flow, field)
        if not uses:
            continue
        kinds = {u.kind for u in uses}
        if not flow.get("isEnabled"):
            steps = {5}
        else:
            # One workflow can need more than one step, such as writing first and reading later.
            steps = {
                step
                for step, kind in ((1, CODE), (2, WRITE), (3, READ), (4, TRIGGER))
                if kind in kinds
            }
        items += [
            Item(step, str(flow["id"]), flow.get("name") or "Untitled", tuple(uses))
            for step in steps
        ]
    return sorted(items, key=lambda i: (i.step, i.name))


def live_uses(flows: list[dict], field: str) -> list[dict]:
    return [f for f in flows if f.get("isEnabled") and scan(f, field)]
