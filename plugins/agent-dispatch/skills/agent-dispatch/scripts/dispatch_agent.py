#!/usr/bin/env python3
"""Unified dispatcher for Codex (Sol/Astra), Cursor, DeepSeek, Gemini (Helium/Neon), and Antigravity Claude CLIs.

Cursor GPT tiers (cursor-sol / cursor-sol-high) are kept for fallback but disabled by default (see CURSOR_GPT_ENABLED).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid
from typing import Any


SKILL_ROOT = Path(__file__).resolve().parent.parent
RESOURCES_DIR = SKILL_ROOT / "resources"
STATE_ROOT = Path(os.environ.get("AGY_DISPATCH_STATE_DIR", "/tmp/agy-agent-dispatch"))
RUNS_DIR = STATE_ROOT / "runs"
LOGS_DIR = STATE_ROOT / "logs"


@dataclass(frozen=True)
class TierSpec:
    name: str
    engine: str
    default_model: str
    default_effort: str | None = None
    patch_file: str | None = None
    disabled_reason: str | None = None


# Codex 订阅状态：设为 False 可一键停用 Codex 档位（保留配置）。
CODEX_ENABLED = True
# Cursor 版 GPT 开关：当前已改回 Codex 订阅，保留配置，置为 True 即可恢复 cursor-sol / cursor-sol-high。
CURSOR_GPT_ENABLED = False

TIERS: dict[str, TierSpec] = {
    "codex-sol": TierSpec(
        name="codex-sol",
        engine="codex",
        default_model="gpt-6.2-sol",
        default_effort="max",
        disabled_reason=None
        if CODEX_ENABLED
        else "Codex 订阅已停用，codex-sol 不可用；可将 CURSOR_GPT_ENABLED 置为 True 后改用 cursor-sol。",
    ),
    "codex-astra": TierSpec(
        name="codex-astra",
        engine="codex",
        default_model="gpt-6.3-astra",
        default_effort="high",
        disabled_reason=None
        if CODEX_ENABLED
        else "Codex 订阅已停用，codex-astra 不可用。",
    ),
    "codex-astra-max": TierSpec(
        name="codex-astra-max",
        engine="codex",
        default_model="gpt-6.3-astra",
        default_effort="max",
        disabled_reason=None
        if CODEX_ENABLED
        else "Codex 订阅已停用，codex-astra-max 不可用。",
    ),
    # 已停用（保留配置）：已改用 Codex 订阅，暂不使用 Cursor 版 GPT。
    "cursor-sol": TierSpec(
        name="cursor-sol",
        engine="cursor",
        default_model="gpt-6.2-sol-max",
        default_effort="max",
        disabled_reason=None
        if CURSOR_GPT_ENABLED
        else "Cursor 版 GPT 已停用，请改用 Codex 档位 --tier codex-sol（sol/gpt）或 codex-astra / codex-astra-max。",
    ),
    "cursor-sol-high": TierSpec(
        name="cursor-sol-high",
        engine="cursor",
        default_model="gpt-6.2-sol-high",
        default_effort="high",
        disabled_reason=None
        if CURSOR_GPT_ENABLED
        else "Cursor 版 GPT 已停用，请改用 --tier codex-sol --effort high 或 codex-astra。",
    ),
    "cursor": TierSpec(
        name="cursor",
        engine="cursor",
        default_model="grok-4.7-xhigh-fast",
    ),
    "deepseek": TierSpec(
        name="deepseek",
        engine="dsh",
        default_model="deepseek-v4.1-flash-1214",
        default_effort="max",
        patch_file="dsh-deepseek-v4.1-max.patch.yml",
    ),
    "deepseek-official-flash": TierSpec(
        name="deepseek-official-flash",
        engine="dsh",
        default_model="deepseek-flash",
        default_effort="max",
        patch_file="dsh-deepseek-official-flash-max.patch.yml",
    ),
    "deepseek-official-pro": TierSpec(
        name="deepseek-official-pro",
        engine="dsh",
        default_model="deepseek-v4-pro",
        default_effort="max",
        patch_file="dsh-deepseek-official-pro-max.patch.yml",
    ),
    "gemini": TierSpec(
        name="gemini",
        engine="agy",
        default_model="gemini-helium-high",
    ),
    "gemini-neon": TierSpec(
        name="gemini-neon",
        engine="agy",
        default_model="gemini-4-neon-high",
    ),
    "claude-opus": TierSpec(
        name="claude-opus",
        engine="agy",
        default_model="claude-opus-5-5-high",
    ),
    "claude-sonnet": TierSpec(
        name="claude-sonnet",
        engine="agy",
        default_model="claude-sonnet-5-5-high",
    ),
}


TIER_ALIASES: dict[str, str] = {
    "sol": "codex-sol",
    "gpt": "codex-sol",
    "gpt-max": "codex-sol",
    "sol-max": "codex-sol",
    "astra": "codex-astra",
    "astra-high": "codex-astra",
    "astra-max": "codex-astra-max",
    "helium": "gemini",
    "helium-high": "gemini",
    "gemini-helium": "gemini",
    "neon": "gemini-neon",
    "neon-high": "gemini-neon",
}


def resolve_tier(name: str) -> TierSpec:
    key = TIER_ALIASES.get(name, name)
    if key not in TIERS:
        raise ValueError(f"Unknown tier: {name}")
    spec = TIERS[key]
    if spec.disabled_reason:
        raise ValueError(spec.disabled_reason)
    return spec


TIER_CHOICES = list(TIERS.keys()) + list(TIER_ALIASES.keys())


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def ensure_state_dirs() -> None:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


def resolve_binary(candidates: list[str]) -> str:
    for candidate in candidates:
        expanded = os.path.expanduser(candidate)
        if os.path.isabs(expanded) and os.access(expanded, os.X_OK):
            return expanded
        found = shutil.which(candidate)
        if found:
            return found
    raise FileNotFoundError(f"Executable not found among: {', '.join(candidates)}")


_SEMVER_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?")


def _probe_binary_version(binary_path: str) -> tuple[int, int, int, int, str] | tuple[()]:
    try:
        proc = subprocess.run(
            [binary_path, "--version"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except Exception:
        return ()
    output = f"{proc.stdout}\n{proc.stderr}"
    match = _SEMVER_RE.search(output)
    if not match:
        return ()
    major, minor, patch, prerelease = match.groups()
    return (int(major), int(minor), int(patch), 0 if prerelease else 1, prerelease or "")


def resolve_codex_binary() -> str:
    env_override = os.environ.get("AGY_CODEX_BIN")
    if env_override:
        return resolve_binary([env_override])

    raw_candidates = [
        "codex",
        "~/Library/pnpm/bin/codex",
        "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",
        "/Applications/Codex.app/Contents/Resources/codex",
    ]
    resolved_candidates: list[str] = []
    seen_realpaths: set[str] = set()
    for candidate in raw_candidates:
        expanded = os.path.expanduser(candidate)
        path: str | None = None
        if os.path.isabs(expanded):
            if os.access(expanded, os.X_OK):
                path = expanded
        else:
            path = shutil.which(candidate)
        if not path:
            continue
        real = os.path.realpath(path)
        if real in seen_realpaths:
            continue
        seen_realpaths.add(real)
        resolved_candidates.append(path)

    if not resolved_candidates:
        raise FileNotFoundError(f"Executable not found among: {', '.join(raw_candidates)}")
    if len(resolved_candidates) == 1:
        return resolved_candidates[0]

    best_path = resolved_candidates[0]
    best_ver = _probe_binary_version(best_path)
    for candidate_path in resolved_candidates[1:]:
        ver = _probe_binary_version(candidate_path)
        if ver > best_ver:
            best_path = candidate_path
            best_ver = ver
    return best_path


def read_prompt(prompt: str | None, prompt_file: str | None) -> str:
    if prompt is not None and prompt_file is not None:
        raise ValueError("Pass either --prompt or --prompt-file, not both.")
    if prompt is not None:
        return prompt
    if prompt_file == "-":
        return sys.stdin.read()
    if prompt_file is not None:
        return Path(prompt_file).read_text(encoding="utf-8")
    if not sys.stdin.isatty():
        data = sys.stdin.read()
        if data:
            return data
    raise ValueError("Prompt is required via --prompt, --prompt-file, or stdin.")


def _coerce_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def run_subprocess_capture(
    cmd: list[str],
    *,
    cwd: Path,
    timeout: int,
    input_text: str | None = None,
) -> tuple[int, str, str, bool]:
    run_kwargs: dict[str, Any] = {
        "cwd": str(cwd),
        "capture_output": True,
        "text": True,
        "timeout": timeout,
    }
    if input_text is not None:
        run_kwargs["input"] = input_text
    else:
        run_kwargs["stdin"] = subprocess.DEVNULL

    try:
        proc = subprocess.run(cmd, **run_kwargs)
        return proc.returncode, proc.stdout or "", proc.stderr or "", False
    except subprocess.TimeoutExpired as exc:
        return 124, _coerce_text(exc.stdout), _coerce_text(exc.stderr), True


def resolve_dsh_params(spec: TierSpec, args: argparse.Namespace) -> tuple[str, str | None]:
    if getattr(args, "worktree", False):
        raise ValueError(
            f"Tier '{spec.name}' (engine 'dsh') does not support --worktree; create a git worktree manually and pass --cwd."
        )
    if args.model and args.model != spec.default_model:
        raise ValueError(
            f"Tier '{spec.name}' (engine 'dsh') fixes model='{spec.default_model}' via patch_file '{spec.patch_file}'; --model override is not supported."
        )
    if args.effort and args.effort != spec.default_effort:
        raise ValueError(
            f"Tier '{spec.name}' (engine 'dsh') fixes effort='{spec.default_effort}' via patch_file '{spec.patch_file}'; --effort override is not supported."
        )
    return spec.default_model, spec.default_effort


def parse_json_lines(text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line.startswith("{"):
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            events.append(parsed)
    return events


def run_codex(
    *,
    spec: TierSpec,
    model: str,
    effort: str,
    mode: str,
    workdir: Path,
    prompt: str,
    worktree: bool,
    session_id: str | None,
    timeout: int,
    last_msg_path: Path,
) -> dict[str, Any]:
    codex_bin = resolve_codex_binary()

    if session_id:
        sandbox_value = {
            "readonly": "read-only",
            "write": "workspace-write",
            "full": "danger-full-access",
        }[mode]
        cmd = [
            codex_bin,
            "exec",
            "resume",
            "-m",
            model,
            "-c",
            f'model_reasoning_effort="{effort}"',
            "-c",
            f'sandbox_mode="{sandbox_value}"',
            "--json",
            "-o",
            str(last_msg_path),
            "--skip-git-repo-check",
        ]
        if mode in ("write", "full"):
            cmd.extend(["-c", 'approval_policy="never"'])
        cmd.extend([session_id, "-"])
    else:
        sandbox_flag = {
            "readonly": "read-only",
            "write": "workspace-write",
            "full": "danger-full-access",
        }[mode]
        cmd = [
            codex_bin,
            "exec",
            "-m",
            model,
            "-c",
            f'model_reasoning_effort="{effort}"',
            "-s",
            sandbox_flag,
            "--json",
            "-o",
            str(last_msg_path),
            "--skip-git-repo-check",
        ]
        if mode in ("write", "full"):
            cmd.extend(["-c", 'approval_policy="never"'])
        if worktree:
            cmd.append("--worktree")
        cmd.append("-")

    rc, stdout, stderr, timed_out = run_subprocess_capture(
        cmd,
        cwd=workdir,
        timeout=timeout,
        input_text=prompt,
    )

    events = parse_json_lines(stdout)
    resolved_session = session_id
    fallback_messages: list[str] = []
    errors: list[str] = []
    usage: dict[str, Any] | None = None

    for ev in events:
        ev_type = ev.get("type")
        if not resolved_session:
            resolved_session = ev.get("thread_id") or ev.get("session_id")
        if ev_type == "item.completed":
            item = ev.get("item")
            if isinstance(item, dict) and item.get("type") == "agent_message":
                msg = item.get("text") or item.get("message")
                if isinstance(msg, str) and msg.strip():
                    fallback_messages.append(msg)
        elif ev_type == "turn.completed" and isinstance(ev.get("usage"), dict):
            usage = ev["usage"]
        elif ev_type == "error":
            err_msg = ev.get("message") or json.dumps(ev, ensure_ascii=False)
            errors.append(str(err_msg))
        elif ev_type == "turn.failed":
            err = ev.get("error")
            if isinstance(err, dict):
                errors.append(str(err.get("message") or json.dumps(err, ensure_ascii=False)))
            elif err:
                errors.append(str(err))

    final_message = ""
    if last_msg_path.exists():
        final_message = last_msg_path.read_text(encoding="utf-8").strip()
    if not final_message and fallback_messages:
        final_message = fallback_messages[-1].strip()

    error_obj: dict[str, Any] | None = None
    if timed_out:
        error_obj = {"code": "TIMEOUT", "message": f"codex timed out after {timeout}s"}
    elif rc != 0 or errors:
        error_obj = {
            "code": "CODEX_ERROR",
            "message": "; ".join(errors) if errors else f"codex exited with code {rc}",
        }

    status = "completed" if not timed_out and rc == 0 and not errors else "error"
    return {
        "cmd": cmd,
        "exit_code": 124 if timed_out else rc,
        "status": status,
        "session_id": resolved_session,
        "final_message": final_message,
        "error": error_obj,
        "usage": usage,
        "stdout": stdout,
        "stderr": stderr,
    }


def run_cursor(
    *,
    spec: TierSpec,
    model: str,
    mode: str,
    workdir: Path,
    prompt: str,
    worktree: bool,
    session_id: str | None,
    timeout: int,
) -> dict[str, Any]:
    cursor_bin = resolve_binary(["~/.local/bin/cursor-agent", "cursor-agent", "agent"])
    cmd = [
        cursor_bin,
        "-p",
        "--output-format",
        "stream-json",
        "--model",
        model,
        "--trust",
        "--workspace",
        str(workdir),
    ]
    if mode == "readonly":
        cmd.extend(["--mode", "ask"])
    else:
        cmd.append("--force")

    if worktree and not session_id:
        cmd.append("--worktree")
    if session_id:
        cmd.extend(["--resume", session_id])

    safe_prompt = f" {prompt}" if prompt.startswith("-") else prompt
    cmd.append(safe_prompt)

    rc, stdout, stderr, timed_out = run_subprocess_capture(cmd, cwd=workdir, timeout=timeout)

    events = parse_json_lines(stdout)
    payload: dict[str, Any] | None = None
    for ev in reversed(events):
        if ev.get("type") == "result" or "result" in ev or "session_id" in ev:
            payload = ev
            break

    if payload is None and stdout.strip().startswith("{"):
        try:
            parsed = json.loads(stdout.strip())
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            payload = None

    resolved_session = session_id
    final_message = ""
    usage: dict[str, Any] | None = None
    is_error = timed_out or rc != 0
    error_obj: dict[str, Any] | None = None

    if payload is not None:
        resolved_session = payload.get("session_id") or resolved_session
        raw_result = payload.get("result")
        if isinstance(raw_result, str):
            final_message = raw_result.strip()
        usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else None
        if payload.get("is_error") is True:
            is_error = True
            error_obj = {
                "code": payload.get("subtype") or "CURSOR_ERROR",
                "message": final_message or stderr.strip() or "cursor-agent returned is_error=true",
            }
    elif stdout.strip():
        final_message = stdout.strip()

    if timed_out:
        error_obj = {"code": "TIMEOUT", "message": f"cursor-agent timed out after {timeout}s"}
    elif is_error and error_obj is None:
        error_obj = {
            "code": "CURSOR_ERROR",
            "message": stderr.strip() or final_message or f"cursor-agent exited with code {rc}",
        }

    exit_code = 124 if timed_out else (rc if rc != 0 else (1 if is_error else 0))
    return {
        "cmd": cmd,
        "exit_code": exit_code,
        "status": "error" if is_error else "completed",
        "session_id": resolved_session,
        "final_message": final_message,
        "error": error_obj,
        "usage": usage,
        "stdout": stdout,
        "stderr": stderr,
    }


def run_dsh(
    *,
    spec: TierSpec,
    mode: str,
    workdir: Path,
    prompt: str,
    session_id: str | None,
    timeout: int,
) -> dict[str, Any]:
    dsh_bin = resolve_binary(["dsh", "/usr/local/bin/dsh"])
    if not spec.patch_file:
        raise ValueError(f"Tier {spec.name} is missing patch_file")
    patch_path = RESOURCES_DIR / spec.patch_file
    if not patch_path.exists():
        raise FileNotFoundError(f"Patch file not found: {patch_path}")

    perm_mode = {
        "readonly": "read-only",
        "write": "workspace-write",
        "full": "danger-full-access",
    }[mode]

    cmd = [
        dsh_bin,
        "--profile",
        "headless",
        "--patch",
        str(patch_path),
        "--permission-mode",
        perm_mode,
        "--json",
    ]
    if mode in ("write", "full"):
        cmd.extend(["--approval-policy", "never"])
    if session_id:
        cmd.extend(["--session-id", session_id])

    safe_prompt = f" {prompt}" if prompt.startswith("-") else prompt
    cmd.append(safe_prompt)

    rc, stdout, stderr, timed_out = run_subprocess_capture(cmd, cwd=workdir, timeout=timeout)

    events = parse_json_lines(stdout)
    resolved_session = session_id
    final_message = ""
    usage: dict[str, Any] | None = None
    error_obj: dict[str, Any] | None = None
    kind: str | None = None

    for ev in events:
        ev_type = ev.get("type")
        if ev_type == "session" and ev.get("sessionId"):
            resolved_session = ev["sessionId"]
        elif ev_type == "status":
            if isinstance(ev.get("usage"), dict):
                usage = ev["usage"]
        elif ev_type == "final":
            if ev.get("sessionId"):
                resolved_session = ev["sessionId"]
            if isinstance(ev.get("text"), str):
                final_message = ev["text"].strip()
            reason = ev.get("reason")
            if isinstance(reason, dict):
                kind = reason.get("kind")
                if kind == "error":
                    err = reason.get("error")
                    if isinstance(err, dict):
                        error_obj = {
                            "code": err.get("code") or "DSH_ERROR",
                            "message": err.get("message") or json.dumps(err, ensure_ascii=False),
                        }
                    else:
                        error_obj = {"code": "DSH_ERROR", "message": str(err)}

    is_error = timed_out or rc != 0 or kind == "error" or error_obj is not None
    if timed_out:
        error_obj = {"code": "TIMEOUT", "message": f"dsh timed out after {timeout}s"}
    elif is_error and error_obj is None:
        error_obj = {
            "code": "DSH_ERROR",
            "message": stderr.strip() or f"dsh exited with code {rc}",
        }

    exit_code = 124 if timed_out else (rc if rc != 0 else (1 if is_error else 0))
    return {
        "cmd": cmd,
        "exit_code": exit_code,
        "status": "error" if is_error else "completed",
        "session_id": resolved_session,
        "final_message": final_message,
        "error": error_obj,
        "usage": usage,
        "stdout": stdout,
        "stderr": stderr,
    }


def run_agy(
    *,
    spec: TierSpec,
    model: str,
    mode: str,
    workdir: Path,
    prompt: str,
    session_id: str | None,
    timeout: int,
) -> dict[str, Any]:
    agy_bin = resolve_binary(["~/.local/bin/agy", "agy"])
    cmd = [
        agy_bin,
        "--output-format",
        "json",
        "--model",
        model,
    ]
    if mode == "readonly":
        cmd.extend(["--mode", "plan"])
    else:
        cmd.extend(["--mode", "auto", "--dangerously-skip-permissions"])

    if session_id:
        cmd.extend(["--resume", session_id])

    cmd.append(f"--print={prompt}")

    rc, stdout, stderr, timed_out = run_subprocess_capture(cmd, cwd=workdir, timeout=timeout)

    events = parse_json_lines(stdout)
    payload: dict[str, Any] | None = None
    for ev in reversed(events):
        if "conversation_id" in ev or "response" in ev or "status" in ev:
            payload = ev
            break

    if payload is None and stdout.strip().startswith("{"):
        try:
            parsed = json.loads(stdout.strip())
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            payload = None

    resolved_session = session_id
    final_message = ""
    usage: dict[str, Any] | None = None
    error_obj: dict[str, Any] | None = None
    is_error = timed_out or rc != 0

    if payload is not None:
        resolved_session = payload.get("conversation_id") or resolved_session
        raw_resp = payload.get("response")
        if isinstance(raw_resp, str):
            final_message = raw_resp.strip()
        usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else None
        raw_status = str(payload.get("status", "")).upper()
        raw_error = payload.get("error")
        if raw_error is not None or (raw_status and raw_status not in ("SUCCESS", "OK")):
            is_error = True
            if isinstance(raw_error, dict):
                error_obj = {
                    "code": raw_error.get("code") or raw_status or "AGY_ERROR",
                    "message": raw_error.get("message") or json.dumps(raw_error, ensure_ascii=False),
                }
            else:
                error_obj = {
                    "code": raw_status or "AGY_ERROR",
                    "message": str(raw_error or final_message or stderr.strip() or "agy returned non-success status"),
                }
    elif stdout.strip():
        final_message = stdout.strip()

    if timed_out:
        error_obj = {"code": "TIMEOUT", "message": f"agy timed out after {timeout}s"}
    elif is_error and error_obj is None:
        error_obj = {
            "code": "AGY_ERROR",
            "message": stderr.strip() or final_message or f"agy exited with code {rc}",
        }

    exit_code = 124 if timed_out else (rc if rc != 0 else (1 if is_error else 0))
    return {
        "cmd": cmd,
        "exit_code": exit_code,
        "status": "error" if is_error else "completed",
        "session_id": resolved_session,
        "final_message": final_message,
        "error": error_obj,
        "usage": usage,
        "stdout": stdout,
        "stderr": stderr,
    }


def write_log_file(log_path: Path, cmd: list[str], stdout: str, stderr: str) -> None:
    content = [
        f"TIMESTAMP: {now_iso()}",
        f"COMMAND: {' '.join(cmd)}",
        "=== STDOUT ===",
        stdout,
        "=== STDERR ===",
        stderr,
    ]
    log_path.write_text("\n".join(content), encoding="utf-8")


def execute_turn(
    *,
    spec: TierSpec,
    model: str,
    effort: str | None,
    mode: str,
    workdir: Path,
    prompt: str,
    worktree: bool,
    session_id: str | None,
    timeout: int,
    run_id: str,
    turn_index: int,
) -> tuple[dict[str, Any], Path]:
    ensure_state_dirs()
    suffix = "" if turn_index == 1 else f"-turn-{turn_index}"
    log_path = LOGS_DIR / f"{run_id}{suffix}.log"
    last_msg_path = LOGS_DIR / f"{run_id}{suffix}.last.txt"

    if spec.engine == "codex":
        res = run_codex(
            spec=spec,
            model=model,
            effort=effort or spec.default_effort or "max",
            mode=mode,
            workdir=workdir,
            prompt=prompt,
            worktree=worktree,
            session_id=session_id,
            timeout=timeout,
            last_msg_path=last_msg_path,
        )
    elif spec.engine == "cursor":
        res = run_cursor(
            spec=spec,
            model=model,
            mode=mode,
            workdir=workdir,
            prompt=prompt,
            worktree=worktree,
            session_id=session_id,
            timeout=timeout,
        )
    elif spec.engine == "dsh":
        res = run_dsh(
            spec=spec,
            mode=mode,
            workdir=workdir,
            prompt=prompt,
            session_id=session_id,
            timeout=timeout,
        )
    elif spec.engine == "agy":
        res = run_agy(
            spec=spec,
            model=model,
            mode=mode,
            workdir=workdir,
            prompt=prompt,
            session_id=session_id,
            timeout=timeout,
        )
    else:
        raise ValueError(f"Unsupported engine: {spec.engine}")

    write_log_file(log_path, res["cmd"], res["stdout"], res["stderr"])
    return res, log_path


def cmd_run(args: argparse.Namespace) -> int:
    spec = resolve_tier(args.tier)
    workdir = Path(args.cwd).expanduser().resolve()
    if not workdir.is_dir():
        raise FileNotFoundError(f"Working directory does not exist: {workdir}")

    if spec.engine == "dsh":
        model, effort = resolve_dsh_params(spec, args)
    else:
        model = args.model or spec.default_model
        effort = args.effort or spec.default_effort

    prompt = read_prompt(args.prompt, args.prompt_file)

    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = args.run_id or f"{ts}-{spec.name}-{uuid.uuid4().hex[:6]}"

    res, log_path = execute_turn(
        spec=spec,
        model=model,
        effort=effort,
        mode=args.mode,
        workdir=workdir,
        prompt=prompt,
        worktree=args.worktree,
        session_id=None,
        timeout=args.timeout,
        run_id=run_id,
        turn_index=1,
    )

    record_path = RUNS_DIR / f"{run_id}.json"
    record = {
        "run_id": run_id,
        "tier": spec.name,
        "engine": spec.engine,
        "model": model,
        "effort": effort,
        "mode": args.mode,
        "workdir": str(workdir),
        "worktree": args.worktree,
        "session_id": res["session_id"],
        "status": res["status"],
        "exit_code": res["exit_code"],
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "turns": [
            {
                "turn": 1,
                "timestamp": now_iso(),
                "tier": spec.name,
                "model": model,
                "effort": effort,
                "mode": args.mode,
                "workdir": str(workdir),
                "prompt_preview": prompt[:240],
                "status": res["status"],
                "exit_code": res["exit_code"],
                "final_message": res["final_message"],
                "error": res["error"],
                "usage": res["usage"],
                "log_path": str(log_path),
            }
        ],
    }
    record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "run_id": run_id,
        "tier": spec.name,
        "engine": spec.engine,
        "model": model,
        "effort": effort,
        "mode": args.mode,
        "workdir": str(workdir),
        "session_id": res["session_id"],
        "status": res["status"],
        "exit_code": res["exit_code"],
        "final_message": res["final_message"],
        "error": res["error"],
        "usage": res["usage"],
        "record_path": str(record_path),
        "log_path": str(log_path),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if res["status"] == "completed" else (res["exit_code"] or 1)


def cmd_resume(args: argparse.Namespace) -> int:
    ensure_state_dirs()
    record: dict[str, Any] | None = None
    record_path: Path | None = None

    if args.run_id:
        record_path = RUNS_DIR / f"{args.run_id}.json"
        if not record_path.exists():
            raise FileNotFoundError(f"Run record not found: {record_path}")
        record = json.loads(record_path.read_text(encoding="utf-8"))
        tier_name = args.tier or record["tier"]
        session_id = args.session_id or record.get("session_id")
        workdir = Path(args.cwd or record["workdir"]).expanduser().resolve()
        mode = args.mode or record["mode"]
        spec = resolve_tier(tier_name)
        recorded_engine = record.get("engine")
        if recorded_engine and recorded_engine != spec.engine:
            raise ValueError(
                f"Cannot resume run {record['run_id']}: recorded engine is '{recorded_engine}', "
                f"but tier '{tier_name}' resolves to '{spec.engine}'."
            )
        run_id = record["run_id"]
        turn_index = len(record.get("turns", [])) + 1
    else:
        if not args.tier or not args.session_id:
            raise ValueError("Pass --run-id, or pass both --tier and --session-id.")
        spec = resolve_tier(args.tier)
        session_id = args.session_id
        workdir = Path(args.cwd or os.getcwd()).expanduser().resolve()
        mode = args.mode or "readonly"
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_id = f"{ts}-{spec.name}-resume-{uuid.uuid4().hex[:6]}"
        record_path = RUNS_DIR / f"{run_id}.json"
        turn_index = 1

    if not session_id:
        raise ValueError("Cannot resume: session_id is empty in the target run record.")
    if not workdir.is_dir():
        raise FileNotFoundError(f"Working directory does not exist: {workdir}")

    if spec.engine == "dsh":
        model, effort = resolve_dsh_params(spec, args)
    elif record is not None and args.tier and spec.name != record.get("tier"):
        model = args.model or spec.default_model
        effort = args.effort or spec.default_effort
    else:
        model = args.model or (record.get("model") if record else None) or spec.default_model
        effort = args.effort or (record.get("effort") if record else None) or spec.default_effort

    prompt = read_prompt(args.prompt, args.prompt_file)
    res, log_path = execute_turn(
        spec=spec,
        model=model,
        effort=effort,
        mode=mode,
        workdir=workdir,
        prompt=prompt,
        worktree=False,
        session_id=session_id,
        timeout=args.timeout,
        run_id=run_id,
        turn_index=turn_index,
    )

    turn_entry = {
        "turn": turn_index,
        "timestamp": now_iso(),
        "tier": spec.name,
        "model": model,
        "effort": effort,
        "mode": mode,
        "workdir": str(workdir),
        "prompt_preview": prompt[:240],
        "status": res["status"],
        "exit_code": res["exit_code"],
        "final_message": res["final_message"],
        "error": res["error"],
        "usage": res["usage"],
        "log_path": str(log_path),
    }

    if record is None:
        record = {
            "run_id": run_id,
            "tier": spec.name,
            "engine": spec.engine,
            "model": model,
            "effort": effort,
            "mode": mode,
            "workdir": str(workdir),
            "worktree": False,
            "session_id": res["session_id"] or session_id,
            "status": res["status"],
            "exit_code": res["exit_code"],
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "turns": [turn_entry],
        }
    else:
        record["tier"] = spec.name
        record["engine"] = spec.engine
        record["model"] = model
        record["effort"] = effort
        record["mode"] = mode
        record["workdir"] = str(workdir)
        record["session_id"] = res["session_id"] or session_id
        record["status"] = res["status"]
        record["exit_code"] = res["exit_code"]
        record["updated_at"] = now_iso()
        record.setdefault("turns", []).append(turn_entry)

    record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "run_id": run_id,
        "turn": turn_index,
        "tier": spec.name,
        "engine": spec.engine,
        "model": model,
        "effort": effort,
        "mode": mode,
        "workdir": str(workdir),
        "session_id": record["session_id"],
        "status": res["status"],
        "exit_code": res["exit_code"],
        "final_message": res["final_message"],
        "error": res["error"],
        "usage": res["usage"],
        "record_path": str(record_path),
        "log_path": str(log_path),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if res["status"] == "completed" else (res["exit_code"] or 1)


def cmd_list(args: argparse.Namespace) -> int:
    ensure_state_dirs()
    records: list[dict[str, Any]] = []
    for p in sorted(RUNS_DIR.glob("*.json"), reverse=True):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        records.append(
            {
                "run_id": data.get("run_id"),
                "updated_at": data.get("updated_at"),
                "tier": data.get("tier"),
                "mode": data.get("mode"),
                "status": data.get("status"),
                "turns": len(data.get("turns", [])),
                "session_id": data.get("session_id"),
                "workdir": data.get("workdir"),
            }
        )
        if len(records) >= args.limit:
            break
    print(json.dumps(records, ensure_ascii=False, indent=2))
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    record_path = RUNS_DIR / f"{args.run_id}.json"
    if not record_path.exists():
        raise FileNotFoundError(f"Run record not found: {record_path}")
    print(record_path.read_text(encoding="utf-8"))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Dispatch and resume tasks across Codex (Sol/Astra), Cursor, DeepSeek, Gemini (Helium/Neon), and Antigravity Claude (Opus/Sonnet)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Start a new external agent run")
    p_run.add_argument("--tier", required=True, choices=TIER_CHOICES)
    p_run.add_argument("--mode", default="readonly", choices=["readonly", "write", "full"])
    p_run.add_argument("--cwd", default=os.getcwd())
    p_run.add_argument("--model", default=None)
    p_run.add_argument("--effort", default=None)
    p_run.add_argument("--prompt", default=None)
    p_run.add_argument("--prompt-file", default=None)
    p_run.add_argument("--worktree", action="store_true")
    p_run.add_argument("--run-id", default=None)
    p_run.add_argument("--timeout", type=int, default=1800)
    p_run.set_defaults(func=cmd_run)

    p_resume = sub.add_parser("resume", help="Resume an existing run/session for follow-up or rework")
    p_resume.add_argument("--run-id", default=None)
    p_resume.add_argument("--tier", default=None, choices=TIER_CHOICES)
    p_resume.add_argument("--session-id", default=None)
    p_resume.add_argument("--mode", default=None, choices=["readonly", "write", "full"])
    p_resume.add_argument("--cwd", default=None)
    p_resume.add_argument("--model", default=None)
    p_resume.add_argument("--effort", default=None)
    p_resume.add_argument("--prompt", default=None)
    p_resume.add_argument("--prompt-file", default=None)
    p_resume.add_argument("--timeout", type=int, default=1800)
    p_resume.set_defaults(func=cmd_resume)

    p_list = sub.add_parser("list", help="List recent dispatch runs")
    p_list.add_argument("--limit", type=int, default=20)
    p_list.set_defaults(func=cmd_list)

    p_show = sub.add_parser("show", help="Show full JSON record for a run")
    p_show.add_argument("--run-id", required=True)
    p_show.set_defaults(func=cmd_show)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
