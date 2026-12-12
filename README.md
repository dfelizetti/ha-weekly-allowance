# Weekly Allowance for Home Assistant

A custom integration to pay a kid's weekly allowance based on daily tasks, shared between parents through the Home Assistant app. Installable through HACS.

## How it works

* The full weekly amount (for example R$20) is paid when every task is done.
* Each completed task is worth the same: `amount = full_amount × done / possible`, always **rounded up to the next 0.50**.
* Every day at 00:05 the tasks that apply to that day go into the child's **Week** to do list (for example `Fri 12/12: Make the bed`). Past days can still be checked off.
* On the closing day and time, the selected phones get a summary with two buttons: **Paid** (records the payment and clears the week) and **Review** (opens the week list so you can fix things first).
* Everything is configured from the UI: tasks and their days, full amount, closing day and time, daily reminder and who gets notified.
* One integration entry per child, so more kids are supported.

Item names and notifications follow the Home Assistant language (Portuguese or English).

## Installation

### HACS

1. HACS > three dots menu > Custom repositories.
2. Repository: `https://github.com/dfelizetti/ha-weekly-allowance`, type **Integration**.
3. Search for *Weekly Allowance*, download it and restart Home Assistant.

### Manual

Copy `custom_components/weekly_allowance` into the `custom_components` folder of your Home Assistant config and restart.

## Setup

1. Settings > Devices & services > Add integration > **Weekly Allowance**.
2. Enter the child's name and the full weekly amount.
3. Open the integration and press **Configure**:
   * **Settings**: amount, closing day and time, daily reminder, phones to notify (pick the `notify.mobile_app_*` services).
   * **Add a task**: name and the days it applies.
   * **Remove tasks**.
4. Press the **Generate today's tasks** button on the child's device page, so today's tasks show up right away.

## Entities (per child)

| Entity | What it is |
|---|---|
| `todo` Week | Tasks of the current week. Check and uncheck them here. |
| `todo` History | One item per closed week, newest first. |
| `sensor` Current amount | Amount earned so far, with `done`, `possible` and `full_amount` attributes. |
| `sensor` Total paid | Sum of all closed weeks. |
| `button` Close week (paid) | Records the payment and clears the week. |
| `button` Generate today's tasks | Adds today's tasks now, without duplicates. |

The Week list also shows up in the built in **To do lists** panel, so no dashboard is required. An optional example is in `dashboard/example.yaml`.

## Behavior worth knowing

* **Nothing is cleared until someone presses Paid.** If nobody does, the week keeps accumulating until it is closed, from the notification or from the button.
* **Closed late?** The calculation uses everything in the week list. The amount never goes above the full amount.
* **Both parents pressed Paid?** The second press does nothing, because the week is already empty.
* **Home Assistant was off at midnight?** The day's tasks are generated when it starts again, without duplicates.
* **Task added or removed mid week?** New tasks apply from the next day (or right away with the button). Items already generated are kept.

## Development

```bash
pip install -r requirements_test.txt
pytest
```

CI runs the HACS validation, hassfest and the tests on every pull request.
