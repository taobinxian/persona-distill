# persona-distill

快速把一个真实的人（自己、创始人、架构师、产品经理、自媒体作者或领域专家）蒸馏为**可执行、可检验、可持续演化**的个人操作技能（`<alias>-personal-skill`）。

支持海内外主流 Agent 与国产智能体：**WorkBuddy / CodeBuddy、千问办公 / Qwen Code、Qoder / QoderWork、豆包办公 / 普通版豆包、DSH（DeepSeek Harness）、Trae、Antigravity、Claude Code、OpenAI Codex、Cursor**。

---

## 为什么普通“人设 Prompt”不好用

1. **只抄简介，漏掉真实决策底线**：静态履历只能还原约 40% 的表面信息，真正的取舍标尺和忌讳藏在全局规则与最近 30 天的纠偏、打回和拍板记录里。
2. **塞进单文件，越写越臃肿**：没有把「全局硬护栏 / 动态事实知识库 / 个人操作 Skill」三层拆开，事实很快过期，上下文越烧越重。
3. **缺少密级与称呼切换**：内部协作、高层汇报、对外写作和私人生活混在同一份提示词里，极易串台泄密。
4. **写完就成死快照**：缺少确定性门禁脚本、A/B 盲测验收和增量演化触发规则。

---

## 小白 3 步零代码上手（不用会 Git 或 Python）

### 路径 A：用「豆包办公 / 千问办公 / WorkBuddy / QoderWork」桌面端
1. **拿到技能包**：在本页面右上角点 `Code → Download ZIP` 下载并解压（或直接收朋友发来的 `persona-distill.zip`）。
2. **拖进客户端**：打开客户端的「技能 / 我的技能 → 上传或导入技能」，把解压后的 `skills/persona-distill` 文件夹（或 `persona-distill.zip`）拖进去。
3. **发一句话开跑**：新开对话直接发：
   > 用 `persona-distill` 帮我蒸馏一份我自己的个人技能。先问我几个关键问题，我也可以给你发 2 篇我平时写的东西。

### 路径 B：用「普通版豆包 / 网页版千问」（连安装都免）
1. 点开本仓库的 [`SKILL.md`](./SKILL.md)，点右上角 `Copy raw file` 复制全文。
2. 粘贴到对话框里，顺手附上你的简历/简介或 2 篇自己写过的周报/文章（没有文件也没关系），再加一句：
   > 请严格按上面这份 `persona-distill` 的流程走，先告诉我你要采哪些资料或直接开始两难访谈，帮我生成我的个人指令卡。

---

## 全平台适配与安装矩阵（国产 + 海外）

| 客户端 / 平台 | 安装方式 | 运行模式 | 备注 |
| :--- | :--- | :--- | :--- |
| **Antigravity / Claude Code / Codex / Cursor** | `./install.sh` 或 `npx skills add taobinxian/persona-distill` | 完整本地模式 | 自动识别 `~/.agents`、`~/.claude`、`~/.codex`、`~/.cursor`、`~/.gemini/*` |
| **WorkBuddy / CodeBuddy** | `./install.sh` 或客户端导入 ZIP | 完整本地模式 | 自动识别 `~/.workbuddy`、`~/.workbuddy-ai`、`~/.codebuddy` |
| **Qoder / QoderWork** | `./install.sh` 或客户端导入 | 完整本地模式 | 自动识别 `~/.qoder`、`~/.qoder-cn`、`~/.qoderwork` |
| **千问办公 / Qwen Code** | `npx skills add taobinxian/persona-distill --agent qianwen` 或 `./install.sh` | 本地 / 轻量混合 | 自动识别 `~/.qwen`；无 Shell 时自动切单文件指令卡 |
| **DSH（DeepSeek Harness）** | `./install.sh` | 完整本地模式 | 自动识别 `~/.dsh`；无头模式注意事项见下文 |
| **Trae / OpenClaw / QClaw** | `./install.sh` | 完整本地模式 | 自动识别 `~/.trae`、`~/.trae-cn`、`~/.openclaw`、`~/.qclaw` |
| **豆包办公（豆包工作）** | 界面上传 `skills/persona-distill` 或 ZIP（本脚本若检测到桌面工作区也会自动安装） | 办公文档 / 单文件模式 | 菜单：办公任务 → 技能·连接器·伙伴 → 我的技能 → 新建/上传技能 |
| **普通版豆包 / 网页版千问** | 无需安装，直接粘贴 `SKILL.md` 内容 | 纯对话降级模式 | 全程靠 2–3 份代表作 + 6–8 题访谈产出单文件指令卡 |

