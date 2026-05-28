"""Tests for WebhookForge storage engine."""

import json
import os
import tempfile
from pathlib import Path

import pytest

from webhookforge.core.models import (
    MessageStatus,
    RouteRule,
    WebhookEndpoint,
    WebhookMessage,
    WebhookMethod,
    WebhookStatus,
)
from webhookforge.core.storage import StorageEngine


@pytest.fixture
def storage(tmp_path):
    """Create a temporary storage engine."""
    path = str(tmp_path / "test_webhooks.json")
    return StorageEngine(storage_path=path, max_messages=100)


class TestEndpointCRUD:
    def test_add_and_get_endpoint(self, storage):
        ep = WebhookEndpoint(name="test", path="/hook/test")
        storage.add_endpoint(ep)
        retrieved = storage.get_endpoint(ep.id)
        assert retrieved is not None
        assert retrieved.name == "test"

    def test_get_endpoint_by_path(self, storage):
        ep = WebhookEndpoint(name="test", path="/hook/test")
        storage.add_endpoint(ep)
        found = storage.get_endpoint_by_path("/hook/test")
        assert found is not None
        assert found.id == ep.id

    def test_list_endpoints(self, storage):
        for i in range(3):
            storage.add_endpoint(WebhookEndpoint(name=f"ep{i}", path=f"/hook/test{i}"))
        eps = storage.list_endpoints()
        assert len(eps) == 3

    def test_list_endpoints_by_status(self, storage):
        ep1 = WebhookEndpoint(name="active", path="/hook/a", status=WebhookStatus.ACTIVE)
        ep2 = WebhookEndpoint(name="inactive", path="/hook/b", status=WebhookStatus.INACTIVE)
        storage.add_endpoint(ep1)
        storage.add_endpoint(ep2)
        active = storage.list_endpoints(status="active")
        assert len(active) == 1
        assert active[0].name == "active"

    def test_update_endpoint(self, storage):
        ep = WebhookEndpoint(name="test", path="/hook/test")
        storage.add_endpoint(ep)
        updated = storage.update_endpoint(ep.id, name="updated", request_count=5)
        assert updated.name == "updated"
        assert updated.request_count == 5

    def test_delete_endpoint(self, storage):
        ep = WebhookEndpoint(name="test", path="/hook/test")
        storage.add_endpoint(ep)
        assert storage.delete_endpoint(ep.id) is True
        assert storage.get_endpoint(ep.id) is None

    def test_delete_endpoint_removes_routes(self, storage):
        ep = WebhookEndpoint(name="test", path="/hook/test")
        storage.add_endpoint(ep)
        route = RouteRule(name="r1", source_endpoint=ep.id, target_url="https://example.com")
        storage.add_route(route)
        storage.delete_endpoint(ep.id)
        assert storage.get_route(route.id) is None


class TestRouteCRUD:
    def test_add_and_get_route(self, storage):
        ep = WebhookEndpoint(name="test", path="/hook/test")
        storage.add_endpoint(ep)
        route = RouteRule(name="forward", source_endpoint=ep.id, target_url="https://example.com")
        storage.add_route(route)
        retrieved = storage.get_route(route.id)
        assert retrieved is not None
        assert retrieved.target_url == "https://example.com"

    def test_list_routes_by_endpoint(self, storage):
        ep1 = WebhookEndpoint(name="ep1", path="/hook/a")
        ep2 = WebhookEndpoint(name="ep2", path="/hook/b")
        storage.add_endpoint(ep1)
        storage.add_endpoint(ep2)
        storage.add_route(RouteRule(name="r1", source_endpoint=ep1.id, target_url="https://a.com"))
        storage.add_route(RouteRule(name="r2", source_endpoint=ep1.id, target_url="https://b.com"))
        storage.add_route(RouteRule(name="r3", source_endpoint=ep2.id, target_url="https://c.com"))
        routes = storage.list_routes(endpoint_id=ep1.id)
        assert len(routes) == 2

    def test_route_condition_matching(self, storage):
        ep = WebhookEndpoint(name="test", path="/hook/test")
        storage.add_endpoint(ep)

        always_route = RouteRule(name="always", source_endpoint=ep.id, target_url="https://always.com", condition_type="always")
        header_route = RouteRule(name="header", source_endpoint=ep.id, target_url="https://header.com", condition_type="header_match", condition_value="X-Event=push")
        storage.add_route(always_route)
        storage.add_route(header_route)

        msg = WebhookMessage(endpoint_id=ep.id, headers={"X-Event": "push"})
        matching = storage.get_matching_routes(ep.id, msg)
        assert len(matching) == 2

        msg2 = WebhookMessage(endpoint_id=ep.id, headers={"X-Event": "pull"})
        matching2 = storage.get_matching_routes(ep.id, msg2)
        assert len(matching2) == 1
        assert matching2[0].name == "always"


class TestMessageStorage:
    def test_add_and_get_message(self, storage):
        msg = WebhookMessage(endpoint_id="ep1", method="POST", body={"test": True})
        storage.add_message(msg)
        retrieved = storage.get_message(msg.id)
        assert retrieved is not None
        assert retrieved.content_hash != ""

    def test_list_messages(self, storage):
        for i in range(5):
            storage.add_message(WebhookMessage(endpoint_id="ep1", body={"i": i}))
        msgs = storage.list_messages(limit=3)
        assert len(msgs) == 3

    def test_list_messages_by_endpoint(self, storage):
        storage.add_message(WebhookMessage(endpoint_id="ep1", body={"a": 1}))
        storage.add_message(WebhookMessage(endpoint_id="ep2", body={"b": 2}))
        msgs = storage.list_messages(endpoint_id="ep1")
        assert len(msgs) == 1

    def test_max_messages_limit(self, tmp_path):
        path = str(tmp_path / "limited.json")
        storage = StorageEngine(storage_path=path, max_messages=5)
        for i in range(10):
            storage.add_message(WebhookMessage(endpoint_id="ep1", body={"i": i}))
        msgs = storage.list_messages(limit=100)
        assert len(msgs) <= 5

    def test_update_message(self, storage):
        msg = WebhookMessage(endpoint_id="ep1", body={"test": True})
        storage.add_message(msg)
        updated = storage.update_message(msg.id, status=MessageStatus.FORWARDED)
        assert updated.status == MessageStatus.FORWARDED


class TestStoragePersistence:
    def test_save_and_reload(self, tmp_path):
        path = str(tmp_path / "persist.json")
        storage1 = StorageEngine(storage_path=path)
        ep = WebhookEndpoint(name="test", path="/hook/test")
        storage1.add_endpoint(ep)
        storage1.add_message(WebhookMessage(endpoint_id=ep.id, body={"hello": "world"}))

        # Reload from file
        storage2 = StorageEngine(storage_path=path)
        assert storage2.get_endpoint(ep.id) is not None
        msgs = storage2.list_messages()
        assert len(msgs) == 1
        assert msgs[0].body == {"hello": "world"}

    def test_stats(self, storage):
        ep = WebhookEndpoint(name="test", path="/hook/test")
        storage.add_endpoint(ep)
        storage.add_route(RouteRule(name="r1", source_endpoint=ep.id, target_url="https://example.com"))
        storage.add_message(WebhookMessage(endpoint_id=ep.id, body={}))

        stats = storage.get_stats()
        assert stats["total_endpoints"] == 1
        assert stats["active_endpoints"] == 1
        assert stats["total_routes"] == 1
        assert stats["total_messages"] == 1
