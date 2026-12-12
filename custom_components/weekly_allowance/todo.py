"""To-do lists: the current week (checkable) and the payment history (read only)."""

from __future__ import annotations

from datetime import date

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AllowanceConfigEntry
from .entity import AllowanceEntity
from .manager import WEEK_TODO_UNIQUE_SUFFIX


async def async_setup_entry(
    hass: HomeAssistant, entry: AllowanceConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    manager = entry.runtime_data
    async_add_entities([WeekTodoList(manager, WEEK_TODO_UNIQUE_SUFFIX), HistoryTodoList(manager, "history")])


class WeekTodoList(AllowanceEntity, TodoListEntity):
    """Tasks of the current week. Parents only check and uncheck; items come from the task setup."""

    _attr_supported_features = TodoListEntityFeature.UPDATE_TODO_ITEM

    @property
    def todo_items(self) -> list[TodoItem]:
        return [
            TodoItem(
                uid=item["uid"],
                summary=item["summary"],
                status=TodoItemStatus(item["status"]),
                due=date.fromisoformat(item["due"]),
            )
            for item in self.manager.week_items
        ]

    async def async_update_todo_item(self, item: TodoItem) -> None:
        await self.manager.async_set_item_status(item.uid, str(item.status))


class HistoryTodoList(AllowanceEntity, TodoListEntity):
    """One completed item per closed week, newest first."""

    @property
    def todo_items(self) -> list[TodoItem]:
        return [
            TodoItem(uid=entry["uid"], summary=entry["summary"], status=TodoItemStatus.COMPLETED)
            for entry in reversed(self.manager.history)
        ]
