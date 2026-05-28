"""
Message forwarding engine with retry logic and template transformation.
"""

import json
import re
import time
from typing import Any, Dict, List, Optional

import requests

from ..core.models import (
    ForwardResult,
    ForwardStatus,
    MessageStatus,
    RouteRule,
    WebhookMessage,
)


class ForwardingEngine:
    """Handles message forwarding to target URLs with retry and transformation."""

    def __init__(
        self,
        default_timeout: int = 30,
        default_retry_count: int = 3,
        default_retry_delay: int = 5,
    ):
        self.default_timeout = default_timeout
        self.default_retry_count = default_retry_count
        self.default_retry_delay = default_retry_delay

    def forward_message(
        self, message: WebhookMessage, route: RouteRule
    ) -> ForwardResult:
        """Forward a message to the target URL defined by the route."""
        result = ForwardResult(
            rule_id=route.id,
            rule_name=route.name,
            target_url=route.target_url,
        )

        timeout = route.timeout or self.default_timeout
        retry_count = route.retry_count or self.default_retry_count
        retry_delay = route.retry_delay or self.default_retry_delay

        # Build payload with optional template transformation
        payload = self._apply_template(route.transform_template, message)

        # Build headers
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "WebhookForge/1.0",
            "X-WebhookForge-Message-ID": message.id,
            "X-WebhookForge-Endpoint": message.endpoint_id,
        }
        headers.update(route.target_headers or {})

        last_error = ""
        for attempt in range(1, retry_count + 1):
            result.attempt = attempt
            try:
                start_time = time.time()
                response = requests.request(
                    method=route.target_method,
                    url=route.target_url,
                    data=json.dumps(payload, default=str) if payload else None,
                    headers=headers,
                    timeout=timeout,
                )
                elapsed = (time.time() - start_time) * 1000
                result.response_time_ms = round(elapsed, 2)
                result.status_code = response.status_code

                if 200 <= response.status_code < 300:
                    result.status = ForwardStatus.SUCCESS
                    result.response_body = response.text[:500]
                    return result
                else:
                    last_error = f"HTTP {response.status_code}: {response.text[:200]}"
                    result.error = last_error

            except requests.exceptions.Timeout:
                last_error = f"Timeout after {timeout}s"
                result.error = last_error
                result.status = ForwardStatus.TIMEOUT
            except requests.exceptions.ConnectionError as e:
                last_error = f"Connection error: {str(e)[:200]}"
                result.error = last_error
            except Exception as e:
                last_error = f"Unexpected error: {str(e)[:200]}"
                result.error = last_error

            # Wait before retry (except on last attempt)
            if attempt < retry_count:
                time.sleep(retry_delay * attempt)

        result.status = ForwardStatus.FAILED
        result.error = last_error
        return result

    def forward_to_routes(
        self, message: WebhookMessage, routes: List[RouteRule]
    ) -> List[ForwardResult]:
        """Forward a message to multiple routes sequentially."""
        results = []
        for route in routes:
            result = self.forward_message(message, route)
            results.append(result)
            message.forward_results.append(result.to_dict())
        return results

    @staticmethod
    def _apply_template(template: str, message: WebhookMessage) -> Any:
        """Apply Jinja2-like template transformation to message body."""
        if not template:
            return message.body

        try:
            from jinja2 import Template as JinjaTemplate
            context = {
                "body": message.body,
                "headers": message.headers,
                "query": message.query_params,
                "method": message.method,
                "path": message.path,
                "source_ip": message.source_ip,
                "message_id": message.id,
            }
            rendered = JinjaTemplate(template).render(**context)
            # Try to parse as JSON
            try:
                return json.loads(rendered)
            except json.JSONDecodeError:
                return rendered
        except Exception:
            return message.body

    @staticmethod
    def build_test_payload() -> Dict[str, Any]:
        """Build a sample test payload for webhook testing."""
        return {
            "event": "test.ping",
            "timestamp": time.time(),
            "data": {
                "message": "WebhookForge test payload",
                "source": "webhookforge-cli",
            },
        }
