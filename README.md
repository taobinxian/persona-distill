# persona-distill

快速把一个真实的人（创始人、技术架构师、产品经理、自媒体作者或领域专家）蒸馏为**可执行、可检验、可持续演化**的 Agent Skill（适配 Antigravity / Claude Code / OpenAI Codex / Cursor）。

## 为什么普通“人设 Prompt”不好用

1. **只抄简介，漏掉真实决策底线**：静态履历只能还原约 40% 的表面信息，真正的取舍标尺和忌讳藏在最近 30 天的纠偏、打回和边界拍板记录里。
2. **塞进单文件，越写越臃肿**：没有把「全局硬护栏 / 动态事实知识库 / 个人操作 Skill」三层拆开，事实很快过期，上下文却越烧越重。
3. **缺少密级与称呼切换**：内部协作、高层汇报、对外写作和私人生活混在同一份提示词里，极易串台泄密。
4. **写完就成死快照**：缺少确定性门禁脚本、A/B 盲测验收和增量演化触发规则。

`persona-distill` 把整套实战跑通的 5 阶段蒸馏方法与 2 个零依赖 Python CLI 打包成元技能，开箱即用。

## 5 阶段工作流概览

| 阶段 | 核心动作 | 配套工具 / 参考 |
| :--- | :--- | :--- |
| **Stage 0 · 定界授权** | 确定内部/对外/私人称呼切换表、密级、Top 2 优先场景与扫描授权 | `SKILL.md` |
| **Stage 1 · 四路采样** | 静态档案 + 只读挖掘近 30 天 AGY/Codex/Markdown 纠偏句 + 正反语料 + 10 分钟两难补盲访谈 | `scripts/mine_signals.py` + `references/interview-bank.md` |
| **Stage 2 · 三层解耦** | 划清全局规则 / 动态知识库指针 / 个人 Skill 边界，一键生成目标 Skill 骨架与审计脚本 | `scripts/init_persona_skill.py` + `references/architecture-blueprint.md` |
| **Stage 3 · 填充写透** | 按规范写完主业打法、反模式清单、语感 Few-shot、副线指针、演化协议并定制门禁词表 | `references/architecture-blueprint.md` |
| **Stage 4–5 · 验收演化** | 运行 `audit_output.py --self-check` + 3–4 道真题 A/B 盲测打分（≥ 4/5）+ 挂载多端 | `references/blind-test-rubric.md` |

## 仓库结构

```text
persona-distill/
├── SKILL.md
├── references/
│   ├── interview-bank.md
│   ├── architecture-blueprint.md
│   └── blind-test-rubric.md
├── scripts/
│   ├── mine_signals.py
│   └── init_persona_skill.py
├── skills/persona-distill/     # 标准发现结构（供 install.sh 与 skills CLI 使用）
├── install.sh
└── LICENSE
```

## 快速安装

### 方式一：一键脚本安装（推荐，零依赖）

```bash
git clone https://github.com/taobinxian/persona-distill.git
cd persona-distill
chmod +x install.sh
./install.sh --dry-run   # 预览安装目标目录
./install.sh             # 自动安装到本机已存在的 ~/.agents / ~/.codex / ~/.claude / ~/.cursor / ~/.gemini 目录
```

也可以指定单个目标目录：

```bash
./install.sh --skill-dir ~/.agents/skills
```

### 方式二：通过 `skills` CLI 安装

```bash
npx skills add taobinxian/persona-distill
```

## 安装后如何开始测试

安装完成后，在新会话里直接对你的 AI Agent 说一句：

> 用 `persona-distill` 帮我做一次个人蒸馏：先从我最近 30 天的对话记录和笔记里挖一下协作偏好，再问我几个关键问题，帮我生成一个 `<你的代号>-personal-skill`。

### 两个内置 CLI 也可以独立运行（Python 3，零第三方依赖）

1. **只读挖掘近 30 天高信号纠偏句（自动掩码 IP / Token / 手机号 / 邮箱）**：

```bash
python3 scripts/mine_signals.py --days 30 --sources agy,codex --out /tmp/signals.md
# 如果还要扫描本地 Markdown 笔记目录：
python3 scripts/mine_signals.py --days 30 --sources agy,codex,md --md-dir ~/notes --out /tmp/signals.md
```

2. **一键初始化目标人物的 `<alias>-personal-skill` 骨架（含自检与脱敏审计脚本）**：

```bash
python3 scripts/init_persona_skill.py \
  --slug alex-personal-skill \
  --display-name "Alex" \
  --internal-alias "阿力" \
  --target-dir ~/.agents/skills/alex-personal-skill \
  --private

python3 ~/.agents/skills/alex-personal-skill/scripts/audit_output.py --self-check
```

## License

MIT
