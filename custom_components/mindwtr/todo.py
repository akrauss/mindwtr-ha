"""Status lists per Mindwtr account."""
from datetime import date, datetime

from homeassistant.components.todo import (
    TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature as Feature,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import LISTS
from .api import ApiError


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([
        MindwtrList(entry.runtime_data, entry.entry_id, entry.title, key)
        for key in LISTS
    ])


def parse_due(value):
    if not value:
        return None
    try:
        if len(value) == 10:
            return date.fromisoformat(value)
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)
    except (TypeError, ValueError):
        return None


def as_item(task):
    return TodoItem(uid=task["id"], summary=task["title"],
                    status=(TodoItemStatus.COMPLETED if task.get("status") == "done"
                            else TodoItemStatus.NEEDS_ACTION),
                    description=task.get("description"),
                    due=parse_due(task.get("dueDate")))


class MindwtrList(CoordinatorEntity, TodoListEntity):
    _attr_supported_features = (
        Feature.CREATE_TODO_ITEM | Feature.UPDATE_TODO_ITEM |
        Feature.SET_DUE_DATE_ON_ITEM | Feature.SET_DUE_DATETIME_ON_ITEM |
        Feature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, coordinator, unique_id, name="Mindwtr", key="open"):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = unique_id if key == "open" else f"{unique_id}_{key}"
        prefix = name if name.lower().startswith("mindwtr") else f"Mindwtr {name}"
        self._attr_name = f"{prefix} {LISTS[key]}"
        if key == "done":
            self._attr_supported_features &= ~Feature.CREATE_TODO_ITEM

    def _matches(self, task):
        status = task.get("status", "inbox")
        return status != "done" if self.key == "open" else status == self.key

    async def async_set_status(self, uid, status):
        task = self.coordinator.data.get(uid)
        if not task or not self._matches(task):
            raise HomeAssistantError("Task not found in this list")
        if status != task.get("status"):
            await self._write(self.coordinator.client.update(uid, {"status": status}))

    @property
    def todo_items(self):
        return [as_item(t) for t in self.coordinator.data.values() if self._matches(t)]

    async def _write(self, operation):
        try:
            await operation
        except ApiError as err:
            raise HomeAssistantError(f"Mindwtr: {err}") from err
        finally:
            await self.coordinator.async_request_refresh()

    async def async_create_todo_item(self, item):
        if self.key == "done":
            raise HomeAssistantError("Create tasks in an open list")
        status = self.key if self.key != "open" else ("next" if item.due else "inbox")
        props = {"status": status}
        if item.due:
            props["dueDate"] = item.due.isoformat()
        if item.description:
            props["description"] = item.description
        await self._write(self.coordinator.client.create(item.summary, props))

    async def async_update_todo_item(self, item):
        task = self.coordinator.data.get(item.uid)
        if task is None or not self._matches(task):
            raise HomeAssistantError("Mindwtr task no longer available")
        old = as_item(task)
        changes = {}
        if item.summary and item.summary != old.summary:
            changes["title"] = item.summary
        if item.description != old.description:
            changes["description"] = item.description or ""
        if item.due != old.due:
            changes["dueDate"] = item.due.isoformat() if item.due else None
            if self.key == "open" and task.get("status") == "inbox" and not old.due and item.due:
                changes["status"] = "next"
        if old.status == TodoItemStatus.COMPLETED and item.status == TodoItemStatus.NEEDS_ACTION:
            changes["status"] = "next" if item.due else "inbox"
        elif old.status != item.status and item.status == TodoItemStatus.COMPLETED:
            changes["status"] = "done"
        await self._write(self.coordinator.client.update(item.uid, changes))
