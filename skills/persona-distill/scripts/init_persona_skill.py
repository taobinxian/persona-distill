#!/usr/bin/env python3
"""Scaffold a progressive-disclosure <alias>-personal-skill package with deterministic audit CLI."""

from __future__ import annotations

import argparse
import pathlib
import re
import stat
import sys

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

AUDIT_SCRIPT_TEMPLATE = r'''#!/usr/bin/env python3
"""Deterministic style, desensitization, and self-health auditor for __SLUG__."""

from __future__ import annotations

import argparse
import io
import json
import pathlib
import re
import sys
import tokenize

SKILL_ROOT = pathlib.Path(__file__).resolve().parent.parent

# Customize these lists during Stage 3 for the distilled person:
BANNED_CHARS: list[str] = ["\u625b"]

BUZZWORDS: list[str] = [
    "\u8d4b\u80fd",          # fu-neng
    "\u6293\u624b",          # zhua-shou
    "\u98de\u8f6e",          # fei-lun
    "\u8dc3\u8fc1",          # yue-qian
    "\u5f15\u7206",          # yin-bao
    "\u6253\u900f",          # da-tou
    "\u9ad8\u611f\u77e5",      # gao-gan-zhi
    "\u7ec4\u7ec7\u590d\u5229",  # zu-zhi-fu-li
    "\u7ec8\u5c40\u76ee\u6807",  # zhong-ju-mu-biao
    "\u62a4\u822a",          # hu-hang
    "\u7b51\u57fa",          # zhu-ji
]

PUBLIC_FORBIDDEN_TERMS: list[str] = [
    # Add real name, company names, hidden routes, or internal project codenames here
]

SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9_-]{16,}", "possible API key (sk-*)"),
    (r"\b1[3-9]\d{9}\b", "possible Chinese mobile number"),
    (r"(?<!\d)(?:10|47|49|114|118|119|120|121|123|124|139|150|175|182|192)\.(?:\d{1,3}\.){2}\d{1,3}(?!\d)", "possible IP literal"),
]


LINE_BUDGET = {
    "SKILL.md": 220,
    "references/01-main-job-playbook.md": 160,
    "references/02-thinking-and-decisions.md": 120,
    "references/03-voice-and-writing.md": 120,
    "references/04-side-projects-and-life.md": 120,
    "references/05-evolution-protocol.md": 120,
}

HTML_IGNORE = re.compile(r"<!--[ \t]*audit:ignore-(line|start|end)[ \t]*-->")
PYTHON_IGNORE = re.compile(r"#[ \t]*audit:ignore-(line|start|end)[ \t]*")
LINE_END = re.compile(r"[ \t]*(?:\n|\Z)")
# Consume Markdown examples and HTML syntax before looking for a directive.
QUOTE_PREFIX = r"(?:[ ]{0,3}>[ \t]?)*"
MARKDOWN_TOKENS = re.compile(
    rf"^{QUOTE_PREFIX}[ ]{{0,3}}(?:(?:[-+*]|\d+[.)])[ \t]+)?"
    r"(?P<fence>(?P<fence_char>`|~)(?P=fence_char){2,})[^\n]*(?:\n|\Z)"
    rf".*?(?:^{QUOTE_PREFIX}[ ]{{0,3}}(?P=fence)(?P=fence_char)*[ \t]*$|\Z)"
    r"|(?P<indented>^(?: {4}|\t)[^\n]*)"
    r"|\\[^\w\s]"
    r"|(?<!`)(?P<ticks>`+)(?!`)(?:(?!\n[ \t]*\n).)*?(?<!`)(?P=ticks)(?!`)"
    r"|(?i:<(?P<raw_tag>script|style|pre|textarea)(?=[\s>]).*?(?:</(?P=raw_tag)[ \t]*>|\Z))"
    r"""|<[A-Za-z][\w:-]*(?:[^<>"']|"[^"]*"|'[^']*')*>"""
    r"|(?P<comment><!--.*?(?:-->|\Z))",
    re.MULTILINE | re.DOTALL,
)


def ignore_markers(text: str, suffix: str) -> dict[int, str]:
    markers: dict[int, str] = {}
    markdown = suffix in (".md", ".markdown")
    plain_text = not markdown and suffix != ".py"
    if markdown or plain_text:
        lineno = 1
        offset = 0

        def inspect_markdown_token(token: re.Match) -> str:
            nonlocal lineno, offset
            lineno += text.count("\n", offset, token.start())
            offset = token.start()
            if token.group("comment") is not None:
                marker = HTML_IGNORE.fullmatch(token.group())
                if marker and LINE_END.match(text, token.end()):
                    markers[lineno] = marker.group(1)
            if token.group("indented") is not None:
                return token.group()
            return re.sub(r"[^\n]", " ", token.group())

        python_text = MARKDOWN_TOKENS.sub(inspect_markdown_token, text)
    else:
        python_text = text

    if not markdown:
        try:
            for token in tokenize.generate_tokens(io.StringIO(python_text).readline):
                if token.type == tokenize.COMMENT:
                    marker = PYTHON_IGNORE.fullmatch(token.string)
                    if marker:
                        markers[token.start[0]] = marker.group(1)
                elif plain_text and token.type == tokenize.STRING:
                    # A directive inside a Python multiline string is an example.
                    for line in range(token.start[0], token.end[0]):
                        markers.pop(line, None)
        except (tokenize.TokenError, SyntaxError):
            # Snippets can be incomplete. Literal checks still scan the entire input.
            pass

    return markers


def style_exempt_lines(markers: dict[int, str], errors: list[dict]) -> set[int]:
    exempt: set[int] = set()
    starts: list[int] = []
    for lineno, marker in sorted(markers.items()):
        if marker == "line":
            exempt.add(lineno)
        elif marker == "start":
            starts.append(lineno)
        elif not starts:
            errors.append({"line": lineno, "rule": "orphan-ignore-end", "detail": "Ignore end has no matching start"})
        else:
            start = starts.pop()
            if not starts:
                exempt.update(range(start, lineno + 1))

    for start in starts:
        errors.append({"line": start, "rule": "unclosed-ignore-block", "detail": "Ignore start has no matching end"})
    return exempt


def audit_text(text: str, mode: str, check_buzzwords: bool = True, suffix: str = "") -> dict:
    errors: list[dict] = []
    warnings: list[dict] = []
    exempt = style_exempt_lines(ignore_markers(text, suffix), errors)

    for lineno, line in enumerate(text.split("\n"), 1):
        if lineno not in exempt:
            for ch in BANNED_CHARS:
                if ch in line:
                    errors.append({"line": lineno, "rule": "banned-char", "detail": f"Found banned character: U+{ord(ch):04X}"})

            if check_buzzwords:
                for bw in BUZZWORDS:
                    if bw in line:
                        errors.append({"line": lineno, "rule": "ai-buzzword", "detail": f"Found banned buzzword: {bw}"})

        for pat, desc in SECRET_PATTERNS:
            if re.search(pat, line):
                if mode == "public" or "sk-" in pat or "mobile" in desc:
                    errors.append({"line": lineno, "rule": "sensitive-literal", "detail": desc})
                else:
                    warnings.append({"line": lineno, "rule": "ip-literal-check", "detail": desc})

        if mode == "public":
            for term in PUBLIC_FORBIDDEN_TERMS:
                if term and term.lower() in line.lower():
                    errors.append({"line": lineno, "rule": "public-isolation", "detail": f"Forbidden term in public output: {term}"})

    return {
        "mode": mode,
        "passed": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def self_check() -> dict:
    errors: list[dict] = []
    warnings: list[dict] = []

    line_counts: dict[str, int] = {}
    for path in sorted(SKILL_ROOT.rglob("*")):
        if not path.is_file() or "__pycache__" in path.relative_to(SKILL_ROOT).parts:
            continue
        rel = path.relative_to(SKILL_ROOT).as_posix()
        txt = path.read_text(encoding="utf-8", errors="ignore")
        if rel in LINE_BUDGET:
            line_counts[rel] = len(txt.splitlines())
            if line_counts[rel] > LINE_BUDGET[rel]:
                errors.append({
                    "file": rel,
                    "detail": f"Line count {line_counts[rel]} exceeds {LINE_BUDGET[rel]}-line budget",
                })

        if rel == "SKILL.md":
            for m in re.finditer(r"\[[^\]]+\]\((references/[^)]+)\)", txt):
                if not (SKILL_ROOT / m.group(1)).exists():
                    errors.append({"file": rel, "detail": f"Broken reference link: {m.group(1)}"})

        res = audit_text(txt, mode="internal", check_buzzwords=(path.suffix == ".md"), suffix=path.suffix)
        for err in res["errors"]:
            errors.append({"file": rel, **err})
        for warn in res["warnings"]:
            warnings.append({"file": rel, **warn})

    for rel in LINE_BUDGET:
        if rel not in line_counts:
            errors.append({"file": rel, "detail": f"Missing {rel}"})

    return {
        "skill_root": str(SKILL_ROOT),
        "skill_md_lines": line_counts.get("SKILL.md", 0),
        "line_budgets": LINE_BUDGET,
        "passed": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit text or self-check __SLUG__.")
    parser.add_argument("--self-check", action="store_true", help="Validate skill files and line budgets")
    parser.add_argument("--mode", choices=["public", "internal", "ppt"], default="internal")
    parser.add_argument("--file", type=pathlib.Path, help="Input file path; reads stdin if omitted")
    args = parser.parse_args()

    if args.self_check:
        report = self_check()
    else:
        text = args.file.read_text(encoding="utf-8") if args.file else sys.stdin.read()
        report = audit_text(text, mode=args.mode, suffix=args.file.suffix if args.file else "")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


def build_files(slug: str, display_name: str, internal_alias: str, public_alias: str, visibility: str) -> dict[str, str]:
    vis_label = "私有自用（严禁推公开仓）" if visibility == "private" else "脱敏公开版"
    skill_md = f"""---
name: {slug}
description: >-
  Personal operating skill for {display_name} (internal: {internal_alias}, public: {public_alias}).
  Use when handling daily work execution, technical/business reviews, group communication,
  public writing, or updating long-term personal rules and preferences.
---

# {display_name} Personal Skill（{vis_label}）

> 定位：封装 {display_name} 的**思维标尺、主业协同打法、表达语感、密级边界与增量演化协议**。  
> 动态事实（如最新项目台账、路由端口、报价定稿）存放在对应知识库中，本 Skill 只保留入口指针，不抄写流水账。

---

## 一、身份与称呼切换开关

| 场景 | 使用称呼 | 允许引用范围 | 严禁暴露 |
| :--- | :--- | :--- | :--- |
| **内部协作** | {internal_alias} | 内部项目文档、代码仓、团队群上下文 | `S0` 密钥/密码/真实服务器 IP |
| **对外公开** | {public_alias} | 已脱敏公开成果与方法论 | `[TODO: 填写禁露的公司名/真名/内部路由/未定稿报价]` |
| **私人/家庭** | `[TODO: 填写]` | `[TODO: 填写]` | 真实照片原图与聊天记录严禁外流 |

---

## 二、按场景精准加载（只读对应 1–2 个文件）

1. **主业核心场景（最高优先级）** → [references/01-main-job-playbook.md](references/01-main-job-playbook.md)
2. **思维标尺、优先级与反模式清单** → [references/02-thinking-and-decisions.md](references/02-thinking-and-decisions.md)
3. **表达语感、禁用词与正反对照样例** → [references/03-voice-and-writing.md](references/03-voice-and-writing.md)
4. **副业兼顾、私人边界与知识库指针** → [references/04-side-projects-and-life.md](references/04-side-projects-and-life.md)
5. **原则沉淀、纠偏回写与周期体检** → [references/05-evolution-protocol.md](references/05-evolution-protocol.md)

---

## 三、跨场景硬红线

1. `[TODO: 填写第 1 条角色分工或验收硬红线]`
2. `[TODO: 填写第 2 条表达风格或禁用字红线]`
3. `[TODO: 填写第 3 条密级隔离或配额红线]`

输出对外文稿或修改本 Skill 后，运行自检与门禁脚本：

```bash
python3 scripts/audit_output.py --self-check
python3 scripts/audit_output.py --mode public --file <path>
```

---

## 四、增量演化入口

当出现显式策略声明、同类纠偏 ≥ 2 次、自治边界变化、重大复盘定型或观点冲突裁决时，在当前任务完成后于回复末尾用 1–2 行提议增量更新本 Skill，经本人确认后再落盘。
"""

    ref_01 = f"""# 主业实战手册（{internal_alias}）

> 覆盖场景：`[TODO: 填写主业 3–5 个最高频场景，如项目研发协同 / 进度协调 / 群值守 / 架构评审]`。

## 一、研发与执行协同
- `[TODO: 填写主控 vs 执行体分工、代码分支、验收标准]`

## 二、进度推进与团队协调
- `[TODO: 填写波次节奏、汇报附带链接要求、避免无谓打断原则]`

## 三、群消息监控与自治边界
- **可直接办完再汇报**：`[TODO: 纯事实答疑、已有资料补发等]`
- **严禁擅自拍板（必须停下来呈报草稿）**：`[TODO: 排期承诺、出差、对外报价、生产操作等]`

## 四、架构与业务升级原则
- `[TODO: 填写源码先于蓝图、演进拆分原则、汇报材料分工]`
"""

    ref_02 = """# 思维模型、优先级标尺与反模式清单

## 一、核心心智与工作模式
- `[TODO: 填写 3–5 条拆题思路与日常协作习惯]`

## 二、优先级排序与止损线
- `[TODO: 填写多线并发排序、何时砍范围保日期、何时冻结低收益方向]`

## 三、反模式否决清单（命中即拦截）
1. `[TODO: 例如：严禁只凭编译/单测放行前端与视觉改动]`
2. `[TODO: 例如：严禁把互相矛盾的新旧观点并列堆砌而不做裁决]`
3. `[TODO: 例如：严禁替本人编造未定稿商业报价]`
"""

    ref_03 = """# 真实表达 DNA 与场合分级

> 核心基调：`[TODO: 例如：真实、克制、直接、有工程依据]`。

## 一、绝对禁止项
1. **禁用字符 / 禁用词**：`[TODO: 列出具体禁字与黑话清单，并同步至 scripts/audit_output.py]`
2. **禁止句式**：`[TODO: 例如：生硬四字格、空洞口号、无依据极限词]`

逐字列出禁用词时，用 `<!-- audit:ignore-start -->` 与 `<!-- audit:ignore-end -->` 包裹清单，或在单条示例的行尾加 `<!-- audit:ignore-line -->`。

<!-- audit:ignore-start -->
- 禁用词示例：\u8d4b\u80fd
<!-- audit:ignore-end -->

## 二、场合语气梯度
| 场合 | 语气要求 | 修饰容忍度 |
| :--- | :--- | :--- |
| **日常协作 / 技术方案** | 先给结论 → 卡点 → 改法 → 验收 | 零黑话 |
| **高层汇报 / PPT** | 结论先行、对比清晰、不堆字 | 克制使用规范术语 |
| **对外自媒体 / 咨询** | 真诚平实、先给可抄第一步 | 零夸大、强脱敏 |

## 三、正反语感对照（Few-Shot 样本）
### 样本 1：`[TODO: 场景名称]`
- **AI 腔（打回）**：> `[TODO: 贴一条本人嫌弃的初稿]`
- **本人真实口吻**：> `[TODO: 贴本人改定后的版本]`
"""

    ref_04 = """# 副业兼顾、私人边界与知识库指针

## 一、副业 / 独立产品边界
- `[TODO: 填写各条副线定位、隔离红线与对外口径]`

## 二、私人 / 生活场景规则
- `[TODO: 填写专属称呼、偏好习惯与隐私红线]`

## 三、动态事实知识库精确回读指针
- 总索引：`[TODO: 填写知识库索引文件路径]`
- 主业台账：`[TODO: 填写主业设计/进展文档路径]`
- 对外真相源：`[TODO: 填写个人简介与报价唯一真相文件路径]`
"""

    ref_05 = """# 增量演化与防污染协议

## 一、六类触发时机
1. **T1 · 显式策略/禁令声明**：回合末尾立即给出 1–2 行更新提案。
2. **T2 · 同类纠偏 ≥ 2 次**：提炼为防呆条款与反模式。
3. **T3 · 人机自治边界变化**：同步修订「先办后报 vs 停下请示」边界。
4. **T4 · 重大复盘或工具定型**：抽取稳定规律，淘汰失效步骤。
5. **T5 · 观点冲突裁决或推翻旧规**：以新换旧，绝不并列堆砌。
6. **T6 · 周期性双周/月度体检**：扫描近期纠偏记录，输出 ≤ 5 条「新增/修订/淘汰」候选，有增必有减。

## 二、防污染写入四步护栏
1. 先过滤：未来 ≥ 3 次同类任务还会复用吗？不是单仓细节吗？
2. 正确归位：全局硬红线进全局规则，动态事实进知识库，协作与表达方法进本 Skill。
3. 先提案、经确认再落盘，不静默写死一次性要求。
4. 改动后必运行 `python3 scripts/audit_output.py --self-check` 并同步各端。

## 三、变更日志
- `v0.1`：初始蒸馏骨架生成。
"""

    return {
        "SKILL.md": skill_md,
        "references/01-main-job-playbook.md": ref_01,
        "references/02-thinking-and-decisions.md": ref_02,
        "references/03-voice-and-writing.md": ref_03,
        "references/04-side-projects-and-life.md": ref_04,
        "references/05-evolution-protocol.md": ref_05,
        "scripts/audit_output.py": AUDIT_SCRIPT_TEMPLATE.replace("__SLUG__", slug),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize a <alias>-personal-skill directory structure.")
    parser.add_argument("--slug", required=True, help="Skill slug, lowercase hyphenated (e.g. alex-personal-skill)")
    parser.add_argument("--display-name", required=True, help="Person display name / primary alias")
    parser.add_argument("--internal-alias", help="Internal alias for main-job collaboration (defaults to display-name)")
    parser.add_argument("--public-alias", help="Public alias for external writing (defaults to display-name)")
    parser.add_argument("--target-dir", required=True, type=pathlib.Path, help="Destination skill directory")
    vis_group = parser.add_mutually_exclusive_group()
    vis_group.add_argument("--private", action="store_true", help="Mark as private personal skill (default)")
    vis_group.add_argument("--public", action="store_true", help="Mark as sanitized public example skill")
    parser.add_argument("--force", action="store_true", help="Overwrite existing files in target-dir")
    args = parser.parse_args()

    if not SLUG_RE.match(args.slug):
        print(f"Invalid --slug {args.slug!r}: must match ^[a-z0-9]+(?:-[a-z0-9]+)*$", file=sys.stderr)
        return 2

    target = args.target_dir.expanduser().resolve()
    if target.exists() and any(target.iterdir()) and not args.force:
        print(f"Target directory is not empty: {target} (pass --force to overwrite)", file=sys.stderr)
        return 2

    internal_alias = args.internal_alias or args.display_name
    public_alias = args.public_alias or args.display_name
    visibility = "public" if args.public else "private"

    files = build_files(args.slug, args.display_name, internal_alias, public_alias, visibility)
    for rel, content in files.items():
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        if rel.endswith(".py"):
            dest.chmod(dest.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    print(f"INITIALIZED {args.slug} at {target} ({len(files)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
