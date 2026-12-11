---
name: persona-distill
description: >-
  Rapidly distill a real person (founder, architect, PM, creator, or domain expert)
  into a structured, progressive-disclosure personal operating skill (<alias>-personal-skill)
  with deterministic style/desensitization checks, A/B blind testing, and incremental
  evolution rules. Works across Antigravity, Claude Code, Codex, DSH, WorkBuddy, CodeBuddy,
  Qoder, QoderWork, Trae, Qianwen, and Doubao. Use when asked to "distill a person",
  "create a personal skill", "clone someone's working style", or "run persona distillation".
---

# Persona Distill（真人工作流与思维蒸馏元技能）

> 目标：把一个真实的人，从「静态档案 + 全局规则 + 动态协作纠偏 + 两难访谈」蒸馏成**可执行、可检验、可持续演化**的个人操作技能包（`<alias>-personal-skill`）。

---

## 阶段总览（按顺序执行，不跳过验收）

| 阶段 | 核心动作 | 参考 / 工具 | 过关标准 |
| :--- | :--- | :--- | :--- |
| **Stage 0** | 体检、分流与定界 | `references/onboarding-and-preflight.md` | 跑完预检、提醒前置登录（如钉钉 `dws`）、确认称呼/密级/优先场景 |
| **Stage 1** | 五路证据采集 | `scripts/mine_signals.py` + `references/interview-bank.md` | 静态档案、全局规则、近 30 天纠偏信号、正反语料、补盲访谈答案 |
| **Stage 2** | 三层拆解与建骨架 | `scripts/init_persona_skill.py` + `references/architecture-blueprint.md` | 划清全局规则 / 知识库指针 / Skill 边界，生成目录或单文件卡 |
| **Stage 3** | 填充高密度内容 | `references/architecture-blueprint.md` | 写完 5 份 `references/*.md` 与定制版 `audit_output.py`（或单文件指令卡） |
| **Stage 4** | 自检与 A/B 盲测 | `audit_output.py --self-check` + `references/blind-test-rubric.md` | 脚本 0 报错；向用户呈上 3 道真题及 A/B 回答，5 个维度均获至少 4 分（用户明确跳过时除外） |
| **Stage 5** | 挂载与用起来指引 | `references/onboarding-and-preflight.md` | 接入目标端或导入桌面端，并就位 `05-evolution-protocol.md` |

---

## Stage 0：运行时预检、分流与定界

1. **先跑预检与分流**（按 [references/onboarding-and-preflight.md](references/onboarding-and-preflight.md)）：
   - 若当前环境有 Shell 能力，先执行 1 秒钟只读预检：
     ```bash
     python3 <skill_dir>/scripts/mine_signals.py --preflight
     ```
   - 根据预检结果与用户想采的数据源，**主动做前置提醒**：若想采钉钉但未安装/未登录 `dws`，停下来提醒先登录或改用导出聊天文本；若无本地历史也不强求命令行，直接走「2–3 份日常文档」或「6–8 题零资料冷启动」。
2. **确认 4 项定界**：① 内部/对外/私人称呼切换表；② 私有自用还是脱敏公开；③ 首批最想保的 1–2 个高频场景；④ 数据源只读授权与脱敏安全提醒（禁贴密钥/未脱敏客户机密）。
3. **双轨执行模式**：
   - **完整本地模式**（Antigravity / Claude Code / Codex / DSH / Qoder / QoderWork / WorkBuddy / CodeBuddy / Trae）：运行 Python 脚本、生成多文件 Skill 并执行 `--self-check`。
   - **轻量办公 / 纯对话模式**（豆包办公、普通版豆包、千问网页/无 Shell 端）：跳过脚本，靠代表作 + 两难访谈，按 `architecture-blueprint.md` 第四节输出单文件个人操作指令卡。

---

## Stage 1：五路证据交叉采集

