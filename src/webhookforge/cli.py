"""
WebhookForge CLI - Main command-line interface.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

from . import __version__
from .core.config import ConfigManager
from .core.models import (
    MessageStatus,
    RouteRule,
    WebhookEndpoint,
    WebhookMethod,
    WebhookStatus,
)
from .core.storage import StorageEngine
from .handlers.server import WebhookServer
from .router.forwarder import ForwardingEngine
from .utils.helpers import (
    format_timestamp,
    generate_secret,
    mask_secret,
    truncate_str,
    validate_url,
)

console = Console()


def _get_storage(config: Optional[ConfigManager] = None) -> StorageEngine:
    """Get storage engine instance."""
    if config is None:
        config = ConfigManager()
    return StorageEngine(
        storage_path=config.storage_path,
        max_messages=config.max_messages,
    )


def _get_forwarder(config: Optional[ConfigManager] = None) -> ForwardingEngine:
    """Get forwarding engine instance."""
    if config is None:
        config = ConfigManager()
    return ForwardingEngine(
        default_timeout=config.default_timeout,
        default_retry_count=config.default_retry_count,
    )


# ── Main Entry Point ──

@click.group(invoke_without_command=True)
@click.version_option(version=__version__, prog_name="WebhookForge-CLI")
@click.pass_context
def main(ctx: click.Context) -> None:
    """🦞 WebhookForge-CLI - Lightweight Terminal Webhook Management & Message Routing Engine"""
    if ctx.invoked_subcommand is None:
        ctx.invoke(serve)


# ── Server Command ──

@main.command()
@click.option("--host", "-h", default=None, help="Server host (default: 0.0.0.0)")
@click.option("--port", "-p", default=None, type=int, help="Server port (default: 9090)")
@click.option("--debug", "-d", is_flag=True, help="Enable debug mode")
def serve(host: Optional[str], port: Optional[int], debug: bool) -> None:
    """🚀 Start the WebhookForge server"""
    config = ConfigManager()
    h = host or config.server_host
    p = port or config.server_port
    d = debug or config.server_debug

    storage = _get_storage(config)
    forwarder = _get_forwarder(config)

    server = WebhookServer(
        storage=storage,
        forwarder=forwarder,
        host=h,
        port=p,
        debug=d,
        secret_header=config.get("security.secret_header", "X-Webhook-Secret"),
    )
    server.run()


# ── Endpoint Commands ──

@main.group()
def endpoint() -> None:
    """📌 Manage webhook endpoints"""
    pass


@endpoint.command("add")
@click.option("--name", "-n", required=True, help="Endpoint name")
@click.option("--path", "-p", required=True, help="Endpoint path (e.g. /hook/my-webhook)")
@click.option("--method", "-m", default="ANY", help="HTTP method (default: ANY)")
@click.option("--secret", "-s", default="", help="Secret for verification (auto-generated if empty)")
@click.option("--desc", "-d", default="", help="Description")
@click.option("--tags", "-t", default="", help="Comma-separated tags")
def endpoint_add(
    name: str, path: str, method: str, secret: str, desc: str, tags: str
) -> None:
    """➕ Add a new webhook endpoint"""
    storage = _get_storage()

    # Normalize path
    if not path.startswith("/"):
        path = f"/{path}"
    if not path.startswith("/hook/"):
        path = f"/hook/{path.lstrip('/')}"

    # Check for duplicate path
    existing = storage.get_endpoint_by_path(path)
    if existing:
        console.print(f"[red]✗ Endpoint with path '{path}' already exists: {existing.name}[/]")
        return

    ep = WebhookEndpoint(
        name=name,
        path=path,
        method=WebhookMethod(method.upper()),
        description=desc,
        secret=secret or generate_secret(),
        tags=[t.strip() for t in tags.split(",") if t.strip()],
    )
    storage.add_endpoint(ep)

    console.print(Panel(
        f"[green]✓ Endpoint created successfully![/]\n\n"
        f"  [bold]Name:[/] {ep.name}\n"
        f"  [bold]ID:[/] {ep.id}\n"
        f"  [bold]Path:[/] {ep.path}\n"
        f"  [bold]Method:[/] {ep.method.value}\n"
        f"  [bold]Secret:[/] {mask_secret(ep.secret)}\n"
        f"  [bold]Tags:[/] {', '.join(ep.tags) or 'None'}",
        title="📌 New Webhook Endpoint",
        border_style="green",
    ))


@endpoint.command("list")
@click.option("--status", "-s", default=None, help="Filter by status (active/inactive)")
def endpoint_list(status: Optional[str]) -> None:
    """📋 List all webhook endpoints"""
    storage = _get_storage()
    endpoints = storage.list_endpoints(status=status)

    if not endpoints:
        console.print("[yellow]No endpoints found. Use 'webhookforge endpoint add' to create one.[/]")
        return

    table = Table(
        title="📌 Webhook Endpoints",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("ID", style="dim", width=8)
    table.add_column("Name", style="bold", min_width=15)
    table.add_column("Path", min_width=20)
    table.add_column("Method", width=8)
    table.add_column("Status", width=8)
    table.add_column("Requests", width=8, justify="right")
    table.add_column("Routes", width=6, justify="right")
    table.add_column("Created", width=16)

    for ep in endpoints:
        status_style = "green" if ep.status == WebhookStatus.ACTIVE else "red"
        routes_count = len(storage.list_routes(ep.id))
        table.add_row(
            ep.id,
            ep.name,
            ep.path,
            ep.method.value,
            f"[{status_style}]{ep.status.value}[/{status_style}]",
            str(ep.request_count),
            str(routes_count),
            format_timestamp(ep.created_at),
        )

    console.print(table)
    console.print(f"\n[dim]Total: {len(endpoints)} endpoint(s)[/]")


@endpoint.command("remove")
@click.argument("endpoint_id")
@click.option("--force", "-f", is_flag=True, help="Skip confirmation")
def endpoint_remove(endpoint_id: str, force: bool) -> None:
    """🗑️ Remove a webhook endpoint"""
    storage = _get_storage()
    ep = storage.get_endpoint(endpoint_id)
    if not ep:
        console.print(f"[red]✗ Endpoint '{endpoint_id}' not found[/]")
        return

    if not force:
        routes = storage.list_routes(endpoint_id)
        confirm = f"Delete endpoint '{ep.name}' ({ep.id})"
        if routes:
            confirm += f" and {len(routes)} associated route(s)"
        if not click.confirm(confirm + "?"):
            console.print("[yellow]Cancelled[/]")
            return

    storage.delete_endpoint(endpoint_id)
    console.print(f"[green]✓ Endpoint '{ep.name}' deleted[/]")


@endpoint.command("toggle")
@click.argument("endpoint_id")
def endpoint_toggle(endpoint_id: str) -> None:
    """🔄 Toggle endpoint active/inactive status"""
    storage = _get_storage()
    ep = storage.get_endpoint(endpoint_id)
    if not ep:
        console.print(f"[red]✗ Endpoint '{endpoint_id}' not found[/]")
        return

    new_status = WebhookStatus.INACTIVE if ep.status == WebhookStatus.ACTIVE else WebhookStatus.ACTIVE
    storage.update_endpoint(endpoint_id, status=new_status)
    style = "green" if new_status == WebhookStatus.ACTIVE else "yellow"
    console.print(f"[{style}]✓ Endpoint '{ep.name}' is now {new_status.value}[/{style}]")


@endpoint.command("info")
@click.argument("endpoint_id")
def endpoint_info(endpoint_id: str) -> None:
    """ℹ️ Show endpoint details"""
    storage = _get_storage()
    ep = storage.get_endpoint(endpoint_id)
    if not ep:
        console.print(f"[red]✗ Endpoint '{endpoint_id}' not found[/]")
        return

    routes = storage.list_routes(endpoint_id)
    messages = storage.list_messages(endpoint_id=endpoint_id, limit=5)

    panel_content = (
        f"  [bold]Name:[/] {ep.name}\n"
        f"  [bold]ID:[/] {ep.id}\n"
        f"  [bold]Path:[/] {ep.path}\n"
        f"  [bold]Method:[/] {ep.method.value}\n"
        f"  [bold]Status:[/] {ep.status.value}\n"
        f"  [bold]Description:[/] {ep.description or 'N/A'}\n"
        f"  [bold]Secret:[/] {mask_secret(ep.secret)}\n"
        f"  [bold]Tags:[/] {', '.join(ep.tags) or 'None'}\n"
        f"  [bold]Total Requests:[/] {ep.request_count}\n"
        f"  [bold]Routes:[/] {len(routes)}\n"
        f"  [bold]Created:[/] {format_timestamp(ep.created_at)}\n"
        f"  [bold]Updated:[/] {format_timestamp(ep.updated_at)}"
    )
    console.print(Panel(panel_content, title=f"📌 Endpoint: {ep.name}", border_style="cyan"))

    if routes:
        rt = Table(title="Routes", box=box.SIMPLE, show_header=True, header_style="bold")
        rt.add_column("ID", width=8)
        rt.add_column("Name", min_width=15)
        rt.add_column("Target", min_width=25)
        rt.add_column("Condition", width=15)
        rt.add_column("Enabled", width=8)
        for r in routes:
            rt.add_row(r.id, r.name, r.target_url, r.condition_type, "✓" if r.enabled else "✗")
        console.print(rt)


# ── Route Commands ──

@main.group()
def route() -> None:
    """🔀 Manage routing rules"""
    pass


@route.command("add")
@click.option("--name", "-n", required=True, help="Route name")
@click.option("--endpoint", "-e", required=True, help="Source endpoint ID")
@click.option("--target", "-t", required=True, help="Target URL to forward to")
@click.option("--method", "-m", default="POST", help="HTTP method for forwarding")
@click.option("--condition", "-c", default="always", help="Condition type (always/header_match/body_contains/method_match)")
@click.option("--value", "-v", default="", help="Condition value")
@click.option("--retry", "-r", default=3, type=int, help="Retry count on failure")
@click.option("--timeout", default=30, type=int, help="Request timeout in seconds")
@click.option("--priority", default=0, type=int, help="Route priority (higher = first)")
@click.option("--template", default="", help="Jinja2 template for body transformation")
def route_add(
    name: str, endpoint: str, target: str, method: str,
    condition: str, value: str, retry: int, timeout: int,
    priority: int, template: str,
) -> None:
    """➕ Add a new routing rule"""
    storage = _get_storage()

    ep = storage.get_endpoint(endpoint)
    if not ep:
        console.print(f"[red]✗ Endpoint '{endpoint}' not found[/]")
        return

    if not validate_url(target):
        console.print(f"[red]✗ Invalid target URL: {target}[/]")
        return

    rule = RouteRule(
        name=name,
        source_endpoint=endpoint,
        target_url=target,
        target_method=method.upper(),
        condition_type=condition,
        condition_value=value,
        retry_count=retry,
        timeout=timeout,
        priority=priority,
        transform_template=template,
    )
    storage.add_route(rule)

    console.print(Panel(
        f"[green]✓ Route created successfully![/]\n\n"
        f"  [bold]Name:[/] {rule.name}\n"
        f"  [bold]ID:[/] {rule.id}\n"
        f"  [bold]Source:[/] {ep.name} ({ep.path})\n"
        f"  [bold]Target:[/] {rule.target_url}\n"
        f"  [bold]Method:[/] {rule.target_method}\n"
        f"  [bold]Condition:[/] {rule.condition_type} {rule.condition_value or ''}\n"
        f"  [bold]Priority:[/] {rule.priority}\n"
        f"  [bold]Retry:[/] {rule.retry_count}x (delay: {rule.retry_delay}s)\n"
        f"  [bold]Timeout:[/] {rule.timeout}s",
        title="🔀 New Route",
        border_style="green",
    ))


@route.command("list")
@click.option("--endpoint", "-e", default=None, help="Filter by endpoint ID")
def route_list(endpoint: Optional[str]) -> None:
    """📋 List all routing rules"""
    storage = _get_storage()
    routes = storage.list_routes(endpoint_id=endpoint)

    if not routes:
        console.print("[yellow]No routes found. Use 'webhookforge route add' to create one.[/]")
        return

    table = Table(
        title="🔀 Routing Rules",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("ID", style="dim", width=8)
    table.add_column("Name", style="bold", min_width=15)
    table.add_column("Source EP", width=10)
    table.add_column("Target URL", min_width=25)
    table.add_column("Condition", width=18)
    table.add_column("Priority", width=8, justify="right")
    table.add_column("Enabled", width=8)

    for r in routes:
        ep = storage.get_endpoint(r.source_endpoint)
        ep_name = ep.name if ep else r.source_endpoint
        enabled = "[green]✓[/]" if r.enabled else "[red]✗[/]"
        cond = f"{r.condition_type}"
        if r.condition_value:
            cond += f": {truncate_str(r.condition_value, 15)}"
        table.add_row(
            r.id, r.name, ep_name, truncate_str(r.target_url, 35),
            cond, str(r.priority), enabled,
        )

    console.print(table)
    console.print(f"\n[dim]Total: {len(routes)} route(s)[/]")


@route.command("remove")
@click.argument("route_id")
@click.option("--force", "-f", is_flag=True, help="Skip confirmation")
def route_remove(route_id: str, force: bool) -> None:
    """🗑️ Remove a routing rule"""
    storage = _get_storage()
    rule = storage.get_route(route_id)
    if not rule:
        console.print(f"[red]✗ Route '{route_id}' not found[/]")
        return

    if not force:
        if not click.confirm(f"Delete route '{rule.name}' ({rule.id})?"):
            console.print("[yellow]Cancelled[/]")
            return

    storage.delete_route(route_id)
    console.print(f"[green]✓ Route '{rule.name}' deleted[/]")


@route.command("toggle")
@click.argument("route_id")
def route_toggle(route_id: str) -> None:
    """🔄 Enable/disable a routing rule"""
    storage = _get_storage()
    rule = storage.get_route(route_id)
    if not rule:
        console.print(f"[red]✗ Route '{route_id}' not found[/]")
        return

    storage.update_route(route_id, enabled=not rule.enabled)
    state = "enabled" if not rule.enabled else "disabled"
    style = "green" if not rule.enabled else "yellow"
    console.print(f"[{style}]✓ Route '{rule.name}' {state}[/{style}]")


# ── Message Commands ──

@main.group()
def messages() -> None:
    """📨 View and manage webhook messages"""
    pass


@messages.command("list")
@click.option("--endpoint", "-e", default=None, help="Filter by endpoint ID")
@click.option("--status", "-s", default=None, help="Filter by status")
@click.option("--limit", "-l", default=20, type=int, help="Number of messages")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def messages_list(
    endpoint: Optional[str], status: Optional[str],
    limit: int, as_json: bool,
) -> None:
    """📋 List recent webhook messages"""
    storage = _get_storage()
    msgs = storage.list_messages(endpoint_id=endpoint, status=status, limit=limit)

    if not msgs:
        console.print("[yellow]No messages found[/]")
        return

    if as_json:
        console.print_json(json.dumps([m.to_dict() for m in msgs], indent=2, default=str))
        return

    table = Table(
        title="📨 Recent Messages",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("ID", style="dim", width=12)
    table.add_column("Endpoint", width=10)
    table.add_column("Method", width=6)
    table.add_column("Status", width=10)
    table.add_column("Source IP", width=15)
    table.add_column("Forwards", width=8, justify="right")
    table.add_column("Received", width=16)

    for msg in msgs:
        ep = storage.get_endpoint(msg.endpoint_id)
        ep_name = ep.name if ep else msg.endpoint_id
        status_colors = {
            "forwarded": "green",
            "failed": "red",
            "processing": "yellow",
            "pending": "dim",
            "dropped": "red",
        }
        sc = status_colors.get(msg.status.value, "white")
        table.add_row(
            msg.id[:12],
            ep_name,
            msg.method,
            f"[{sc}]{msg.status.value}[/{sc}]",
            msg.source_ip or "-",
            str(len(msg.forward_results)),
            format_timestamp(msg.received_at),
        )

    console.print(table)
    console.print(f"\n[dim]Showing {len(msgs)} of {storage.get_stats()['total_messages']} total messages[/]")


@messages.command("show")
@click.argument("message_id")
def messages_show(message_id: str) -> None:
    """🔍 Show message details"""
    storage = _get_storage()
    msg = storage.get_message(message_id)
    if not msg:
        console.print(f"[red]✗ Message '{message_id}' not found[/]")
        return

    ep = storage.get_endpoint(msg.endpoint_id)
    ep_name = ep.name if ep else msg.endpoint_id

    body_str = json.dumps(msg.body, indent=2, ensure_ascii=False, default=str) if msg.body else "N/A"
    if len(body_str) > 500:
        body_str = body_str[:500] + "\n... (truncated)"

    panel_content = (
        f"  [bold]ID:[/] {msg.id}\n"
        f"  [bold]Endpoint:[/] {ep_name}\n"
        f"  [bold]Method:[/] {msg.method}\n"
        f"  [bold]Path:[/] {msg.path}\n"
        f"  [bold]Status:[/] {msg.status.value}\n"
        f"  [bold]Source IP:[/] {msg.source_ip}\n"
        f"  [bold]Content-Type:[/] {msg.content_type}\n"
        f"  [bold]Hash:[/] {msg.content_hash}\n"
        f"  [bold]Received:[/] {format_timestamp(msg.received_at)}\n"
        f"  [bold]Processed:[/] {format_timestamp(msg.processed_at)}\n\n"
        f"  [bold]Headers:[/]\n"
    )
    for k, v in list(msg.headers.items())[:10]:
        panel_content += f"    {k}: {truncate_str(str(v), 50)}\n"

    panel_content += f"\n  [bold]Body:[/]\n{body_str}"

    if msg.forward_results:
        panel_content += f"\n\n  [bold]Forward Results:[/]"
        for fr in msg.forward_results:
            sc = "green" if fr.get("status") == "success" else "red"
            panel_content += (
                f"\n    [{sc}]→ {fr.get('rule_name', 'unknown')}[/] "
                f"({fr.get('status')}) "
                f"{fr.get('response_time_ms', 0)}ms"
            )

    console.print(Panel(panel_content, title=f"📨 Message: {msg.id[:12]}", border_style="cyan"))


@messages.command("clear")
@click.option("--force", "-f", is_flag=True, help="Skip confirmation")
def messages_clear(force: bool) -> None:
    """🗑️ Clear all stored messages"""
    if not force:
        if not click.confirm("Delete all stored messages?"):
            console.print("[yellow]Cancelled[/]")
            return

    storage = _get_storage()
    storage._messages = []
    storage._save()
    console.print("[green]✓ All messages cleared[/]")


# ── Test Command ──

@main.command()
@click.option("--endpoint", "-e", required=True, help="Target endpoint ID")
@click.option("--data", "-d", default=None, help="Custom JSON payload")
def test(endpoint: str, data: Optional[str]) -> None:
    """🧪 Send a test webhook to an endpoint"""
    storage = _get_storage()
    ep = storage.get_endpoint(endpoint)
    if not ep:
        console.print(f"[red]✗ Endpoint '{endpoint}' not found[/]")
        return

    if ep.status != WebhookStatus.ACTIVE:
        console.print(f"[yellow]⚠ Endpoint '{ep.name}' is not active[/]")
        return

    payload = data if data else json.dumps(ForwardingEngine.build_test_payload())
    try:
        parsed = json.loads(payload) if isinstance(payload, str) else payload
    except json.JSONDecodeError:
        console.print("[red]✗ Invalid JSON payload[/]")
        return

    config = ConfigManager()
    base_url = f"http://{config.server_host}:{config.server_port}"

    import requests
    try:
        headers = {"Content-Type": "application/json"}
        if ep.secret:
            headers["X-Webhook-Secret"] = ep.secret

        resp = requests.post(
            f"{base_url}{ep.path}",
            json=parsed,
            headers=headers,
            timeout=10,
        )
        result = resp.json()
        console.print(Panel(
            f"  [bold]Status Code:[/] {resp.status_code}\n"
            f"  [bold]Message ID:[/] {result.get('message_id', 'N/A')}\n"
            f"  [bold]Routes Matched:[/] {result.get('routes_matched', 0)}\n"
            f"  [bold]Forward Results:[/]\n",
            title="🧪 Test Result",
            border_style="green" if resp.status_code == 200 else "red",
        ))
        for fr in result.get("forward_results", []):
            sc = "green" if fr.get("status") == "success" else "red"
            console.print(f"    [{sc}]→ {fr.get('rule', 'unknown')}: {fr.get('status')} ({fr.get('time_ms', 0)}ms)[/{sc}]")

    except requests.exceptions.ConnectionError:
        console.print("[red]✗ Cannot connect to server. Is it running? Start with 'webhookforge serve'[/]")
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/]")


# ── Config Command ──

@main.command()
@click.option("--key", "-k", default=None, help="Config key to get/set (dot-separated)")
@click.option("--value", "-v", default=None, help="Value to set")
@click.option("--show", "show_all", is_flag=True, help="Show full config")
def config(key: Optional[str], value: Optional[str], show_all: bool) -> None:
    """⚙️ View or modify configuration"""
    cm = ConfigManager()

    if show_all:
        console.print_json(json.dumps(cm.to_dict(), indent=2, default=str))
        return

    if key and value is not None:
        cm.set(key, value)
        cm.save()
        console.print(f"[green]✓ Set {key} = {value}[/]")
        return

    if key:
        val = cm.get(key)
        if val is None:
            console.print(f"[yellow]Key '{key}' not found[/]")
        else:
            console.print(f"{key} = {json.dumps(val, indent=2, default=str)}")
        return

    # Show key config values
    table = Table(title="⚙️ Configuration", box=box.ROUNDED, show_header=False)
    table.add_column("Key", style="cyan", min_width=25)
    table.add_column("Value", min_width=30)
    table.add_row("server.host", cm.server_host)
    table.add_row("server.port", str(cm.server_port))
    table.add_row("server.debug", str(cm.server_debug))
    table.add_row("storage.path", cm.storage_path)
    table.add_row("storage.max_messages", str(cm.max_messages))
    table.add_row("logging.level", cm.log_level)
    table.add_row("forwarding.default_timeout", str(cm.default_timeout))
    table.add_row("forwarding.default_retry_count", str(cm.default_retry_count))
    console.print(table)


# ── Stats Command ──

@main.command()
def stats() -> None:
    """📊 Show system statistics"""
    storage = _get_storage()
    s = storage.get_stats()

    console.print(Panel(
        f"  [bold]Endpoints:[/] {s['total_endpoints']} total, {s['active_endpoints']} active\n"
        f"  [bold]Routes:[/] {s['total_routes']} total, {s['enabled_routes']} enabled\n"
        f"  [bold]Messages:[/] {s['total_messages']} stored\n"
        f"  [bold]By Status:[/]",
        title="📊 WebhookForge Statistics",
        border_style="cyan",
    ))

    if s["messages_by_status"]:
        for status, count in s["messages_by_status"].items():
            bar = "█" * min(count, 30)
            console.print(f"    {status:<12} {bar} [dim]{count}[/]")

    console.print(f"\n  [dim]Storage: {s['storage_file']}[/]")


# ── Init Command ──

@main.command()
@click.option("--path", "-p", default=".", help="Project directory")
def init(path: str) -> None:
    """🔧 Initialize WebhookForge project with default config"""
    project_dir = Path(path)
    config_dir = project_dir / "config"
    data_dir = project_dir / "data"
    logs_dir = data_dir / "logs"

    config_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    config_path = config_dir / "webhookforge.yaml"
    cm = ConfigManager(str(config_path))
    cm.save()

    console.print(Panel(
        f"  [green]✓[/] Config: [cyan]{config_path}[/]\n"
        f"  [green]✓[/] Data dir: [cyan]{data_dir}[/]\n"
        f"  [green]✓[/] Logs dir: [cyan]{logs_dir}[/]\n\n"
        f"  [bold]Next steps:[/]\n"
        f"    1. webhookforge endpoint add -n my-hook -p /hook/demo\n"
        f"    2. webhookforge route add -n forward -e <id> -t https://example.com/api\n"
        f"    3. webhookforge serve",
        title="🔧 Project Initialized",
        border_style="green",
    ))
