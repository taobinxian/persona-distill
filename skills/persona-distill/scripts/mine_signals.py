#!/usr/bin/env python3
"""Read-only signal miner for Antigravity transcripts, Codex threads, global rules, and text/Markdown notes.

Extracts user corrections, explicit rules, delegation boundaries, and rejections
from the last N days while redacting IP addresses, tokens, phone numbers, and emails.
Zero third-party dependencies.
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import platform
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
from typing import Iterable

SKIP_FILENAME_KEYWORDS = (
    "secret",
    "password",
    "credential",
    "token",
    "apikey",
    "api_key",
    "private_key",
    ".pem",
    ".ovpn",
    "密钥",
    "凭证",
    "密码",
)

GLOBAL_RULE_RELATIVE_PATHS = (
    ".gemini/GEMINI.md",
    ".codex/AGENTS.md",
    ".claude/CLAUDE.md",
    ".qoder/AGENTS.md",
    ".qoderwork/AGENTS.md",
    ".workbuddy/AGENTS.md",
    ".workbuddy-ai/AGENTS.md",
    ".workbuddy-ai/CLAUDE.md",
    ".codebuddy/AGENTS.md",
    ".qwen/AGENTS.md",
    ".dsh/AGENTS.md",
)

BUCKETS = {
    "principles_and_rules": [
        "原则", "策略", "规则", "以后", "默认", "记住", "习惯", "红线", "底线",
        "always", "never", "default", "rule", "policy",
    ],
    "style_corrections": [
        "AI味", "太AI", "太啰嗦", "口吻", "语气", "黑话", "重写", "排版",
        "一坨", "不好看", "不够", "精简", "concise", "tone", "rewrite",
    ],
    "delegation_and_boundaries": [
        "拍板", "自主", "请示", "汇报", "派发", "验收", "走查", "截图",
        "群里", "艾特", "@", "权限", "合并", "部署", "配额", "delegate", "approve",
    ],
    "rejections_and_antipatterns": [
        "不要", "严禁", "禁止", "别用", "不行", "打回", "重做", "删掉",
        "不对", "为什么", "漏了", "instead", "don't", "reject", "wrong",
    ],
}

SENSITIVE_PATTERNS = [
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "<IP>"),
    (re.compile(r"\b(?:sk|ghp|gho|ghu|ghs|xoxb|xoxp)-[A-Za-z0-9_-]{12,}\b"), "<TOKEN>"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._-]{12,}", re.I), r"\1<TOKEN>"),
    (re.compile(r"((?:sshpass\s+-p|password|passwd|secret)[=:\s]+)['\"]?[^\s'\"`]+['\"]?", re.I), r"\1<MASKED>"),
    (re.compile(r"\b1[3-9]\d{9}\b"), "<PHONE>"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "<EMAIL>"),
]


def redact(text: str) -> str:
    out = text
    for pat, repl in SENSITIVE_PATTERNS:
        out = pat.sub(repl, out)
    return out


def should_skip_path(path: pathlib.Path) -> bool:
    low = str(path).lower()
    return any(k in low for k in SKIP_FILENAME_KEYWORDS)


def classify_message(msg: str) -> list[str]:
    low = msg.lower()
    matched = []
    for bucket, kws in BUCKETS.items():
        if any(k.lower() in low for k in kws):
            matched.append(bucket)
    return matched


def is_automated_prompt(msg: str) -> bool:
    # Corrections can quote the same flags and scripts that scheduled prompts use.
    if re.match(r"\s*(?:以后\s*)?(?:不要|别用|别再|请勿|严禁|禁止)", msg):
        return False
    if "--fetch-only" in msg:
        return True
    if re.match(
        r"\s*(?:执行每日|[（(]\s*参考[^）)\n]*[）)]\s*执行每日"
        r"|每日\s*\d{1,2}:\d{2}(?!\d|\s*的)|按\s*(?:<[^>\n]+>|\S+)\s*技能\s*执行每日"
        r"|Scheduled task:|Cron job:)",
        msg,
        re.IGNORECASE,
    ):
        return True
    return len(msg) > 120 and bool(re.search(
        r"(?<![\w./-])/?(?:[\w.-]+/)*[\w.-]+\.sh(?![\w./-])|\bdate\s+['\"]\+%Y-%m-%d['\"]",
        msg,
    ))


def extract_user_request(raw: str) -> str:
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw, re.S)
    text = m.group(1) if m else raw
    return re.sub(r"\s+", " ", text).strip()


def mine_agy(cutoff_ts: float, home: pathlib.Path) -> Iterable[tuple[str, str, str]]:
    brain = home / ".gemini" / "antigravity" / "brain"
    if not brain.exists():
        return
    for d in sorted(brain.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if not d.is_dir() or d.name == "tempmediaStorage":
            continue
        t = d / ".system_generated" / "logs" / "transcript.jsonl"
        if not t.exists() or t.stat().st_mtime < cutoff_ts:
            continue
        try:
            lines = t.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj.get("type") != "USER_INPUT":
                continue
            msg = extract_user_request(str(obj.get("content", "")))
            if len(msg) < 10:
                continue
            dt = str(obj.get("created_at", ""))[:10] or datetime.datetime.fromtimestamp(t.stat().st_mtime).strftime("%Y-%m-%d")
            yield (dt, f"agy:{d.name[:8]}", msg)


def mine_codex(cutoff_ts: float, home: pathlib.Path) -> Iterable[tuple[str, str, str]]:
    db = home / ".codex" / "state_5.sqlite"
    if not db.exists():
        return
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        rows = conn.execute(
            """
            SELECT datetime(updated_at, 'unixepoch', 'localtime'), cwd, title, first_user_message
            FROM threads
            WHERE updated_at >= ? AND title != 'Guardian review'
            ORDER BY updated_at DESC
            LIMIT 250
            """,
            (int(cutoff_ts),),
        ).fetchall()
        conn.close()
    except sqlite3.Error:
        return

    for dt, cwd, title, first_msg in rows:
        repo = pathlib.Path(cwd).name if cwd else "codex"
        for text in (title or "", first_msg or ""):
            cleaned = re.sub(r"\s+", " ", text).strip()
            if len(cleaned) >= 12:
                yield ((dt or "")[:10], f"codex:{repo}", cleaned)


def mine_rules(home: pathlib.Path) -> Iterable[tuple[str, str, str]]:
    for rel in GLOBAL_RULE_RELATIVE_PATHS:
        p = home / rel
        if not p.exists() or not p.is_file() or should_skip_path(p):
            continue
        try:
            st = p.stat()
            if st.st_size > 200_000:
                continue
            dt = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d")
            tag = f"rule:{p.parent.name}/{p.name}"
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = re.sub(r"\s+", " ", line).strip()
                if len(s) >= 12 and not s.startswith("#") and not s.startswith("<!--"):
                    yield (dt, tag, s)
        except OSError:
            continue


def mine_markdown(cutoff_ts: float, dirs: list[pathlib.Path]) -> Iterable[tuple[str, str, str]]:
    for root in dirs:
        if not root.exists():
            continue
        for p in sorted(root.rglob("*.md")):
            if not p.is_file() or p.is_symlink() or should_skip_path(p):
                continue
            try:
                st = p.stat()
                if st.st_mtime < cutoff_ts or st.st_size > 500_000:
                    continue
                dt = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d")
                for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                    s = line.strip()
                    if len(s) >= 12 and not s.startswith("<!--"):
                        yield (dt, f"md:{p.name}", s)
            except OSError:
                continue


def mine_text_files(files: list[pathlib.Path]) -> Iterable[tuple[str, str, str]]:
    for p in files:
        if not p.exists() or not p.is_file() or should_skip_path(p):
            continue
        try:
            st = p.stat()
            if st.st_size > 2_000_000:
                continue
            dt = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d")
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = re.sub(r"\s+", " ", line).strip()
                if len(s) >= 12 and not s.startswith("<!--"):
                    yield (dt, f"file:{p.name}", s)
        except OSError:
            continue


def collect_local(
    days: int,
    sources: set[str],
    md_dirs: list[pathlib.Path],
    text_files: list[pathlib.Path],
    max_per_bucket: int,
) -> dict:
    cutoff_ts = (datetime.datetime.now() - datetime.timedelta(days=days)).timestamp()
    buckets: dict[str, list[dict]] = {k: [] for k in BUCKETS}
    seen: set[str] = set()
    home = pathlib.Path.home()

    stream: list[tuple[str, str, str]] = []
    if "rules" in sources:
        stream.extend(mine_rules(home))
    if "agy" in sources:
        stream.extend(mine_agy(cutoff_ts, home))
    if "codex" in sources:
        stream.extend(mine_codex(cutoff_ts, home))
    if "md" in sources and md_dirs:
        stream.extend(mine_markdown(cutoff_ts, md_dirs))
    if text_files:
        stream.extend(mine_text_files(text_files))

    skipped_automated_prompts = 0
    for dt, src, raw_msg in stream:
        if is_automated_prompt(raw_msg):
            skipped_automated_prompts += 1
            continue
        cleaned = redact(raw_msg)
        matched_buckets = classify_message(cleaned)
        if not matched_buckets:
            continue
        snippet = cleaned[:240]
        norm = re.sub(r"\W+", "", snippet.lower())[:80]
        if not norm or norm in seen:
            continue
        seen.add(norm)
        for b in matched_buckets:
            if len(buckets[b]) < max_per_bucket:
                buckets[b].append({"date": dt, "source": src, "text": snippet})

    return {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "days": days,
        "sources": sorted(sources),
        "skipped_automated_prompts": skipped_automated_prompts,
        "buckets": buckets,
    }


def collect_remote(remote_host: str, days: int, sources: set[str], max_per_bucket: int) -> dict:
    script_src = pathlib.Path(__file__).read_text(encoding="utf-8")
    remote_sources = ",".join(s for s in sorted(sources) if s in ("agy", "codex", "rules"))
    if not remote_sources:
        return {"buckets": {k: [] for k in BUCKETS}}
    cmd = f"python3 - --days {int(days)} --sources {shlex.quote(remote_sources)} --max-per-bucket {int(max_per_bucket)} --format json"
    res = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", remote_host, cmd],
        input=script_src,
        text=True,
        capture_output=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Remote scan failed on {remote_host}: {res.stderr.strip()}")
    return json.loads(res.stdout)


def merge_results(local_res: dict, remote_res: dict | None, max_per_bucket: int) -> dict:
    if not remote_res:
        return local_res
    local_res["skipped_automated_prompts"] = (
        local_res.get("skipped_automated_prompts", 0) + remote_res.get("skipped_automated_prompts", 0)
    )
    for b, items in remote_res.get("buckets", {}).items():
        existing = {re.sub(r"\W+", "", x["text"].lower())[:80] for x in local_res["buckets"].get(b, [])}
        for item in items:
            norm = re.sub(r"\W+", "", item["text"].lower())[:80]
            if norm not in existing and len(local_res["buckets"][b]) < max_per_bucket:
                item["source"] = f"remote:{item['source']}"
                local_res["buckets"][b].append(item)
                existing.add(norm)
    return local_res


def format_markdown(data: dict) -> str:
    titles = {
        "principles_and_rules": "1. 原则与规则声明（Principles & Rules）",
        "style_corrections": "2. 表达与审美纠偏（Style Corrections）",
        "delegation_and_boundaries": "3. 协同分工与自治边界（Delegation & Boundaries）",
        "rejections_and_antipatterns": "4. 打回与反模式清单（Rejections & Anti-patterns）",
    }
    lines = [
        "# Persona Signal Mining Report（只读脱敏抽取）",
        "",
        f"- 生成时间：`{data['generated_at']}`",
        f"- 扫描窗口：近 `{data['days']}` 天 ｜ 来源：`{', '.join(data['sources'])}`",
    ]
    skipped = data.get("skipped_automated_prompts", 0)
    if skipped > 0:
        lines.append(f"- 已过滤 {skipped} 条定时或自动化提示词")
    lines.append("")
    for b in BUCKETS:
        items = data["buckets"].get(b, [])
        lines.append(f"## {titles[b]}（{len(items)} 条）")
        lines.append("")
        if not items:
            lines.append("- （无匹配记录）")
        else:
            for item in items:
                lines.append(f"- `[{item['date']} · {item['source']}]` {item['text']}")
        lines.append("")
    return "\n".join(lines)


def preflight_check() -> dict:
    home = pathlib.Path.home()
    agy_brain = home / ".gemini" / "antigravity" / "brain"
    agy_ok = agy_brain.exists() and any(
        d.is_dir() and d.name != "tempmediaStorage" and (d / ".system_generated" / "logs" / "transcript.jsonl").exists()
        for d in agy_brain.iterdir()
    )
    codex_ok = (home / ".codex" / "state_5.sqlite").exists()
    rules_found = [
        rel
        for rel in GLOBAL_RULE_RELATIVE_PATHS
        if (home / rel).exists() and (home / rel).is_file() and not should_skip_path(home / rel)
    ]

    clis = {name: bool(shutil.which(name)) for name in ("dws", "gh", "npx", "dsh", "qoder", "codebuddy")}
    has_rich_local = agy_ok or codex_ok or bool(rules_found)
    mode = "full-local" if has_rich_local else "docs-or-interview"

    reminders: list[str] = []
    if has_rich_local:
        reminders.append("已检测到本地历史对话或全局规则，可在用户授权后直接跑 --sources agy,codex,rules 挖掘。")
    else:
        reminders.append("未检测到本地 Antigravity/Codex 对话历史：请直接让用户丢 2–3 份代表作，或用 interview-bank.md 访谈 6–8 题零资料冷启动。")
    if clis["dws"]:
        reminders.append("检测到 dws CLI：仅当用户明确要求采集钉钉群/文档时，先运行 env -u http_proxy -u https_proxy -u all_proxy dws contact +me 检查登录态，未登录则停下提醒。")
    else:
        reminders.append("未检测到 dws CLI：若用户想参考钉钉沟通记录，可引导其直接复制 2–3 段群消息或导出文档粘贴。")

    return {
        "python_version": platform.python_version(),
        "platform": platform.system(),
        "recommended_mode": mode,
        "detected_local_sources": {
            "agy_available": agy_ok,
            "codex_available": codex_ok,
            "global_rules_found": rules_found,
        },
        "detected_external_clis": clis,
        "user_reminders": reminders,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only persona signal miner (AGY / Codex / Rules / Markdown).")
    parser.add_argument("--preflight", action="store_true", help="Inspect available local sources/CLIs without reading content and emit reminders")
    parser.add_argument("--days", type=int, default=30, help="Lookback window in days (default: 30)")
    parser.add_argument("--sources", default="agy,codex,rules", help="Comma-separated sources: agy,codex,rules,md")
    parser.add_argument("--md-dir", action="append", default=[], type=pathlib.Path, help="Local Markdown directory to scan (repeatable)")
    parser.add_argument("--text-file", action="append", default=[], type=pathlib.Path, help="Local .txt/.md export file to scan (repeatable)")
    parser.add_argument("--remote", help="Optional SSH user@host to also mine AGY/Codex/Rules read-only")
    parser.add_argument("--max-per-bucket", type=int, default=40, help="Max items per bucket (default: 40)")
    parser.add_argument("--format", choices=["md", "json"], default="md", help="Output format (default: md)")
    parser.add_argument("--out", type=pathlib.Path, help="Output file path (prints to stdout if omitted)")
    args = parser.parse_args()

    if args.preflight:
        print(json.dumps(preflight_check(), ensure_ascii=False, indent=2))
        return 0

    sources = {s.strip().lower() for s in args.sources.split(",") if s.strip()}
    valid = {"agy", "codex", "rules", "md"}
    unknown = sources - valid
    if unknown:
        print(f"Unsupported sources: {sorted(unknown)}", file=sys.stderr)
        return 2

    res = collect_local(
        args.days,
        sources,
        [p.expanduser() for p in args.md_dir],
        [p.expanduser() for p in args.text_file],
        args.max_per_bucket,
    )
    if args.remote:
        remote_res = collect_remote(args.remote, args.days, sources, args.max_per_bucket)
        res = merge_results(res, remote_res, args.max_per_bucket)

    output = json.dumps(res, ensure_ascii=False, indent=2) if args.format == "json" else format_markdown(res)
    if args.out:
        out_path = args.out.expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"WROTE {out_path} ({sum(len(v) for v in res['buckets'].values())} signals)")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
