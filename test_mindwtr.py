"""Offline integration tests with real HA entity classes."""
from dataclasses import replace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, MagicMock

from custom_components.mindwtr.api import Client, Unauthorized, ApiError, base_url
from custom_components.mindwtr.todo import MindwtrList, TodoItemStatus, TodoItem


class TestList(IsolatedAsyncioTestCase):
    def setUp(self):
        self.session = Mock()
        self.client = Client(self.session, "https://example.org/", "test")
        self.coordinator = Mock(client=self.client, async_request_refresh=AsyncMock())
        self.task = dict(id="abc", title="Test", status="next", dueDate="2026-12-13",
                         description="Note")
        self.coordinator.data = {"abc": self.task}
        self.entity = MindwtrList(self.coordinator, "test")

    def reply(self, body, status=200):
        context = MagicMock()
        context.__aenter__.return_value = Mock(status=status, json=AsyncMock(return_value=body))
        return context

    async def test_pages(self):
        self.session.request.side_effect = [
            self.reply(dict(tasks=[self.task], total=2)),
            self.reply(dict(tasks=[dict(self.task, id="b", status="done")], total=2))]
        self.assertEqual(set(await self.client.tasks()), {"abc","b"})
        self.assertEqual(self.session.request.call_args.kwargs["params"]["offset"], 1)

    async def test_complete(self):
        self.session.request.return_value = self.reply({})
        item = self.entity.todo_items[0]
        self.assertEqual(item.due.isoformat(), "2026-12-13")
        await self.entity.async_update_todo_item(replace(item, status=TodoItemStatus.COMPLETED))
        call = self.session.request.call_args
        self.assertEqual(call.args, ("POST", "https://example.org/v1/tasks/abc/complete"))
        self.coordinator.async_request_refresh.assert_awaited_once()

    async def test_create(self):
        self.session.request.return_value = self.reply({}, 201)
        await self.entity.async_create_todo_item(TodoItem(summary="New"))
        self.assertEqual(self.session.request.call_args.kwargs["json"],
                         {"title":"New", "props":{"status":"inbox"}})

    async def test_edit(self):
        self.session.request.return_value = self.reply({})
        await self.entity.async_update_todo_item(replace(self.entity.todo_items[0], summary="Edit"))
        self.assertEqual(self.session.request.call_args.kwargs["json"], {"title":"Edit"})

    async def test_auth(self):
        self.session.request.return_value = self.reply({}, 401)
        with self.assertRaises(Unauthorized):
            await self.client.tasks()

    async def test_redirect(self):
        self.session.request.return_value = self.reply({}, 302)
        with self.assertRaises(ApiError):
            await self.client.tasks()
        self.assertFalse(self.session.request.call_args.kwargs["allow_redirects"])
        with self.assertRaises(ValueError):
            base_url("http://example.org")

    async def test_date_routes(self):
        self.session.request.return_value = self.reply({}, 201)
        item = self.entity.todo_items[0]
        for key, expected in [("open", "next"), ("waiting", "waiting"), ("inbox", "inbox")]:
            entity = MindwtrList(self.coordinator, "a", "Privat", key)
            await entity.async_create_todo_item(item)
            self.assertEqual(self.session.request.call_args.kwargs["json"]["props"]["status"], expected)

    async def test_later_due(self):
        self.session.request.return_value = self.reply({})
        item = self.entity.todo_items[0]
        self.task.pop("dueDate")
        for status, expected in [("inbox","next"), ("waiting",None)]:
            self.task["status"] = status
            await self.entity.async_update_todo_item(item)
            self.assertEqual(self.session.request.call_args.kwargs["json"].get("status"), expected)

    async def test_accounts(self):
        from custom_components.mindwtr.config_flow import MindwtrFlow
        from unittest.mock import patch
        existing = Mock(title="Privat",entry_id="a",data={"url":"https://example.org","token":"one"})
        flow = MindwtrFlow()
        flow.hass = Mock()
        flow._async_current_entries = Mock(return_value=[existing])
        with patch("custom_components.mindwtr.config_flow.async_get_clientsession"), patch.object(Client,"tasks",return_value={}):
            result = await flow.async_step_user(dict(existing.data,name="Arbeit",token="two"))
            self.assertEqual(result["title"],"Arbeit")
            self.assertTrue(flow._duplicate_name("privat"))
            self.assertFalse(flow._duplicate_name("Privat","a"))

    async def test_lists(self):
        from custom_components.mindwtr import LISTS
        lists = {k:MindwtrList(self.coordinator,"a","Privat",k) for k in LISTS}
        for status in set(LISTS)-{"open"}:
            self.task["status"] = status
            self.assertEqual({k for k,v in lists.items() if v.todo_items},
                             {status} if status=="done" else {"open",status})
        self.assertEqual(lists["next"].name, "Mindwtr Privat Nächstes")
        self.assertNotEqual(lists["next"].unique_id, MindwtrList(self.coordinator,"b","Arbeit","next").unique_id)

    async def test_move(self):
        self.session.request.return_value = self.reply({})
        await self.entity.async_set_status("abc","waiting")
        self.assertEqual(self.session.request.call_args.kwargs["json"], {"status":"waiting"})
