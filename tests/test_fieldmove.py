import json

import pytest

from fieldmove import cli, demo
from fieldmove.plan import live_uses, make_plan
from fieldmove.scan import CODE, READ, TRIGGER, WRITE, scan


def kinds(flow, field="tier"):
    return [u.kind for u in scan(flow, field)]


def test_set_property_is_a_write():
    action = {"actionTypeId": "0-5", "fields": {"property_name": "tier", "value": {}}}
    assert kinds({"actions": [action]}) == [WRITE]


def test_copying_from_the_field_is_a_read():
    value = {"type": "OBJECT_PROPERTY", "propertyName": "tier"}
    action = {"actionTypeId": "0-5", "fields": {"property_name": "other", "value": value}}
    assert kinds({"actions": [action]}) == [READ]


def test_personalization_token_is_a_read():
    assert kinds({"actions": [{"fields": {"body": "Hi {{ contact.tier }}"}}]}) == [READ]


def test_enrollment_filter_is_a_trigger():
    flow = {"enrollmentCriteria": {"listFilterBranch": {"filters": [{"property": "tier"}]}}}
    assert kinds(flow) == [TRIGGER]


def test_code_is_flagged_for_a_person():
    assert kinds({"actions": [{"sourceCode": "const t = p['tier']"}]}) == [CODE]


@pytest.mark.parametrize("near", ["tier_old", "my_tier", "tier2"])
def test_near_matches_do_not_count(near):
    flow = {"actions": [{"property": near, "sourceCode": f"x.{near}"}]}
    assert kinds(flow) == []


def test_title_does_not_count():
    assert kinds({"name": "Set tier", "description": "tier"}) == []


def test_workflow_that_writes_and_reads_gets_both_steps():
    flow = demo.make_flow(1, {WRITE, READ}, True)
    assert [i.step for i in make_plan([flow], demo.FIELD)] == [2, 3]


def test_off_workflows_go_last_and_do_not_block_the_check():
    flow = demo.make_flow(1, {WRITE}, False)
    assert [i.step for i in make_plan([flow], demo.FIELD)] == [5]
    assert live_uses([flow], demo.FIELD) == []


def test_demo_matches_the_known_answers():
    found, expected = demo.run()
    assert found == expected


def test_plan_and_check_from_files(tmp_path):
    for n, use in enumerate([{WRITE}, {TRIGGER}, set()]):
        flow = demo.make_flow(n, use, True)
        (tmp_path / f"{n}.json").write_text(json.dumps(flow))
    out = tmp_path / "plan.csv"
    cli.main(["plan", demo.FIELD, "--folder", str(tmp_path), "--out", str(out)])
    assert len(out.read_text().splitlines()) == 3
    with pytest.raises(SystemExit) as stop:
        cli.main(["check", demo.FIELD, "--folder", str(tmp_path)])
    assert stop.value.code == 1


def test_download_follows_pages(tmp_path, monkeypatch):
    pages = {
        "/automation/v4/flows?limit=100": {
            "results": [{"id": "1"}],
            "paging": {"next": {"after": "n"}},
        },
        "/automation/v4/flows?limit=100&after=n": {"results": [{"id": "2"}]},
        "/automation/v4/flows/1": {"id": "1"},
        "/automation/v4/flows/2": {"id": "2"},
    }
    monkeypatch.setattr(cli, "request", lambda method, url, headers: pages[url])
    assert cli.download("t", tmp_path, base="") == 2
    assert (tmp_path / "2.json").exists()
