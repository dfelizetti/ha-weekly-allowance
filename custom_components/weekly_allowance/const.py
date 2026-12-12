"""Constants for the Weekly Allowance integration."""

DOMAIN = "weekly_allowance"

STORAGE_VERSION = 1

CONF_CHILD_NAME = "child_name"
CONF_WEEKLY_AMOUNT = "weekly_amount"
CONF_CLOSING_WEEKDAY = "closing_weekday"
CONF_CLOSING_TIME = "closing_time"
CONF_REMINDER_ENABLED = "reminder_enabled"
CONF_REMINDER_TIME = "reminder_time"
CONF_NOTIFY_SERVICES = "notify_services"
CONF_TASKS = "tasks"

DEFAULT_WEEKLY_AMOUNT = 20.0
DEFAULT_CLOSING_WEEKDAY = "6"  # Sunday
DEFAULT_CLOSING_TIME = "19:00:00"
DEFAULT_REMINDER_TIME = "20:00:00"

DAILY_GENERATION_HOUR = 0
DAILY_GENERATION_MINUTE = 5

WEEKDAYS = ["0", "1", "2", "3", "4", "5", "6"]  # 0 = Monday, matches datetime.weekday()

NOTIFICATION_TAG_PREFIX = "weekly_allowance_closing"
PAY_ACTION_PREFIX = "WEEKLY_ALLOWANCE_PAY"

# Texts generated at runtime (item names and notifications). Entity and form texts live in translations/.
TEXTS = {
    "pt": {
        "weekdays": ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"],
        "closing_title": "Fechamento da mesada: {child}",
        "closing_message": "{done} de {possible} tarefas feitas. Mesada: {amount}",
        "pay_button": "Pago",
        "review_button": "Revisar",
        "paid_title": "Mesada paga: {child}",
        "paid_message": "Semana fechada: {amount} ({done} de {possible} tarefas).",
        "reminder_title": "Tarefas pendentes hoje: {child}",
        "history_item": "{date}: {amount} ({done} de {possible} tarefas)",
        "date_format": "%d/%m/%Y",
        "short_date_format": "%d/%m",
    },
    "en": {
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "closing_title": "Allowance closing: {child}",
        "closing_message": "{done} of {possible} tasks done. Allowance: {amount}",
        "pay_button": "Paid",
        "review_button": "Review",
        "paid_title": "Allowance paid: {child}",
        "paid_message": "Week closed: {amount} ({done} of {possible} tasks).",
        "reminder_title": "Pending tasks today: {child}",
        "history_item": "{date}: {amount} ({done} of {possible} tasks)",
        "date_format": "%Y-%m-%d",
        "short_date_format": "%m/%d",
    },
}
