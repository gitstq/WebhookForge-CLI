"""
Core data models for WebhookForge.
"""

import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class WebhookMethod(str, Enum):
    """Supported HTTP methods for webhook endpoints."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    ANY = "ANY"


class WebhookStatus(str, Enum):
    """Status of a webhook endpoint."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


class MessageStatus(str, Enum):
    """Status of a processed message."""
    PENDING = "pending"
    PROCESSING = "processing"
    FORWARDED = "forwarded"
    FAILED = "failed"
    RETRYING = "retrying"
    DROPPED = "dropped"


class ForwardStatus(str, Enum):
    """Status of a forward attempt."""
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    PENDING = "pending"


@dataclass
class WebhookEndpoint:
    """Represents a webhook endpoint configuration."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    path: str = ""
    method: WebhookMethod = WebhookMethod.ANY
    description: str = ""
    status: WebhookStatus = WebhookStatus.ACTIVE
    secret: str = ""
    headers_filter: Dict[str, str] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    request_count: int = 0
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "path": self.path,
            "method": self.method.value,
            "description": self.description,
            "status": self.status.value,
            "secret": self.secret,
            "headers_filter": self.headers_filter,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "request_count": self.request_count,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WebhookEndpoint":
        """Create from dictionary."""
        data = data.copy()
        data["method"] = WebhookMethod(data.get("method", "ANY"))
        data["status"] = WebhookStatus(data.get("status", "active"))
        return cls(**data)


@dataclass
class RouteRule:
    """Represents a routing rule for message forwarding."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    source_endpoint: str = ""
    condition_type: str = "always"  # always, header_match, body_contains, json_path, regex
    condition_value: str = ""
    target_url: str = ""
    target_method: str = "POST"
    target_headers: Dict[str, str] = field(default_factory=dict)
    transform_template: str = ""
    enabled: bool = True
    retry_count: int = 3
    retry_delay: int = 5
    timeout: int = 30
    priority: int = 0
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "source_endpoint": self.source_endpoint,
            "condition_type": self.condition_type,
            "condition_value": self.condition_value,
            "target_url": self.target_url,
            "target_method": self.target_method,
            "target_headers": self.target_headers,
            "transform_template": self.transform_template,
            "enabled": self.enabled,
            "retry_count": self.retry_count,
            "retry_delay": self.retry_delay,
            "timeout": self.timeout,
            "priority": self.priority,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RouteRule":
        """Create from dictionary."""
        return cls(**data)


@dataclass
class WebhookMessage:
    """Represents a received webhook message/payload."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    endpoint_id: str = ""
    method: str = ""
    path: str = ""
    headers: Dict[str, str] = field(default_factory=dict)
    body: Any = None
    query_params: Dict[str, str] = field(default_factory=dict)
    source_ip: str = ""
    status: MessageStatus = MessageStatus.PENDING
    content_type: str = "application/json"
    content_hash: str = ""
    received_at: float = field(default_factory=time.time)
    processed_at: Optional[float] = None
    error_message: str = ""
    forward_results: List[Dict[str, Any]] = field(default_factory=list)

    def compute_hash(self) -> str:
        """Compute content hash for deduplication."""
        raw = json.dumps(self.body, sort_keys=True, default=str)
        self.content_hash = hashlib.sha256(raw.encode()).hexdigest()[:16]
        return self.content_hash

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "endpoint_id": self.endpoint_id,
            "method": self.method,
            "path": self.path,
            "headers": self.headers,
            "body": self.body,
            "query_params": self.query_params,
            "source_ip": self.source_ip,
            "status": self.status.value,
            "content_type": self.content_type,
            "content_hash": self.content_hash,
            "received_at": self.received_at,
            "processed_at": self.processed_at,
            "error_message": self.error_message,
            "forward_results": self.forward_results,
        }


@dataclass
class ForwardResult:
    """Result of a message forwarding attempt."""
    rule_id: str = ""
    rule_name: str = ""
    target_url: str = ""
    status: ForwardStatus = ForwardStatus.PENDING
    status_code: int = 0
    response_body: str = ""
    response_time_ms: float = 0.0
    attempt: int = 1
    error: str = ""
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "target_url": self.target_url,
            "status": self.status.value,
            "status_code": self.status_code,
            "response_body": self.response_body[:500],
            "response_time_ms": self.response_time_ms,
            "attempt": self.attempt,
            "error": self.error,
            "timestamp": self.timestamp,
        }
