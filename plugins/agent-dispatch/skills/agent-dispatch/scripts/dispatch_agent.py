#!/usr/bin/env python3
"""Unified dispatcher for Codex (Sol/Astra), Cursor, and DeepSeek CLIs."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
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


TIERS: dict[str, TierSpec] = {
    "codex-sol": TierSpec(
        name="codex-sol",
        engine="codex",
        default_model="gpt-6.2-sol",
        default_effort="max",
    ),
    "codex-astra": TierSpec(
        name="codex-astra",
        engine="codex",
        default_model="gpt-6.2-astra",
        default_effort="max",
    ),
    "cursor": TierSpec(
        name="cursor",
        engine="cursor",
        default_model="grok-4.7-xhigh-fast",
    ),
    "deepseek": TierSpec(
        name="deepseek",
        engine="dsh",
        default_model="deepseek-v4.1-flash",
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
        default_model="gemini-4-hydrogen-high",
    ),
    "gemini-max": TierSpec(
        name="gemini-max",
        engine="agy",
        default_model="gemini-4-hydrogen-xhigh",
    ),
}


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
    codex_bin = resolve_binary(["codex", "~/Library/pnpm/bin/codex"])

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

    proc = subprocess.run(
        cmd,
        cwd=str(workdir),
        input=prompt,
        capture_output=True,
        text=True,
        timeout=timeout,
    )

    events = parse_json_lines(proc.stdout)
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
    if proc.returncode != 0 or errors:
        error_obj = {
            "code": "CODEX_ERROR",
            "message": "; ".join(errors) if errors else f"codex exited with code {proc.returncode}",
        }

    status = "completed" if proc.returncode == 0 and not errors else "error"
    return {
        "cmd": cmd,
        "exit_code": proc.returncode,
        "status": status,
        "session_id": resolved_session,
        "final_message": final_message,
        "error": error_obj,
        "usage": usage,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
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

    proc = subprocess.run(
        cmd,
        cwd=str(workdir),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout,
    )

    events = parse_json_lines(proc.stdout)
    payload: dict[str, Any] | None = None
    for ev in reversed(events):
        if ev.get("type") == "result" or "result" in ev or "session_id" in ev:
            payload = ev
            break

    if payload is None and proc.stdout.strip().startswith("{"):
        try:
            parsed = json.loads(proc.stdout.strip())
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            payload = None

    resolved_session = session_id
    final_message = ""
    usage: dict[str, Any] | None = None
    is_error = proc.returncode != 0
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
                "message": final_message or proc.stderr.strip() or "cursor-agent returned is_error=true",
            }
    elif proc.stdout.strip():
        final_message = proc.stdout.strip()

    if is_error and error_obj is None:
        error_obj = {
            "code": "CURSOR_ERROR",
            "message": proc.stderr.strip() or final_message or f"cursor-agent exited with code {proc.returncode}",
        }

    return {
        "cmd": cmd,
        "exit_code": proc.returncode if proc.returncode != 0 else (1 if is_error else 0),
        "status": "error" if is_error else "completed",
        "session_id": resolved_session,
        "final_message": final_message,
        "error": error_obj,
        "usage": usage,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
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

    proc = subprocess.run(
        cmd,
        cwd=str(workdir),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout,
    )

    events = parse_json_lines(proc.stdout)
    resolved_session = session_id
    final_message = ""
    usage: dict[str, Any] | None = None
    error_obj: dict[str, Any] | None = None
    kind: str | None = None

    for ev in events:
        ev_type = ev.get("type")
        if ev_type == "session" and ev.get("sessionId"):
            resolved_session = ev["sessionId"]
        elif ev_type == "status" and ev.get("type") == "status":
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

    is_error = proc.returncode != 0 or kind == "error" or error_obj is not None
    if is_error and error_obj is None:
        error_obj = {
            "code": "DSH_ERROR",
            "message": proc.stderr.strip() or f"dsh exited with code {proc.returncode}",
        }

    return {
        "cmd": cmd,
        "exit_code": proc.returncode if proc.returncode != 0 else (1 if is_error else 0),
        "status": "error" if is_error else "completed",
        "session_id": resolved_session,
        "final_message": final_message,
        "error": error_obj,
        "usage": usage,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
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

    proc = subprocess.run(
        cmd,
        cwd=str(workdir),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout,
    )

    events = parse_json_lines(proc.stdout)
    payload: dict[str, Any] | None = None
    for ev in reversed(events):
        if "conversation_id" in ev or "response" in ev or "status" in ev:
            payload = ev
            break

    if payload is None and proc.stdout.strip().startswith("{"):
        try:
            parsed = json.loads(proc.stdout.strip())
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            payload = None

    resolved_session = session_id
    final_message = ""
    usage: dict[str, Any] | None = None
    error_obj: dict[str, Any] | None = None
    is_error = proc.returncode != 0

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
                    "message": str(raw_error or final_message or proc.stderr.strip() or "agy returned non-success status"),
                }
    elif proc.stdout.strip():
        final_message = proc.stdout.strip()

    if is_error and error_obj is None:
        error_obj = {
            "code": "AGY_ERROR",
            "message": proc.stderr.strip() or final_message or f"agy exited with code {proc.returncode}",
        }

    return {
        "cmd": cmd,
        "exit_code": proc.returncode if proc.returncode != 0 else (1 if is_error else 0),
        "status": "error" if is_error else "completed",
        "session_id": resolved_session,
        "final_message": final_message,
        "error": error_obj,
        "usage": usage,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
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
    spec = TIERS[args.tier]
    workdir = Path(args.cwd).expanduser().resolve()
    if not workdir.is_dir():
        raise FileNotFoundError(f"Working directory does not exist: {workdir}")

    prompt = read_prompt(args.prompt, args.prompt_file)
    model = args.model or spec.default_model
    effort = args.effort or spec.default_effort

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
        spec = TIERS[tier_name]
        model = args.model or record.get("model") or spec.default_model
        effort = args.effort or record.get("effort") or spec.default_effort
        run_id = record["run_id"]
        turn_index = len(record.get("turns", [])) + 1
    else:
        if not args.tier or not args.session_id:
            raise ValueError("Pass --run-id, or pass both --tier and --session-id.")
        spec = TIERS[args.tier]
        session_id = args.session_id
        workdir = Path(args.cwd or os.getcwd()).expanduser().resolve()
        mode = args.mode or "readonly"
        model = args.model or spec.default_model
        effort = args.effort or spec.default_effort
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_id = f"{ts}-{spec.name}-resume-{uuid.uuid4().hex[:6]}"
        record_path = RUNS_DIR / f"{run_id}.json"
        turn_index = 1

    if not session_id:
        raise ValueError("Cannot resume: session_id is empty in the target run record.")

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
        description="Dispatch and resume tasks across Codex (Sol/Astra), Cursor, DeepSeek, and Gemini 4."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Start a new external agent run")
    p_run.add_argument("--tier", required=True, choices=list(TIERS.keys()))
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
    p_resume.add_argument("--tier", default=None, choices=list(TIERS.keys()))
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
