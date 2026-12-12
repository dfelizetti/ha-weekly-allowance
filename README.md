# Weekly allowance for Home Assistant

Track a kid's weekly allowance based on daily tasks, shared between parents through the Home Assistant app.

## How it works

* The full weekly amount (for example R$20) is paid when every task is done.
* Each completed task is worth the same: `amount = full_amount × done / possible`, always **rounded up to the next R$0.50**.
* Every day at 00:05 the tasks that apply to that day are copied from the task list into the week list (for example `Sex 12/12: Arrumar a cama`). Past days can still be checked off.
* On the closing day and time, the phones get a summary with two buttons: **Pago** (records the payment and clears the week) and **Revisar** (opens the dashboard so you can fix things first).
* Everything is configured from the UI: tasks, the days each task applies, full amount, closing day and time, reminder, and who gets notified.

> The entity names, list names, notification texts and weekday codes are in Portuguese. The package depends on them, so use them exactly as written below.

## Installation

1. **Create the lists** in Settings > Devices & services > Add integration > *Local To do*, one at a time, with these exact names:
   * `Mesada tarefas` (task setup)
   * `Mesada semana` (current week, filled automatically)
   * `Mesada historico` (payment history; no accent, so the entity is `todo.mesada_historico`)
2. **Enable packages** in `configuration.yaml`, if not enabled yet:
   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```
3. **Copy** `packages/mesada.yaml` into the `packages/` folder of your Home Assistant config.
4. Developer tools > Check configuration, then **restart**.
5. **Create the dashboard**: Settings > Dashboards > Add dashboard > New dashboard from scratch, with URL `mesada` (the Revisar button opens `/mesada/semana`). Then Edit > Raw configuration editor > paste `dashboard/mesada.yaml`.
6. **Configure** in the *Configurar* tab of the dashboard:
   * Weekly amount: `20`
   * Closing day and time
   * Notify: `notify.mobile_app_phone_1,notify.mobile_app_phone_2` (find the names in Developer tools > Actions, searching for `notify.mobile_app`)
   * Reminder: turn it on and pick a time, if you want it
7. **Add the tasks** and tap *Gerar tarefas de hoje* (generate today's tasks).

## Task setup

Each item in `Mesada tarefas` is a task. The item description holds the days it applies, as comma separated weekday codes:

| Code | Day |
|---|---|
| `seg` | Monday |
| `ter` | Tuesday |
| `qua` | Wednesday |
| `qui` | Thursday |
| `sex` | Friday |
| `sab` | Saturday |
| `dom` | Sunday |

An empty description, or `todos`, means every day.

| Task (item) | Description | Applies on |
|---|---|---|
| Arrumar a cama | *(empty)* | every day |
| Lição de casa | `seg,ter,qua,qui,sex` | weekdays |
| Ajudar na louça | `sab,dom` | weekends |

Marking a task as completed in `Mesada tarefas` pauses it. New or edited tasks apply from the next day, or right away with the *Gerar tarefas de hoje* button.

## Behavior worth knowing

* **Nothing is cleared until someone taps Pago.** If nobody does, the week keeps accumulating until it is closed, from the notification or from the button on the dashboard.
* **Closed late?** The calculation uses everything in the week list. The amount never goes above the full amount.
* **Both parents tapped Pago?** The second tap does nothing, because the week list is already empty.
* **Home Assistant was off at midnight?** The day's tasks are generated when it starts again, without duplicates.
* **Helper values** (amount, day, time, notify) start empty or at their minimum after installation. Set them in step 6.

## Files

* `packages/mesada.yaml`: helpers, scripts, sensor and automations
* `dashboard/mesada.yaml`: dashboard with the Semana, Configurar and Histórico tabs
