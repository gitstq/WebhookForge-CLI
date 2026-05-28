"""
Storage engine for WebhookForge - handles persistence of endpoints, routes, and messages.
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import (
    ForwardResult,
    MessageStatus,
    RouteRule,
    WebhookEndpoint,
    WebhookMessage,
    WebhookStatus,
)


class StorageEngine:
    """JSON-based storage engine for webhook data."""

    def __init__(self, storage_path: str = "data/webhooks.json", max_messages: int = 1000):
        self.storage_path = Path(storage_path)
        self.max_messages = max_messages
        self._endpoints: Dict[str, WebhookEndpoint] = {}
        self._routes: Dict[str, RouteRule] = {}
        self._messages: List[WebhookMessage] = []
        self._load()

    def _ensure_dir(self) -> None:
        """Ensure storage directory exists."""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> None:
        """Load data from storage file."""
        if not self.storage_path.exists():
            return
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._endpoints = {
                eid: WebhookEndpoint.from_dict(ed)
                for eid, ed in data.get("endpoints", {}).items()
            }
            self._routes = {
                rid: RouteRule.from_dict(rd)
                for rid, rd in data.get("routes", {}).items()
            }
            self._messages = [
                WebhookMessage(**md) for md in data.get("messages", [])
            ]
        except (json.JSONDecodeError, KeyError, TypeError):
            self._endpoints = {}
            self._routes = {}
            self._messages = []

    def _save(self) -> None:
        """Persist data to storage file."""
        self._ensure_dir()
        data = {
            "endpoints": {eid: ep.to_dict() for eid, ep in self._endpoints.items()},
            "routes": {rid: rt.to_dict() for rid, rt in self._routes.items()},
            "messages": [msg.to_dict() for msg in self._messages[-self.max_messages:]],
        }
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)

    # ── Endpoint CRUD ──

    def add_endpoint(self, endpoint: WebhookEndpoint) -> WebhookEndpoint:
        """Add a new webhook endpoint."""
        self._endpoints[endpoint.id] = endpoint
        self._save()
        return endpoint

    def get_endpoint(self, endpoint_id: str) -> Optional[WebhookEndpoint]:
        """Get endpoint by ID."""
        return self._endpoints.get(endpoint_id)

    def get_endpoint_by_path(self, path: str) -> Optional[WebhookEndpoint]:
        """Get endpoint by path."""
        for ep in self._endpoints.values():
            if ep.path == path and ep.status == WebhookStatus.ACTIVE:
                return ep
        return None

    def list_endpoints(self, status: Optional[str] = None) -> List[WebhookEndpoint]:
        """List all endpoints, optionally filtered by status."""
        eps = list(self._endpoints.values())
        if status:
            eps = [ep for ep in eps if ep.status.value == status]
        return sorted(eps, key=lambda x: x.created_at, reverse=True)

    def update_endpoint(self, endpoint_id: str, **kwargs: Any) -> Optional[WebhookEndpoint]:
        """Update an endpoint."""
        ep = self._endpoints.get(endpoint_id)
        if not ep:
            return None
        for key, value in kwargs.items():
            if hasattr(ep, key):
                setattr(ep, key, value)
        ep.updated_at = time.time()
        self._save()
        return ep

    def delete_endpoint(self, endpoint_id: str) -> bool:
        """Delete an endpoint and its associated routes."""
        if endpoint_id not in self._endpoints:
            return False
        del self._endpoints[endpoint_id]
        # Remove associated routes
        to_remove = [
            rid for rid, rt in self._routes.items()
            if rt.source_endpoint == endpoint_id
        ]
        for rid in to_remove:
            del self._routes[rid]
        self._save()
        return True

    # ── Route CRUD ──

    def add_route(self, route: RouteRule) -> RouteRule:
        """Add a new routing rule."""
        self._routes[route.id] = route
        self._save()
        return route

    def get_route(self, route_id: str) -> Optional[RouteRule]:
        """Get route by ID."""
        return self._routes.get(route_id)

    def list_routes(self, endpoint_id: Optional[str] = None) -> List[RouteRule]:
        """List routes, optionally filtered by source endpoint."""
        routes = list(self._routes.values())
        if endpoint_id:
            routes = [r for r in routes if r.source_endpoint == endpoint_id]
        return sorted(routes, key=lambda x: x.priority, reverse=True)

    def update_route(self, route_id: str, **kwargs: Any) -> Optional[RouteRule]:
        """Update a routing rule."""
        route = self._routes.get(route_id)
        if not route:
            return None
        for key, value in kwargs.items():
            if hasattr(route, key):
                setattr(route, key, value)
        self._save()
        return route

    def delete_route(self, route_id: str) -> bool:
        """Delete a routing rule."""
        if route_id not in self._routes:
            return False
        del self._routes[route_id]
        self._save()
        return True

    def get_matching_routes(self, endpoint_id: str, message: WebhookMessage) -> List[RouteRule]:
        """Get all routes that match the given message for an endpoint."""
        routes = self.list_routes(endpoint_id)
        matching = []
        for route in routes:
            if not route.enabled:
                continue
            if self._evaluate_condition(route, message):
                matching.append(route)
        return sorted(matching, key=lambda x: x.priority, reverse=True)

    @staticmethod
    def _evaluate_condition(route: RouteRule, message: WebhookMessage) -> bool:
        """Evaluate if a route's condition matches the message."""
        if route.condition_type == "always":
            return True
        if route.condition_type == "header_match":
            key, _, expected = route.condition_value.partition("=")
            return message.headers.get(key.strip(), "") == expected.strip()
        if route.condition_type == "body_contains":
            body_str = json.dumps(message.body, default=str) if not isinstance(message.body, str) else message.body
            return route.condition_value.lower() in body_str.lower()
        if route.condition_type == "method_match":
            return message.method.upper() == route.condition_value.upper()
        return False

    # ── Message Storage ──

    def add_message(self, message: WebhookMessage) -> WebhookMessage:
        """Store a received message."""
        message.compute_hash()
        self._messages.append(message)
        # Trim old messages if over limit
        if len(self._messages) > self.max_messages:
            self._messages = self._messages[-self.max_messages:]
        self._save()
        return message

    def get_message(self, message_id: str) -> Optional[WebhookMessage]:
        """Get message by ID."""
        for msg in self._messages:
            if msg.id == message_id:
                return msg
        return None

    def list_messages(
        self,
        endpoint_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[WebhookMessage]:
        """List messages with optional filters."""
        msgs = self._messages
        if endpoint_id:
            msgs = [m for m in msgs if m.endpoint_id == endpoint_id]
        if status:
            msgs = [m for m in msgs if m.status.value == status]
        msgs = sorted(msgs, key=lambda x: x.received_at, reverse=True)
        return msgs[offset:offset + limit]

    def update_message(self, message_id: str, **kwargs: Any) -> Optional[WebhookMessage]:
        """Update a message."""
        for msg in self._messages:
            if msg.id == message_id:
                for key, value in kwargs.items():
                    if hasattr(msg, key):
                        setattr(msg, key, value)
                self._save()
                return msg
        return None

    def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        total_messages = len(self._messages)
        by_status = {}
        for msg in self._messages:
            s = msg.status.value
            by_status[s] = by_status.get(s, 0) + 1
        return {
            "total_endpoints": len(self._endpoints),
            "active_endpoints": sum(1 for e in self._endpoints.values() if e.status == WebhookStatus.ACTIVE),
            "total_routes": len(self._routes),
            "enabled_routes": sum(1 for r in self._routes.values() if r.enabled),
            "total_messages": total_messages,
            "messages_by_status": by_status,
            "storage_file": str(self.storage_path),
        }