### 命令行一键安装与打 ZIP 发同事

```bash
git clone https://github.com/taobinxian/persona-distill.git
cd persona-distill
chmod +x install.sh

./install.sh --dry-run                    # 预览本机探测到的 Agent 技能目录
./install.sh                              # 自动安装到本机已存在的所有 Agent 技能目录
./install.sh --skill-dir ~/.dsh/skills    # 或指定安装到单个目录
./install.sh --export-zip /tmp/persona-distill.zip   # 导出干净 ZIP，直接发给不会命令行的同事拖入客户端
```

---

## 运行前还要准备什么？（自动体检与按需提醒）

1. **没有 Python、没有本地对话历史、甚至手头没文件都能跑**：技能内置 `references/onboarding-and-preflight.md` 与 `mine_signals.py --preflight`。运行时会先体检，如果没有本地历史，会自动切换到「丢 2–3 份周报/方案」或「6–8 题零资料访谈」。
2. **如果你想让它采集钉钉群或钉钉文档**：只有当你明确要求采钉钉数据时，它才会检查本机 `dws` CLI 是否安装和已登录；若未登录，会停下来提醒你先完成 `dws` 登录（提示清代理直连），或者让你直接复制几段聊天记录贴过来。
3. **隐私提醒**：别把账号密码、API Key、手机号或未脱敏客户合同贴进公开云端模型；生成的私有个人技能只留在本地或私人工作区，不要推到公开仓。

---

## 5 阶段工作流概览

| 阶段 | 核心动作 | 配套工具 / 参考 |
| :--- | :--- | :--- |
| **Stage 0 · 体检与定界** | 环境分流、按需提醒前置登录（如 `dws`）、确认称呼切换表/密级/优先场景 | `references/onboarding-and-preflight.md` |
| **Stage 1 · 五路采样** | 静态档案 + 全局规则回读 + 30 天纠偏挖掘 + 正反语料 + 10 分钟两难补盲访谈 | `scripts/mine_signals.py` + `references/interview-bank.md` |
| **Stage 2 · 三层解耦** | 划清全局规则 / 动态知识库指针 / 个人 Skill 边界，生成骨架与审计脚本 | `scripts/init_persona_skill.py` + `references/architecture-blueprint.md` |
| **Stage 3 · 填充内容** | 写完主业打法、反模式清单、语感 Few-shot、副线指针、演化协议与门禁词表 | `references/architecture-blueprint.md` |
| **Stage 4–5 · 盲测与收口** | 运行 `audit_output.py --self-check` + 3–4 道真题 A/B 盲测（≥ 4/5）+ 客户端挂载指引 | `references/blind-test-rubric.md` |

---

## DSH（DeepSeek Harness）无头模式实测注意事项

若你在服务端或 CI 环境使用 `dsh --profile headless` 跑自动蒸馏，实测有两点需要注意：

1. **`credentials` 默认关闭**：`dsh-headless` 默认禁用交互式凭据存储，需在启动环境导出 API Key，或通过 `--patch` 启用 `credentials`（`- id: credentials` / `disabled: false`）。
2. **macOS `/tmp` 软链限制**：macOS 上 `/tmp` 指向 `/private/tmp`，传 `--add-dir /tmp/...` 会被沙箱拒绝。建议直接 `cd /private/tmp/<work>` 运行，省略多余 `--add-dir` 或一律传物理路径 `/private/tmp/...`。

---

## 独立 CLI 用法（Python 3，零第三方依赖）

```bash
# 1. 运行环境与前置依赖体检
python3 scripts/mine_signals.py --preflight

# 2. 只读挖掘近 30 天高信号纠偏与全局规则（自动掩码 IP / Token / 手机号 / 邮箱）
python3 scripts/mine_signals.py --days 30 --sources agy,codex,rules --out /tmp/signals.md
# 附带本地笔记目录或聊天导出文本：
python3 scripts/mine_signals.py --days 30 --sources agy,codex,rules,md --md-dir ~/notes --text-file ~/chat.txt --out /tmp/signals.md

# 3. 一键初始化目标人物的 <alias>-personal-skill 骨架（含自检与脱敏审计脚本）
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
