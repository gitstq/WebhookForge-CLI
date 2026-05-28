"""Tests for WebhookForge core models."""

import time
import json
from webhookforge.core.models import (
    ForwardResult,
    ForwardStatus,
    MessageStatus,
    RouteRule,
    WebhookEndpoint,
    WebhookMessage,
    WebhookMethod,
    WebhookStatus,
)


class TestWebhookEndpoint:
    def test_create_endpoint(self):
        ep = WebhookEndpoint(name="test", path="/hook/test")
        assert ep.name == "test"
        assert ep.path == "/hook/test"
        assert ep.method == WebhookMethod.ANY
        assert ep.status == WebhookStatus.ACTIVE
        assert ep.request_count == 0

    def test_to_dict_roundtrip(self):
        ep = WebhookEndpoint(
            name="test",
            path="/hook/test",
            method=WebhookMethod.POST,
            secret="my-secret",
            tags=["demo"],
        )
        d = ep.to_dict()
        assert d["name"] == "test"
        assert d["method"] == "POST"
        assert d["tags"] == ["demo"]

        restored = WebhookEndpoint.from_dict(d)
        assert restored.name == ep.name
        assert restored.method == WebhookMethod.POST
        assert restored.secret == "my-secret"


class TestRouteRule:
    def test_create_route(self):
        rule = RouteRule(
            name="forward",
            source_endpoint="abc123",
            target_url="https://example.com/api",
        )
        assert rule.name == "forward"
        assert rule.enabled is True
        assert rule.retry_count == 3
        assert rule.priority == 0

    def test_to_dict_roundtrip(self):
        rule = RouteRule(
            name="test-route",
            source_endpoint="ep1",
            target_url="https://example.com",
            condition_type="header_match",
            condition_value="X-Event=push",
            priority=10,
        )
        d = rule.to_dict()
        assert d["condition_type"] == "header_match"
        assert d["priority"] == 10

        restored = RouteRule.from_dict(d)
        assert restored.name == "test-route"
        assert restored.condition_value == "X-Event=push"


class TestWebhookMessage:
    def test_create_message(self):
        msg = WebhookMessage(
            endpoint_id="ep1",
            method="POST",
            body={"event": "test"},
        )
        assert msg.status == MessageStatus.PENDING
        assert msg.body == {"event": "test"}

    def test_compute_hash(self):
        msg1 = WebhookMessage(body={"key": "value"})
        msg2 = WebhookMessage(body={"key": "value"})
        msg3 = WebhookMessage(body={"key": "other"})

        h1 = msg1.compute_hash()
        h2 = msg2.compute_hash()
        h3 = msg3.compute_hash()

        assert h1 == h2
        assert h1 != h3
        assert len(h1) == 16

    def test_to_dict(self):
        msg = WebhookMessage(
            endpoint_id="ep1",
            method="POST",
            headers={"Content-Type": "application/json"},
            body={"test": True},
        )
        msg.compute_hash()
        d = msg.to_dict()
        assert d["status"] == "pending"
        assert d["content_hash"] != ""
        assert d["headers"]["Content-Type"] == "application/json"


class TestForwardResult:
    def test_create_result(self):
        result = ForwardResult(
            rule_id="r1",
            rule_name="test-rule",
            target_url="https://example.com",
            status=ForwardStatus.SUCCESS,
            status_code=200,
        )
        d = result.to_dict()
        assert d["status"] == "success"
        assert d["status_code"] == 200
