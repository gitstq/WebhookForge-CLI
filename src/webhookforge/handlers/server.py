"""
HTTP server for receiving and processing webhook requests.
"""

import hashlib
import hmac
import json
import time
from typing import Any, Dict, Optional

from flask import Flask, Request, jsonify, request as flask_request

from ..core.models import MessageStatus, WebhookMessage
from ..core.storage import StorageEngine
from ..router.forwarder import ForwardingEngine


class WebhookServer:
    """Flask-based HTTP server for webhook receiving and processing."""

    def __init__(
        self,
        storage: StorageEngine,
        forwarder: ForwardingEngine,
        host: str = "0.0.0.0",
        port: int = 9090,
        debug: bool = False,
        secret_header: str = "X-Webhook-Secret",
    ):
        self.storage = storage
        self.forwarder = forwarder
        self.host = host
        self.port = port
        self.debug = debug
        self.secret_header = secret_header
        self.app = Flask(__name__)
        self._setup_routes()
        self._request_count = 0
        self._start_time = time.time()

    def _setup_routes(self) -> None:
        """Register Flask routes."""
        self.app.add_url_rule(
            "/health", "health", self._health_check, methods=["GET"]
        )
        self.app.add_url_rule(
            "/stats", "stats", self._get_stats, methods=["GET"]
        )
        self.app.add_url_rule(
            "/api/endpoints", "list_endpoints", self._list_endpoints, methods=["GET"]
        )
        self.app.add_url_rule(
            "/api/messages", "list_messages", self._list_messages, methods=["GET"]
        )
        # Catch-all webhook receiver
        self.app.add_url_rule(
            "/hook/<path:hook_path>",
            "webhook_receiver",
            self._receive_webhook,
            methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        )

    def _health_check(self) -> Any:
        """Health check endpoint."""
        return jsonify({
            "status": "ok",
            "service": "WebhookForge",
            "version": "1.0.0",
            "uptime_seconds": int(time.time() - self._start_time),
        })

    def _get_stats(self) -> Any:
        """Get service statistics."""
        stats = self.storage.get_stats()
        stats["total_requests"] = self._request_count
        stats["uptime_seconds"] = int(time.time() - self._start_time)
        return jsonify(stats)

    def _list_endpoints(self) -> Any:
        """List all webhook endpoints via API."""
        endpoints = self.storage.list_endpoints()
        return jsonify({
            "endpoints": [ep.to_dict() for ep in endpoints],
            "count": len(endpoints),
        })

    def _list_messages(self) -> Any:
        """List recent messages via API."""
        limit = min(int(flask_request.args.get("limit", 50)), 200)
        offset = int(flask_request.args.get("offset", 0))
        endpoint_id = flask_request.args.get("endpoint_id")
        messages = self.storage.list_messages(
            endpoint_id=endpoint_id, limit=limit, offset=offset
        )
        return jsonify({
            "messages": [msg.to_dict() for msg in messages],
            "count": len(messages),
        })

    def _receive_webhook(self, hook_path: str) -> Any:
        """Main webhook receiver - catches all paths."""
        self._request_count += 1

        # Find matching endpoint
        full_path = f"/hook/{hook_path}"
        endpoint = self.storage.get_endpoint_by_path(full_path)

        if not endpoint:
            return jsonify({
                "error": "No active endpoint found for this path",
                "path": full_path,
                "hint": "Use 'webhookforge endpoint add' to create one",
            }), 404

        # Verify secret if configured
        if endpoint.secret:
            provided_secret = flask_request.headers.get(self.secret_header, "")
            if not hmac.compare_digest(provided_secret, endpoint.secret):
                return jsonify({"error": "Invalid secret"}), 401

        # Parse request body
        body = self._parse_body(flask_request)

        # Build message
        message = WebhookMessage(
            endpoint_id=endpoint.id,
            method=flask_request.method,
            path=full_path,
            headers=dict(flask_request.headers),
            body=body,
            query_params=dict(flask_request.args),
            source_ip=flask_request.remote_addr or "",
            content_type=flask_request.content_type or "application/json",
        )
        message.compute_hash()
        message.status = MessageStatus.PROCESSING

        # Store message
        self.storage.add_message(message)

        # Update endpoint stats
        self.storage.update_endpoint(endpoint.id, request_count=endpoint.request_count + 1)

        # Find matching routes and forward
        routes = self.storage.get_matching_routes(endpoint.id, message)
        if routes:
            results = self.forwarder.forward_to_routes(message, routes)
            all_success = all(r.status.value == "success" for r in results)
            message.status = MessageStatus.FORWARDED if all_success else MessageStatus.FAILED
        else:
            message.status = MessageStatus.FORWARDED  # No routes = stored successfully

        message.processed_at = time.time()
        self.storage.update_message(
            message.id,
            status=message.status,
            forward_results=message.forward_results,
            processed_at=message.processed_at,
        )

        return jsonify({
            "status": "ok",
            "message_id": message.id,
            "endpoint": endpoint.name,
            "routes_matched": len(routes),
            "forward_results": [
                {"rule": r.rule_name, "status": r.status.value, "time_ms": r.response_time_ms}
                for r in (message.forward_results if message.forward_results else [])
            ],
        })

    @staticmethod
    def _parse_body(req: Request) -> Any:
        """Parse request body intelligently based on content type."""
        content_type = req.content_type or ""
        if "application/json" in content_type:
            try:
                return req.get_json(silent=True) or {}
            except Exception:
                return {}
        if "application/x-www-form-urlencoded" in content_type:
            return dict(req.form) if req.form else {}
        if req.data:
            try:
                return json.loads(req.data.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                return req.data.decode("utf-8", errors="replace")
        return {}

    def run(self) -> None:
        """Start the webhook server."""
        from rich.console import Console
        console = Console()
        console.print(f"\n[bold green]🚀 WebhookForge Server Starting...[/]")
        console.print(f"   Host: [cyan]{self.host}[/] | Port: [cyan]{self.port}[/]")
        console.print(f"   Webhook URL: [cyan]http://{self.host}:{self.port}/hook/<your-path>[/]")
        console.print(f"   API: [cyan]http://{self.host}:{self.port}/api/[/]")
        console.print(f"   Health: [cyan]http://{self.host}:{self.port}/health[/]")
        console.print(f"   Stats: [cyan]http://{self.host}:{self.port}/stats[/]\n")

        self.app.run(
            host=self.host,
            port=self.port,
            debug=self.debug,
            threaded=True,
        )
