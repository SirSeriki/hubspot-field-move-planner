"""120 made-up workflows with known uses of one field."""

import random

from .plan import STEPS, make_plan
from .scan import CODE, READ, TRIGGER, WRITE

FIELD = "coaching_tier"


def condition(field):
    operation = {"operator": "IS_EQUAL_TO", "value": "Gold"}
    return {"filters": [{"filterType": "PROPERTY", "property": field, "operation": operation}]}


def make_flow(number, kinds, enabled):
    """`kinds` lists how this workflow uses the field."""
    other = f"{FIELD}_history"  # a near match that must not be counted
    actions = [
        {"actionTypeId": "0-5", "fields": {"property_name": other, "value": {"staticValue": "x"}}}
    ]
    if WRITE in kinds:
        value = {"staticValue": "Gold"}
        actions.append({"actionTypeId": "0-5", "fields": {"property_name": FIELD, "value": value}})
    if READ in kinds:
        actions.append(
            {"type": "LIST_BRANCH", "listBranches": [{"filterBranch": condition(FIELD)}]}
        )
    if CODE in kinds:
        code = f"exports.main = async (e, cb) => cb({{outputFields: {{t: e.inputFields.{FIELD}}}}})"
        actions.append({"type": "CUSTOM_CODE", "sourceCode": code})
    return {
        "id": str(1000 + number),
        "name": f"Example workflow {number} (mentions {FIELD})",
        "isEnabled": enabled,
        "actions": actions,
        "enrollmentCriteria": {
            "listFilterBranch": {
                "filterBranches": [condition(FIELD if TRIGGER in kinds else "city")]
            }
        },
    }


def build(count=120, seed=3):
    rng = random.Random(seed)
    flows, truth = [], {}
    for n in range(count):
        kinds = {k for k in (WRITE, TRIGGER, READ, CODE) if rng.random() < 0.15}
        flow = make_flow(n, kinds, rng.random() < 0.8)
        flows.append(flow)
        truth[flow["id"]] = kinds
    return flows, truth


def print_plan(plan, total):
    flows = {i.flow_id: i.uses for i in plan}
    print(f"Workflows checked: {total}")
    print(f"Workflows using the field: {len(flows)}")
    print(f"Places it is used: {sum(len(u) for u in flows.values())}\n")
    for step, text in STEPS.items():
        print(f"Step {step}: {sum(i.step == step for i in plan):>3} workflows. {text}.")


def run():
    flows, truth = build()
    plan = make_plan(flows, FIELD)
    print(f"Made-up data. Field being moved: {FIELD}\n")
    print_plan(plan, len(flows))
    found = {i.flow_id: {u.kind for u in i.uses} for i in plan}
    expected = {k: v for k, v in truth.items() if v}
    print(f"\nCheck: matches the known answers: {found == expected}")
    return found, expected
