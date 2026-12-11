import json
import os
import runpy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MIRROR = ROOT / "skills/persona-distill"
VOICE = "references/03-voice-and-writing.md"
LINE_BUDGETS = {
    "SKILL.md": 220,
    "references/01-main-job-playbook.md": 160,
    "references/02-thinking-and-decisions.md": 120,
    VOICE: 120,
    "references/04-side-projects-and-life.md": 120,
    "references/05-evolution-protocol.md": 120,
}
BANNED = chr(0x625B)
BUZZWORD = "\u8d4b\u80fd"
FAKE_TOKEN = "sk-" + "synthetic" * 2
FAKE_PHONE = "13" + chr(0x0660) * 9


def run_script(script, *args, input_text=None, env=None):
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=ROOT,
        input=input_text,
        capture_output=True,
        text=True,
        env=env,
    )


class AuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.skill = Path(temp.name) / "skill"
        result = run_script(
            ROOT / "scripts/init_persona_skill.py",
            "--slug", "sample-personal-skill",
            "--display-name", "Example Alias",
            "--target-dir", str(self.skill),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.script = self.skill / "scripts/audit_output.py"

    def audit(self, *args, input_text=None, expected_status=0):
        result = run_script(self.script, *args, input_text=input_text)
        self.assertEqual(result.returncode, expected_status, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_new_scaffold_passes_self_check(self):
        report = self.audit("--self-check")
        self.assertEqual(report["error_count"], 0)
        self.assertEqual(report["warning_count"], 0)
        self.assertEqual(report.get("line_budgets"), LINE_BUDGETS)

    def test_ignore_line_does_not_open_a_block(self):
        for lines in (
            [f"{BANNED} {BUZZWORD} <!-- audit:ignore-line -->", BANNED],
            [f"value = {BANNED!r}  # audit:ignore-line", f"value = {BANNED!r}"],
        ):
            with self.subTest(marker=lines[0].split("audit:", 1)[-1], size=len(lines)):
                report = self.audit(input_text="\n".join(lines), expected_status=1)
                self.assertEqual(
                    [(error["line"], error["rule"]) for error in report["errors"]],
                    [(2, "banned-char")],
                )

    def test_paired_blocks_exempt_both_marker_lines_and_contents(self):
        for lines in (
            [
                f"{BANNED} <!-- audit:ignore-start -->",
                BUZZWORD,
                f"{BANNED} <!-- audit:ignore-end -->",
            ],
            [
                f"value = {BANNED!r}  # audit:ignore-start",
                f"value = {BUZZWORD!r}",
                f"value = {BANNED!r}  # audit:ignore-end",
            ],
            [
                "# audit:ignore-start",
                "# audit:ignore-start",
                f"value = {BANNED!r}",
                "# audit:ignore-end",
                "# audit:ignore-end",
            ],
        ):
            with self.subTest(marker=lines[0].split("audit:", 1)[-1], size=len(lines)):
                self.assertEqual(self.audit(input_text="\n".join(lines))["error_count"], 0)

    def test_unclosed_blocks_report_opening_lines_and_scan_contents(self):
        for lines in (
            ["<!-- audit:ignore-start -->", BANNED],
            ["# audit:ignore-start", "# audit:ignore-start", BANNED, "# audit:ignore-end"],
            ["# audit:ignore-start", "# audit:ignore-start", BANNED],
        ):
            with self.subTest(marker=lines[0].split("audit:", 1)[-1], size=len(lines)):
                report = self.audit(input_text="\n".join(lines), expected_status=1)
                self.assertIn("banned-char", {error["rule"] for error in report["errors"]})
                starts = [
                    error["line"] for error in report["errors"]
                    if error["rule"] == "unclosed-ignore-block"
                ]
                self.assertEqual(starts, [1, 2] if len(lines) == 3 else [1])

    def test_orphan_end_is_an_error(self):
        report = self.audit(input_text="# audit:ignore-end", expected_status=1)
        self.assertEqual([error["rule"] for error in report["errors"]], ["orphan-ignore-end"])

    def test_marker_mentions_and_strings_are_not_comments(self):
        for suffix, text, line in (
            (".md", f"说明 `<!-- audit:ignore-start -->` 和 `audit:ignore-line`\n{BANNED}", 2),
            (".md", f"```md\n<!-- audit:ignore-start -->\n```\n{BANNED}", 4),
            (".md", f"`示例\n<!-- audit:ignore-start -->\n说明`\n{BANNED}", 4),
            (
                ".md",
                f"<!-- 普通注释\n<!-- audit:ignore-start -->\n{BANNED}",
                3,
            ),
            (".py", f'value = """\n# audit:ignore-start\n"""\nvalue = {BANNED!r}', 4),
            (".py", f'value = "# audit:ignore-line" + {BANNED!r}', 1),
        ):
            with self.subTest(suffix=suffix, banned_line=line):
                path = self.skill / f"example{suffix}"
                path.write_text(text, encoding="utf-8")
                report = self.audit("--file", str(path), expected_status=1)
                self.assertEqual(
                    [(error["line"], error["rule"]) for error in report["errors"]],
                    [(line, "banned-char")],
                )

    def test_markdown_examples_and_html_attributes_do_not_exempt_style(self):
        path = self.skill / "example.md"
        for text, line in (
            (f"> ~~~md\n> {BANNED} <!-- audit:ignore-line -->\n> ~~~", 2),
            (f"- ~~~md\n  {BANNED} <!-- audit:ignore-line -->\n  ~~~", 2),
            (f"<script>\n{BANNED} <!-- audit:ignore-line -->\n</script>", 2),
            (
                f'<span title="\n<!-- audit:ignore-start -->\n{BANNED}\n'
                '<!-- audit:ignore-end -->\n">Example</span>',
                3,
            ),
        ):
            with self.subTest(banned_line=line):
                path.write_text(text, encoding="utf-8")
                report = self.audit("--file", str(path), expected_status=1)
                self.assertEqual(
                    [(error["line"], error["rule"]) for error in report["errors"]],
                    [(line, "banned-char")],
                )

    def test_unmatched_backticks_in_separate_paragraphs_do_not_hide_comments(self):
        text = f"Open `\n\n{BANNED} <!-- audit:ignore-line -->\n\nClose `"
        self.assertEqual(self.audit(input_text=text)["error_count"], 0)

    def test_fenced_python_comment_in_stdin_is_only_an_example(self):
        report = self.audit(
            input_text=f"```python\n# audit:ignore-start\n```\n{BANNED}",
            expected_status=1,
        )
        self.assertEqual(
            [(error["line"], error["rule"]) for error in report["errors"]],
            [(4, "banned-char")],
        )

    def test_exempt_block_still_rejects_sensitive_literals(self):
        voice = self.skill / VOICE
        voice.write_text(
            f"<!-- audit:ignore-start -->\n{BANNED} {FAKE_TOKEN} {FAKE_PHONE}\n"
            "<!-- audit:ignore-end -->\n",
            encoding="utf-8",
        )
        report = self.audit("--self-check", expected_status=1)
        self.assertEqual(
            [(error["file"], error["line"], error["rule"]) for error in report["errors"]],
            [(VOICE, 2, "sensitive-literal"), (VOICE, 2, "sensitive-literal")],
        )

    def test_voice_reference_must_exist_and_fit_line_budget(self):
        voice = self.skill / VOICE
        voice.write_text("# Style\n" * 120, encoding="utf-8")
        self.audit("--self-check")
        voice.write_text("# Style\n" * 121, encoding="utf-8")
        report = self.audit("--self-check", expected_status=1)
        self.assertTrue(any(
            error["file"] == VOICE and "120-line budget" in error["detail"]
            for error in report["errors"]
        ))
        skill_md = self.skill / "SKILL.md"
        skill_md.write_text("# Skill without links\n", encoding="utf-8")
        voice.unlink()
        report = self.audit("--self-check", expected_status=1)
        self.assertTrue(any(
            error["file"] == VOICE and "Missing" in error["detail"]
            for error in report["errors"]
        ))


class SignalMiningTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)}
        self.script = ROOT / "scripts/mine_signals.py"

    def mine(self, *args):
        result = run_script(self.script, *args, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_templates_do_not_consume_correction_quota_and_redaction_still_applies(self):
        details = "请按规则生成报告并汇报结果。" * 10
        automated = [
            "请按规则执行 report --fetch-only",
            "执行每日检查并按规则汇报",
            "（参考示例）执行每日检查并按规则汇报",
            "每日 09:00 执行检查并按规则汇报",
            "按 reporting 技能执行每日检查并按规则汇报",
            "按 <reporting> 技能执行每日检查并按规则汇报",
            "  Scheduled task: check the report and follow the rules",
            "Cron job: check the report and follow the rules",
            f"运行 scripts/report.sh 并汇报结果。{details}",
            f"运行 /report.sh 并汇报结果。{details}",
            f"运行 report.sh 并汇报结果。{details}",
            f"用 date '+%Y-%m-%d' 生成日期。{details}",
        ]
        correction = f"语气太啰嗦，请精简。示例字段 {FAKE_TOKEN} 和 {FAKE_PHONE} 请脱敏。"
        notes = self.home / "sample.txt"
        notes.write_text("\n".join([*automated, correction]), encoding="utf-8")
        args = ("--sources", "", "--text-file", str(notes), "--max-per-bucket", "1")
        data = json.loads(self.mine(*args, "--format", "json"))
        self.assertEqual(data.get("skipped_automated_prompts"), len(automated))
        samples = data["buckets"]["style_corrections"]
        self.assertEqual(len(samples), 1)
        self.assertEqual(samples[0]["text"], correction.replace(FAKE_TOKEN, "<TOKEN>").replace(FAKE_PHONE, "<PHONE>"))
        self.assertEqual(data["buckets"]["principles_and_rules"], [])
        self.assertIn(f"已过滤 {len(automated)} 条定时或自动化提示词", self.mine(*args))

    def test_short_manual_shell_correction_is_kept(self):
        notes = self.home / "sample.txt"
        correction = "别用 scripts/report.sh 的旧输出，语气要精简。"
        notes.write_text(correction, encoding="utf-8")
        data = json.loads(self.mine("--sources", "", "--text-file", str(notes), "--format", "json"))
        self.assertEqual(data.get("skipped_automated_prompts"), 0)
        self.assertEqual(data["buckets"]["style_corrections"][0]["text"], correction)

    def test_explicit_corrections_about_scheduled_tasks_are_kept(self):
        notes = self.home / "sample.txt"
        corrections = [
            "以后不要默认带 --fetch-only，只有明确要求时才用。",
            "每日 09:00 的报告语气太啰嗦，以后请先写结论。",
            "别用 scripts/report.sh 的旧输出，语气要精简。" + "先给结论，再给证据。" * 12,
        ]
        notes.write_text("\n".join(corrections), encoding="utf-8")
        data = json.loads(self.mine("--sources", "", "--text-file", str(notes), "--format", "json"))
        self.assertEqual(data.get("skipped_automated_prompts"), 0)
        self.assertEqual(
            [item["text"] for item in data["buckets"]["rejections_and_antipatterns"]],
            [corrections[0], corrections[2]],
        )
        self.assertEqual(
            [item["text"] for item in data["buckets"]["style_corrections"]],
            corrections[1:],
        )

    def test_workbuddy_ai_rules_are_detected_and_mined(self):
        rule_dir = self.home / ".workbuddy-ai"
        rule_dir.mkdir()
        for name in ("AGENTS.md", "CLAUDE.md"):
            (rule_dir / name).write_text(f"默认规则来自 {name} 示例，输出结论后给证据。", encoding="utf-8")
        found = json.loads(self.mine("--preflight"))["detected_local_sources"]["global_rules_found"]
        self.assertIn(".workbuddy-ai/AGENTS.md", found)
        self.assertIn(".workbuddy-ai/CLAUDE.md", found)
        data = json.loads(self.mine("--sources", "rules", "--format", "json"))
        self.assertEqual(
            {item["source"] for item in data["buckets"]["principles_and_rules"]},
            {"rule:.workbuddy-ai/AGENTS.md", "rule:.workbuddy-ai/CLAUDE.md"},
        )

    def test_remote_filter_count_is_added_and_legacy_results_still_merge(self):
        merge_results = runpy.run_path(str(self.script))["merge_results"]
        local = {"skipped_automated_prompts": 2, "buckets": {}}
        remote = {"skipped_automated_prompts": 3, "buckets": {}}
        self.assertEqual(merge_results(local, remote, 10)["skipped_automated_prompts"], 5)
        self.assertEqual(
            merge_results(local, {"buckets": {}}, 10)["skipped_automated_prompts"], 5
        )


class MirrorTests(unittest.TestCase):
    def test_installable_files_are_byte_identical(self):
        def files(root):
            return {Path("SKILL.md")} | {
                path.relative_to(root)
                for folder in ("references", "scripts")
                for path in (root / folder).rglob("*")
                if path.is_file()
            }

        originals = files(ROOT)
        self.assertEqual(originals, files(MIRROR))
        for path in sorted(originals):
            with self.subTest(path=path):
                self.assertEqual((ROOT / path).read_bytes(), (MIRROR / path).read_bytes())


if __name__ == "__main__":
    unittest.main()
