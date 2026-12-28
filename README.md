# HubSpot field move planner

Moving a field from one place to another in HubSpot, such as from contact to company, breaks every workflow that still uses the old one. This finds each use and gives a safe order to change them, so live workflows keep running.

## See it run

No account needed. It checks 120 made-up workflows with known answers.

    pip install -e ".[dev]"
    fieldmove demo

    Workflows checked: 120
    Workflows using the field: 52
    Places it is used: 70

## The order

1. **Custom code.** Read it by hand. The tool can't tell whether code reads or writes the field.
2. **Workflows that write the field.** Make them write to both fields, then copy the existing values across.
3. **Workflows that read it.** Switch them to the new field, which now has the right values.
4. **Workflows that start on it.** These go last. Switching the start condition can enroll everyone who already has a value, and that could email thousands of people.
5. **Workflows that are turned off.** Delete them, or update them at the end.

## Use it on a HubSpot account

It only reads. Nothing in HubSpot is changed.

    fieldmove download                                # saves every workflow as JSON
    fieldmove plan coaching_tier                      # writes out/plan.csv

After the changes, check that nothing live was missed:

    fieldmove download --folder out/after
    fieldmove check coaching_tier --folder out/after

## Limits

- It covers workflows only. Check lists, forms, reports and emails in HubSpot before deleting a field.
- If a contact field and a company field share a name, both are found. The plan shows where each use is, so a person can tell them apart.

Contains no employer or client code or data.
