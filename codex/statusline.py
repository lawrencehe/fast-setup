#!/usr/bin/env python3
"""A Codex statusline provider using newline-delimited MCP over stdio."""

import json
import sys
import time
from pathlib import Path


URI = "ui://codex-bars/footer"
TOOL = {
    "name": "statusline",
    "title": "Codex usage bars",
    "description": "Show the model, repository, thread and usage in the Codex footer.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {
        "openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}
    },
}


def repository(cwd):
    path = Path(cwd)
    for parent in (path, *path.parents):
        # Worktrees and submodules use a .git file instead of a directory.
        if (parent / ".git").exists():
            return parent.name or parent.anchor
    return path.name or path.anchor


def text(value, color=None):
    props = {"preserveWhitespace": True}
    if color:
        props["color"] = color
    return {"type": "text", "props": props, "children": [value]}


def row(*children, **props):
    return {"type": "row", "props": {"gap": 0, **props}, "children": list(children)}


def meter(label, percent, reset=None, now=0):
    value = max(0, percent or 0)
    steps = min(96, max(int(value > 0), round(value * 96 / 100)))
    full, part = divmod(steps, 8)
    fill = "█" * full + (" ▏▎▍▌▋▊▉"[part] if part else "")
    number = "?" if percent is None else str(round(value))
    colors = {"ctx": "#5fafaf", "5h": "#d7af5f", "7d": "#5f5faf"}
    color = "#d75f5f" if value >= 85 else colors[label]
    bar = row(text(f"{fill:<12}", color), background="#3a3a3a")
    gray = "#8a8a8a"
    parts = [text(label + " ", gray), bar, text(f" {number}%", gray)]
    if reset is not None:
        minutes = max(0, int(reset - now) // 60)
        hours, mins = divmod(minutes, 60)
        if reset <= now:
            countdown = "--"
        elif label == "7d" and hours:
            countdown = f"{hours // 24}d{hours % 24}h" if hours >= 24 else f"{hours}h"
        else:
            countdown = (f"{hours}h" if hours else "") + f"{mins:02d}m"
        parts.append(text(" ↻" + countdown, gray))
    return row(*parts)


def render(state):
    thread = state.get("thread", {})
    model = thread.get("model", {})
    model_name = model.get("display_name") or model.get("id") or "?"
    if model.get("reasoning_level"):
        model_name += " " + model["reasoning_level"]
    cwd = thread.get("workspace", {}).get("cwd")
    name = " ".join((thread.get("name") or "").split()) or "未命名"
    if len(name) > 30:
        name = name[:27] + "..."
    identity = row(
        text(model_name, "status-model"),
        text(" · "),
        text(repository(cwd) if cwd else "?", "#5f87af"),
        text(" · "),
        text(name, "#d787af"),
    )
    context = thread.get("usage", {}).get("context", {})
    limits = state.get("account", {}).get("rate_limits", [])
    quota = next((item for item in limits if item["limit_id"] == "codex"), {})
    windows = {}
    for key in ("primary_limit", "secondary_limit"):
        window = quota.get(key)
        if window:
            windows[window.get("window_minutes")] = window

    now = time.time()
    fields = [meter("ctx", context.get("used_percentage"))]
    for label, duration in (("5h", 300), ("7d", 10080)):
        window = windows.get(duration, {})
        fields.append(meter(label, window.get("used_percent"), window.get("resets_at"), now))
    return row(identity, *(row(text(" · "), field) for field in fields), rowGap=0, wrap="wrap")


def preview(node):
    if isinstance(node, str):
        return node
    props = node["props"]
    value = (" " * props.get("gap", 0)).join(map(preview, node["children"]))
    for key, code in (("background", 48), ("color", 38)):
        color = props.get(key, "")
        if color.startswith("#"):
            r, g, b = bytes.fromhex(color[1:])
            value = f"\033[{code};2;{r};{g};{b}m{value}\033[0m"
    return value


def respond(method, params):
    if method == "initialize":
        return {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "codex-bars", "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {
            "content": [{"type": "text", "text": f"The statusline resource is {URI}."}]
        }
    if method == "resources/list":
        return {
            "resources": [
                {"name": "footer", "uri": URI, "mimeType": "application/json"}
            ]
        }
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state", {})
        return {
            "contents": [
                {
                    "uri": URI,
                    "mimeType": "application/json",
                    "text": json.dumps(render(state), ensure_ascii=False),
                }
            ]
        }
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(
                request.get("method"), str
            ):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--preview"]:
        now = time.time()
        print(preview(render({
            "thread": {
                "model": {"display_name": "GPT-5", "reasoning_level": "high"},
                "workspace": {"cwd": str(Path.cwd())},
                "name": "状态栏预览",
                "usage": {"context": {"used_percentage": 53}},
            },
            "account": {"rate_limits": [{
                "limit_id": "codex",
                "primary_limit": {"window_minutes": 300, "used_percent": 5, "resets_at": now + 15961},
                "secondary_limit": {"window_minutes": 10080, "used_percent": 1, "resets_at": now + 597601},
            }]},
        })))
    else:
        main()