1. **静态真相源**：读取个人简介、简历、线上主页、代表作、现有 SOP 或团队规范（只提炼长期规律，不抄流水账）。**读取纪律：禁止对知识库根目录做全库递归 `glob`**，先读索引再精准读目标子目录，避开隔离/密钥区。
2. **已有全局规则回读（防漏硬约束）**：征得授权后，同步只读用户现有的全局规则文件（如 `~/.gemini/GEMINI.md`、`~/.codex/AGENTS.md`、`~/.claude/CLAUDE.md`、`~/.qoder/AGENTS.md`、`~/.workbuddy/AGENTS.md`），防止漏掉已固化的硬件、算力、模型配额或审批红线。
3. **真实协作纠偏与规则挖掘**：
   完整本地模式下，运行内置只读脚本抽取“原则声明、表达纠偏、边界拍板、打回重做”原话：
   ```bash
   python3 <skill_dir>/scripts/mine_signals.py \
     --days 30 --sources agy,codex,rules --out /tmp/persona_signals.md
   # 如需附带笔记目录、聊天导出文件或远端同构主机：
   # python3 <skill_dir>/scripts/mine_signals.py \
   #   --days 30 --sources agy,codex,rules,md --md-dir ~/notes \
   #   --text-file ~/chat_export.txt --remote user@host --out /tmp/persona_signals.md
   ```
   > 脚本全程只读，跳过密钥类文件名并自动掩码 IPv4、Token、手机号与邮箱。在 macOS 沙箱环境下写 `/tmp` 时优先传物理路径 `/private/tmp/...`。
4. **正反语料对照**：收集 2–4 组「AI 初稿（被嫌弃版） vs 本人改定/亲自写就的终稿」。
5. **10 分钟补盲访谈**：对照 [references/interview-bank.md](references/interview-bank.md)，**只挑上面 4 路挖不出来的 3–5 个两难问题**一次发问（零资料冷启动可扩展至 6–8 题）。

---

## Stage 2 & 3：三层解耦与骨架填充

动手写前先按 [references/architecture-blueprint.md](references/architecture-blueprint.md) 划清职责边界，**不要把 Skill 塞成臃肿简历**：
- **全局规则层**：只留跨任务永远生效的 1–5 条硬红线；
- **动态事实库**：存放端口、当前项目进度、人员台账，Skill 内只留精确路径指针；
- **个人操作 Skill**（目标产物）：只装**思维标尺、场景流程、语感样例、密级切换、演化协议与门禁脚本**。

运行脚手架生成目标 Skill 骨架（无 Shell 环境时按 `architecture-blueprint.md` 第四节输出单文件指令卡）：
```bash
python3 <skill_dir>/scripts/init_persona_skill.py \
  --slug <alias>-personal-skill \
  --display-name "<对外化名/称呼>" \
  --internal-alias "<内部花名>" \
  --target-dir ~/.agents/skills/<alias>-personal-skill \
  --private
```

随后按 `references/architecture-blueprint.md` 填充 `SKILL.md`（≤ 220 行）和 5 份 `references/*.md`，并将目标人物的禁用字、行业黑话、敏感词写入 `scripts/audit_output.py`。

规则文档必须逐字列出禁用词时，在对应行尾加内置注释 `<!-- audit:ignore-line -->`，或用成对的 `<!-- audit:ignore-start -->` 与 `<!-- audit:ignore-end -->` 包裹清单。保留原有门禁，自检仍扫描敏感信息并对未闭合或孤立的标记报错。

---

## Stage 4 & 5：门禁自检、A/B 盲测与收口交付

1. **确定性门禁**：运行目标 Skill 自带的 `scripts/audit_output.py --self-check` 并测正反样例，确保 0 报错、0 敏感字面量泄露。
2. **真题 A/B 盲测**。用户明确要求跳过整项盲测时，记录为「已跳过」。其余情况，自检通过后 Agent 必须按 [references/blind-test-rubric.md](references/blind-test-rubric.md) 从采集证据中选出 3 道真题，生成未加载和已加载 Skill 的两份回答，逐题直接呈给用户按 5 个维度盲评。仅运行 `--self-check` 或提示用户自行打分均未完成 Stage 4。任一维度低于 4/5 时，先修参考文档与正反样本再复测。
3. **收口交付与“用起来”指引**：按 `references/onboarding-and-preflight.md` 第四节给出对应客户端的操作指引（放到哪个技能目录 / 拖入哪个上传入口 / 复制到哪），并确认 `05-evolution-protocol.md` 已就位，后续纠偏只做增量更新（有增必有减）。
