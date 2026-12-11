---
name: persona-distill
description: >-
  Rapidly distill a real person (founder, architect, PM, creator, or domain expert)
  into a structured, progressive-disclosure personal operating skill (<alias>-personal-skill)
  with deterministic style/desensitization checks, A/B blind testing, and incremental
  evolution rules. Use when the user asks to "distill a person", "create a personal skill",
  "clone someone's working style/decision rules", or "run persona distillation".
---

# Persona Distill（真人工作流与思维蒸馏元技能）

> 目标：把一个真实的人，从「静态档案 + 动态协作纠偏 + 两难访谈」蒸馏成**可执行、可检验、可持续演化**的个人操作技能包（`<alias>-personal-skill`）。

---

## 阶段总览（按顺序执行，不跳过验收）

| 阶段 | 核心动作 | 参考 / 工具 | 过关标准 |
| :--- | :--- | :--- | :--- |
| **Stage 0** | 定界与授权 | 本节清单 | 明确称呼切换表、私用/公开定位、Top 2 优先场景、数据源扫描授权 |
| **Stage 1** | 四路证据采集 | `scripts/mine_signals.py` + `references/interview-bank.md` | 拿到静态档案、近 30 天真实纠偏信号、正反语料、补盲访谈答案 |
| **Stage 2** | 三层拆解与建骨架 | `scripts/init_persona_skill.py` + `references/architecture-blueprint.md` | 划清全局规则 / 知识库指针 / Skill 边界，生成目标目录与门禁脚本 |
| **Stage 3** | 填充高密度内容 | `references/architecture-blueprint.md` | 写完 5 份 `references/*.md` 与定制版 `scripts/audit_output.py` |
| **Stage 4** | 自检与 A/B 盲测 | `audit_output.py --self-check` + `references/blind-test-rubric.md` | 脚本 0 报错；3–4 道真题盲测均达 ≥ 4/5「像本人」 |
| **Stage 5** | 挂载与演化接入 | 按需建软链 / 同步 | 接入对应 Agent 目录，并就位 `05-evolution-protocol.md` |

---

## Stage 0：定界与授权（动手前必问 4 件事）

1. **身份与称呼切换表**：内部花名、对外化名/账号名、私人/家庭称呼，各自适用哪些场合、哪些场合严禁混用。
2. **定位与密级**：仅做私有自用（允许含内部流程与知识库指针），还是对外公开样板（强制全脱敏）。
3. **首批优先场景（选 1–2 个）**：例如「主业研发与群协同」「架构与方案评审」「商业客户沟通」「自媒体写作」「生活/家庭辅助」。
4. **只读扫描授权**：确认允许扫描哪些本地目录或历史会话（如 Antigravity `transcript.jsonl`、Codex `state_5.sqlite`、Markdown 笔记目录）；未经明确授权绝不扫描。

---

## Stage 1：四路证据交叉采集

1. **静态真相源**：读取目标人物的个人简介、简历、线上主页、代表作、现有 SOP 或团队规范（只提炼长期规律，不抄流水账）。
2. **真实协作纠偏挖掘（高价值源）**：
   获得授权后，运行内置只读脚本从历史对话与文档中抽取“原则声明、表达纠偏、边界拍板、打回重做”原话（`<skill_dir>` 指本技能安装目录）：
   ```bash
   python3 <skill_dir>/scripts/mine_signals.py \
     --days 30 --sources agy,codex --out /tmp/persona_signals.md
   # 如需同时扫描本地笔记目录或远端同构机器：
   # python3 <skill_dir>/scripts/mine_signals.py \
   #   --days 30 --sources agy,codex,md --md-dir ~/notes --remote user@host --out /tmp/persona_signals.md
   ```
   > 脚本全程只读，默认跳过密钥类文件名并掩码 IPv4、Token、手机号与邮箱，结果按 4 个桶分好。
3. **正反语料对照**：收集 2–4 组「AI 初稿（被嫌弃版） vs 本人改定/亲自写就的终稿」。
4. **10 分钟补盲访谈**：对照 [references/interview-bank.md](references/interview-bank.md)，**只挑日志和文档里挖不出来的 3–5 个两难问题**一次发问，不发长问卷。

---

## Stage 2 & 3：三层解耦与骨架填充

动手写前先按 [references/architecture-blueprint.md](references/architecture-blueprint.md) 划清职责边界，**不要把 Skill 塞成臃肿简历**：
- **全局规则层**（如 `GEMINI.md` / `AGENTS.md`）：只留跨任务永远生效的 1–2 条硬红线；
- **动态事实库**（知识库 / 文档目录）：存放端口、当前项目进度、人员台账，Skill 内只留精确路径指针；
- **个人操作 Skill**（目标产物）：只装**思维标尺、场景流程、语感样例、密级切换、演化协议与门禁脚本**。

运行脚手架生成目标 Skill 骨架：
```bash
python3 <skill_dir>/scripts/init_persona_skill.py \
  --slug <alias>-personal-skill \
  --display-name "<对外化名/称呼>" \
  --internal-alias "<内部花名>" \
  --target-dir ~/.agents/skills/<alias>-personal-skill \
  --private
```

随后按 `references/architecture-blueprint.md` 填充目标目录中的 `SKILL.md`（≤ 220 行）和 5 份 `references/*.md`，并将目标人物的禁用字、行业黑话、敏感词写入生成的 `scripts/audit_output.py`。

---

## Stage 4 & 5：门禁自检、A/B 盲测与演化收口

1. **确定性门禁**：运行目标 Skill 自带的 `scripts/audit_output.py --self-check` 并测正反样例，确保 0 报错、0 敏感字面量泄露。
2. **真题 A/B 盲测**：按 [references/blind-test-rubric.md](references/blind-test-rubric.md) 挑选 3–4 道来自目标人物真实工作的高频考题，对比「不挂 Skill」与「挂载 Skill」的输出，由本人逐题按 5 维 Rubric 打分；任一维度 < 4/5 先修参考文档与正反样本再复测。
3. **挂载与后续演化**：确认验收通过后，按需软链到多端技能目录（如 `~/.codex/skills/`、`~/.claude/skills/`）；确认 `references/05-evolution-protocol.md` 里的 6 类触发机制已就位，后续每次纠偏只做增量更新（有增必有减）。
