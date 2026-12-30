# AI 团队编码编排平台（Taskflow 课程项目）

> 把「需求讨论 → 规格确认 → 真实模型评审 → 工作流编排 → 沙箱执行与验收 → 可运行交付物」做成一条可回查、可复现、可人工控制的本地工作台。Python 主线（P1–P6）负责编排内核、质量门禁、沙箱执行与持久化；P6 提供 Python 标准库单端口 HTTP API 与原生 JavaScript 工作台，无需前端构建工具即可运行。
>
> **核心原则**：不伪造真实执行、不写假绿灯、确定性离线可复现、人工门禁不可绕过、差距如实说明。
>
> 仓库：[And7891111/agentcode-multiagent](https://github.com/And7891111/agentcode-multiagent) · 全景工程笔记：[送审/工程笔记.md](送审/工程笔记.md) · 送检清单：[docs/submission-checklist.md](docs/submission-checklist.md)

---

## 项目定位

### 背景与目标

软件工程课程项目常见的断点是：需求写在文档里、任务表写在表格里、代码由人手写，三者之间没有可追踪的链路，出错了也难以复盘。Taskflow 把这条链路固化成一个可运行的工作台：

```text
项目输入 / Agent 讨论生成规格
→ 需求基线确认 → 架构 Agent 生成 Design Spec → 设计确认并冻结规格
→ 真实模型四角色评审（可选，需已冻结规格）
→ 流程画布（DAG 校验与波次） → 锁定工作流版本（SHA256 digest）
→ 创建试运行 → 推进开发/测试节点 → 人工门禁
→ 生成前后端交付物 → 真实启动冒烟 → 启动应用 / 按意见重新生成 / 回退
→ 历史任务与证据回查
```

### 定位边界

- 面向**大学软件工程课程答辩与流程验证**，不是线上生产部署。
- 课程目标是可复用的研发流程与可追溯证据链；具体业务应用（校园寻宝打卡挑战赛、记账簿等）是验证流程的案例，不是项目唯一目标。
- 两条执行路径明确区分：无密钥时走本地规则与确定性 mock（不声称生成实际软件）；配置 `LLM_API_KEY` 后走真实模型，并保留调用引用与 token 用量。
- 与仓库早期 1–6 号分工留档（`docs/team-roles.md`）不同，当前实现口径以 **P1 编排内核 / P2 分解 Agent / P3 质量门禁 / P4 沙箱执行 / P5 前端与报告 / P6 集成骨架** 为准。

---

## 送审

本节集中提供答辩与送检所需材料入口。主项目公开库：[And7891111/agentcode-multiagent](https://github.com/And7891111/agentcode-multiagent)（与本地工作区同步，已排除 `.env`、数据库与运行产物）。

### 案例项目短介及库链接

**总体介绍**：以下三个案例覆盖「校园活动打卡、英语学习背诵、个人预算记账」三类不同业务场景，均由本平台同一条流程产出——从自然语言输入经讨论与规格确认冻结基线，再由工作流试运行生成真实可运行的 Python 标准库后端与中文静态前端，并完成启动与接口冒烟。它们用于验证平台并非固定模板演示：同一编排与生成链路能产出页面结构、接口集合和持久化方式都不同的应用（寻宝案例使用 `data.json` 原子落盘并通过重启持久化冒烟，另两例使用内存状态）；每个交付物均保留 `manifest.json` 与 `smoke.json` 作为生成与验收证据，公开仓库收录 `app.py`、`index.html`、`README.md`、`manifest.json`、`smoke.json`（寻宝案例另含 `data.json`）。

| 案例项目 | 简介 | 公开仓库 |
| --- | --- | --- |
| 校园寻宝打卡挑战赛 | 路线与打卡点配置、队伍报名、按序打卡、排行榜、统计与管理后台（`/api/routes`、`/api/teams`、`/api/checkins`、`/api/leaderboard`、`/api/admin/*`），`data.json` 原子落盘并做重启持久化冒烟 | [仓库链接](https://github.com/And7891111/campus-scavenger-hunt) |
| 考研英语单词背诵网站 MVP | 词书与今日背诵计划、答题与拼写测试、错词本、学习统计、设置与导入导出（`/api/books`、`/api/plan/today`、`/api/wrong`、`/api/spelling/test`、`/api/export`、`/api/upload`） | [仓库链接](https://github.com/And7891111/kaoyan-vocab-mvp) |
| 个人预算记账系统（一期） | 收支分类、月度预算、账目增删改查、报表与 CSV 导出（`/api/categories`、`/api/budgets`、`/api/expenses`、`/api/report`、`/api/export.csv`） | [仓库链接](https://github.com/And7891111/personal-budget-ledger) |

本地对应交付物目录：`artifacts/deliverables/TRIAL-a910cdbce47b4dbb8984720e3b6c6ea6`（寻宝）、`TRIAL-e9808e1413624a16934d84547111c0d8`（考研单词）、`TRIAL-022788cbd6ac422e9f89af5ea9bf7912`（记账）。

### 预答辩 PPT 链接

- [预答辩 PPT](送审/预答辩ppt.pptx)
- [详细流程细节 PPT](送审/详细流程细节.pptx)（本 README 的工作台与案例截图出自该 PPT）

### 各辅助材料链接

| 材料 | 链接 |
| --- | --- |
| 全景工程笔记 | [送审/工程笔记.md](送审/工程笔记.md) |
| 送检清单 | [docs/submission-checklist.md](docs/submission-checklist.md) |
| 测试报告 | [docs/test-report.md](docs/test-report.md) |
| 当前架构 | [docs/current-architecture.md](docs/current-architecture.md) |
| 质量标准 | [docs/quality-standard.md](docs/quality-standard.md) |
| 团队分工 | [docs/team-roles.md](docs/team-roles.md) |
| 演示脚本 | [docs/p6-demo-script.md](docs/p6-demo-script.md) |
| 验收用例 | [docs/p6-acceptance-cases.md](docs/p6-acceptance-cases.md) |
| 证据模板 | [docs/p6-evidence-templates.md](docs/p6-evidence-templates.md) |
| 自动化验证证据 | [docs/evidence/verification.json](docs/evidence/verification.json) |
| 浏览器端到端证据 | [docs/evidence/browser-e2e.json](docs/evidence/browser-e2e.json) |
| 发布包 | `release/taskflow-course-demo-v1.0.0.zip`（由 `python -m p6 package` 生成，不随公开库提交） |
| 早期案例公开库 | [And7891111/case-project-1](https://github.com/And7891111/case-project-1) |

---

## 当前已完成能力

### 模块总览

| 模块 | 当前状态与主要能力 |
| --- | --- |
| **P1 编排内核** | 架构 Agent、Design Spec 交接、版本锁定与 digest、执行控制（暂停/恢复/重试/取消）、条件编排、事件与运行记录、Mermaid 导出；`orchestrator/core/` |
| **P2 分解 Agent** | 需求规格解析、任务图与验收条件生成、循环/未知依赖/空交付物校验；`orchestrator/decomposer/` |
| **P3 质量门禁** | 规则版计划评审（结构/交付物/验收条件/可追溯性四维打分，`PASS_SCORE=85`，退回上限 2）与产物复核；`orchestrator/quality/` |
| **P4 沙箱执行** | 统一 OpenAI 兼容调用（角色画像、超时/限流重试、密钥脱敏）、开发 Agent（讨论评估 + 文件/补丁）、隔离工作区与依赖注入、验证执行器、尝试台账与检查点；`orchestrator/sandbox/` |
| **P5 前端与报告** | 九页签 Studio 控制台、流程画布、DAG 波次、实时状态图、节点证据与运行时间线、离线资料工具与插件适配层；`frontend/` |
| **P6 集成骨架** | 单端口 `ThreadingHTTPServer` + SQLite 持久化、五角色讨论生成规格、工程契约与验收用例、角色化真实模型评审、工作流版本冻结与试运行、可运行前后端交付物生成与冒烟、版本回退、送检检查与发布包；`p6/` |
| **诚实验收分级** | 节点级 `verification`（`L1` 静态/规则、`L2` 真实执行与接口、`L3` 独立业务验收）与 `unverified_scopes`；人工门禁记录 `operator/comment/evidence_refs`，可选一次性 `challenge_id`；评审绑定 `version_digest`；无测试文件检查项标注 `compile-only / L1`，不冒充测试通过 |

### 工作台界面导览（送审 PPT 截图）

工作台九页签：`Agent 讨论生成规格`、`项目输入`、`规格确认`、`真实模型评审`、`流程画布`、`运行工作台`、`历史任务`、`模型与 API`、`执行与历史`。左侧导航、阶段进度条与历史任务下拉框在任何页面都可用。

**① 项目输入与阶段进度条**——输入项目目标、技术约束、导入示例 JSON，顶部阶段芯片显示当前进度与「下一步」引导：

![项目输入页与阶段进度条](docs/ppt-assets/tab-intake.png)

**② 需求解析细节**——自由输入自然语言后解析为结构化功能与验收条件，对照模板检查 REQ → AC → DEV → TEST 追溯：

![需求录入与解析细节](docs/ppt-assets/focus-intake.png)

**③ 讨论与待澄清逐项确认**——五角色提案、交叉质疑后产出 `open_questions` 与一一对应的 `recommendations`；每条问题展示推荐方案全文与「采纳推荐方案 / 自定义回答 / 暂不处理」三个操作，结论写入 `spec.context.clarifications`：

![待澄清问题与推荐方案](docs/readme-assets/clarification-recommendations.png)

**④ 规格确认**——冻结 Design Spec，校验需求覆盖情况；支持 `accept_partial` 部分覆盖并明确提示，版本冲突时提供「清除旧规格重新生成」与「返回项目输入」：

![规格确认页](docs/ppt-assets/tab-discuss.png)

**⑤ 流程画布与节点详情**——SVG DAG 展示波次与依赖边，点击节点高亮并联动右侧任务定义、关联需求、验收条件与证据，Mermaid 源码来自 P1 `TaskGraph.to_mermaid()`：

![流程画布与节点详情](docs/ppt-assets/tab-canvas.png)

**⑥ 运行工作台**——锁定工作流版本后推进就绪节点、暂停/继续、一键跑通人工门禁后续跑；左侧执行控制与统计，中间实时 DAG，右侧节点证据与未验证范围：

![运行工作台实时执行图与节点证据](docs/readme-assets/runtime-workbench-dag.png)

**⑦ 历史任务与交付详情**——按更新时间排序展示全部历史任务，标注归档状态；可查看生成源码、日志、复盘 JSON、交付物版本与回退：

![历史任务与交付页](docs/ppt-assets/tab-deliveries.png)

**⑧ 模型与 API 配置**——维护非敏感模型配置与探测后端，密钥只在本地 `.env` 或环境变量中保存：

![模型与 API 配置](docs/readme-assets/model-api-settings.png)

### 生成应用示例截图

工作台生成的不是文本片段，而是可直接启动的前后端项目。以「校园寻宝打卡挑战赛（Campus Scavenger Hunt Check-in Challenge）」为例，包含 3 条路线、15 个打卡点、队伍报名、顺序打卡、提示扣分、排行榜与管理后台，业务数据落在同目录 `data.json`：

![校园寻宝落地页](docs/readme-assets/campus-hunt-landing.png)

![校园寻宝当前任务与打卡码提交](docs/readme-assets/campus-hunt-task.png)

![校园寻宝管理后台](docs/readme-assets/campus-hunt-admin.png)

另有「一笔一支出」等生成案例：`docs/ppt-assets/app-ledger.png`、`docs/ppt-assets/app-green-sprout.png`；各页面聚焦截图见 `docs/ppt-assets/focus-*.png`。

---

## 当前架构

### 分层拓扑

```text
┌──────────────────────────────────────────────────────────────────┐
│ 浏览器工作台  frontend/index.html + js/{studio,intake,flow,adapter}.js │
│ 九页签 · 阶段进度条 · SVG DAG · Mermaid · 证据与版本回退            │
└───────────────────────────────┬──────────────────────────────────┘
                                │ 同源 HTTP /api/*
┌───────────────────────────────▼──────────────────────────────────┐
│ P6 服务层  p6/api.py（ThreadingHTTPServer，默认 127.0.0.1:3000） │
│  鉴权 · SSE 事件流 · 模型探活 · 静态前端托管                      │
└───────────────────────────────┬──────────────────────────────────┘
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
┌──────────────────────────┐              ┌──────────────────────────┐
│ SQLite (p6/store.py)     │◄─────────────│ Python 编排主链路         │
│ WAL + 外键，重启仍可回查  │  摄入与回放   │ orchestrator/            │
└──────────────────────────┘              │ P1 core + P2 decomposer  │
                                          │ P3 quality + P4 sandbox  │
                                          │ P5 report                │
                                          └──────────────────────────┘
```

### 目录说明

```text
agentcode-multiagent-main/
├── p6/                         # P6 单端口服务与集成骨架（Python 标准库）
│   ├── api.py                  # HTTP 路由、鉴权、静态前端托管、SSE 事件流、模型探活
│   ├── store.py                # SQLite WAL 持久化
│   ├── idea_discussion.py      # 五角色提案→交叉质疑→共识→approve→confirm_design→冻结规格
│   ├── engineering_contract.py # 工程契约校验与验收用例生成
│   ├── intake_parser.py        # 自然语言需求 → 结构化 brief
│   ├── studio_reviews.py       # 四角色真实模型评审、人工决定与收敛检测
│   ├── workflow_trials.py      # 版本冻结、试运行推进、分级判定、人工门禁、版本摘要校验
│   ├── acceptance_suite.py     # 真编译 + pytest 工作区验收（compile-only 明确标注）
│   ├── delivery_builder.py     # 真实模型生成 app.py/index.html + 冒烟 + 版本回退
│   ├── delivery_smoke.py       # 真启动、真打接口、真上传、持久化重启校验
│   ├── delivery_runner.py      # 交付物进程启停与 PID 核验
│   ├── final_workflow.py / product_delivery.py / review_issues.py
│   │                           # 工件 SHA256、缺陷 OPEN→READY→CLOSED 与回归门禁的进阶实现
│   └── readiness.py / verify.py / package_release.py
│                               # 送检检查、自检、洁净发布包
├── frontend/                   # 原生 JS 单文件 Studio（无框架、无打包器）
│   ├── index.html / css/studio.css / js/studio.js
│   ├── js/intake.js            # 需求校验、模板、计划草案与 REQ→AC→DEV→TEST 追溯
│   ├── js/adapter.js / js/flow.js / mock/data.js  # P5 遗留适配与历史控制台
│   └── tests/                  # Node 原生前端测试
├── orchestrator/               # P1–P4 Python 核心
│   ├── core/                   # 任务图、状态机、执行控制、事件、运行记录、版本快照
│   ├── architecture/ / decomposer/ / quality/ / report/ / error_memory/
│   └── sandbox/                # ai_client / dev_agent / workspace / verifier / attempts / policy
├── docs/ / wbs/ / engineering-log/ / 送审/
│                               # 设计、验收用例、证据模板、过程记录与工程笔记、PPT
├── app.js / src/ / tests/      # Node/Express 附加底座（课程定位中非主线）
└── data/ / artifacts/ / release/    # 本地运行数据与产物（gitignore 排除）
```

### 状态机、契约与评分

- **P1 任务状态机**：`PLANNED/WAITING/READY/RUNNING/REVIEW/COMPLETED/FAILED/PAUSED/SKIPPED/CANCELLED`，所有迁移只走 `transition_task()`，终态不可逆。
- **P6 试运行状态**：`READY/RUNNING/PAUSED/WAITING_HUMAN/COMPLETED/REJECTED/FAILED_TEST/FAILED`，动作经 `expected_seq == len(events)` 乐观并发保护。
- **版本冻结**：工作流版本以 `sha256(graph)` 生成 digest；节点评审绑定 `version_digest`，避免评审与代码版本错位。
- **契约包**：`orchestrator/contracts/`（v1.0 → v1.5）定义数据结构、函数签名、状态迁移、任务图、错误码与 P4 执行结果；变更只允许新增向后兼容的可选字段并更新版本记录。
- **P3 评分**：计划评审 = 结构 40 + 交付物 25 + 验收条件 20 + 追溯 15，≥85 放行、最多退回 2 轮；产物复核 = 产物 20 + 验收 50 + 测试 30，≥85 `APPROVE`，达上限转人工。
- **异常处置**：`SandboxError` 子类 E01 超时 / E02 依赖缺失 / E04 输出格式非法 / E05 高危安全等；E01/E04 最多重试 2 次，E02/E05 直接转人工。

### 代码生成链路

代码在**平台后端**生成，不在生成出来的小应用侧：

```text
工作台「生成源码与交付」
  → POST /api/studio/workflow-trials/<id>/deliverable/run
  → p6/delivery_builder.py:build_deliverable()
      → AIClient（真实模型或 local-rule）生成 app.py / index.html / README.md
      → 落盘 artifacts/deliverables/<trial_id>/，写 manifest.json、smoke.json
      → 重新生成先归档到 versions/vN/，支持回退
  → p6/delivery_smoke.py 真启动 + 真打接口 + 持久化写入探针
  → p6/delivery_runner.py 启动 app.py（3138 起，占用自动顺延），写 runtime.json / server.log
```

生成出的 `app.py` 只负责托管自己的页面和 `/api/*`、读写 `data.json`，**自身不生成代码**。另一条独立的编排器 demo 链路 `orchestrator/demo.py` / `p4_assignment3_demo.py` → `orchestrator/sandbox/dev_handler.py` / `llm_handler.py` → `artifacts/{code,docs,tests}/`，不经过 `p6/delivery_builder.py`。

---

## 快速开始

需要 Python 3.12+ 与 Node.js（Node 测试与附加底座用）。首次运行可将 `.env.example` 复制为本地 `.env` 并填写模型密钥；不配置密钥也能完整走离线确定性演示。

```powershell
# 1) 一键启动 API + 工作台（默认 http://127.0.0.1:3000）
python -m p6 serve --port 3000 --open
# 或双击 scripts\start-demo.bat；换端口用 --port 3001

# 2) 自检与送检检查
python -m p6 verify
python -m p6 readiness        # 针对干净发布目录；见「测试与送检检查」

# 3) 自动化测试
python -m pytest -q
node --test tests/*.test.js frontend/tests/*.test.js

# 4) P1–P4 主线演示（生成 artifacts/reports 与 flowchart）
python -m orchestrator.p4_assignment3_demo
python -m orchestrator.assignment3_demo
python -m orchestrator.demo

# 5) 生成课程发布包（自动排除 .env、数据库与产物）
python -m p6 package
```

首次启动会自动执行 `ingest_demo()`，把 P1 demo 摘要写入 `data/p6.sqlite3`，因此运行列表一开始就有 `R-A3-DEMO` 的真实记录，`GET /api/health` 可查看服务状态、模型模式与数据库计数。

---

## 测试与送检检查

### 自动化规模与层次

- **254 项 pytest（含 4 项 subtests）**（`orchestrator/tests/`、`orchestrator/decomposer/tests/`、`orchestrator/error_memory/tests/`、`p6/tests/`）与 **15 项项目自带 Node 测试**（`tests/`、`frontend/tests/`）。
- 测试层次包括：SQLite 持久化与重开、试运行版本与事件历史、开发异常不伪 PASS、无 workspace 不假绿灯、token 用量入事件、402 配额降级、真启动 GOOD/BROKEN/CRASH 三反例、伪上传与假文件名拒绝、评审错误脱敏与超时重试、送检反过期检查、发布包不含密钥；以及诚实验收分级、人工门禁字段、一次性 challenge、`attach_review` 版本摘要校验与 `compile-only` 标注测试。
- CI（`.github/workflows/ci.yml`）执行 `python -m pytest`、`python -m p6 verify --db data/p6-ci.sqlite3`、`npm ci && npm test`。
- 注意：`npm test` 无参数会递归发现 `artifacts/runs/` 下历史 DevAgent 生成工作区中的 `.test.js`；这些是历史运行产物，不属于项目自带测试，验证项目代码请运行 `node --test tests/*.test.js frontend/tests/*.test.js`。

### 送检就绪检查（7 项）

`python -m p6 readiness` 检查 7 项课程送检要求：

1. 送检文档齐全（7 份：`README.md`、`docs/current-architecture.md`、`docs/quality-standard.md`、`docs/p6-demo-script.md`、`docs/test-report.md`、`docs/team-roles.md`、`docs/submission-checklist.md`）
2. README 10 个章节完整
3. README 无旧骨架过期口径
4. 工作区无 `.env` / `.env.local`
5. `.env.example` 仅含占位配置、无疑似真实密钥
6. `docs/evidence/verification.json` 四类验证步骤均通过
7. `docs/evidence/browser-e2e.json` 浏览器端到端证据通过

> 开发工作区保留 `.env` 以便真实模型调用，因此直接运行会在第 4 项如实报出；在 `python -m p6 package` 生成的干净发布包目录中运行应 7/7 通过。

### 送检材料索引

PPT、工程笔记、案例库与各辅助材料的直接链接见「[送审](#送审)」；过程留档另见 `engineering-log/`。

---

## 真实模型与离线降级

- 模型配置见 `.env.example`：`LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`，可选 `LLM_MAX_TOKENS` / `LLM_MAX_TOKENS_<ROLE>`；交付物生成另有 `P6_DELIVERY_MAX_TOKENS`（默认 32768，下限 4096）。
- 无密钥时沙箱与 P6 走本地规则/mock，产物确定性、不联网；真实模型按 `AIResponse.usage` 记录 token，评审与试运行记录 `call_id / request_ref / response_ref / usage`，密钥仅末四位可见（`AIClient.masked()`）。网页从不输入、读取或保存 API Key。
- `api.probe_dev_agent` 启动时探测网关并设置 `RUNTIME_MODEL_STATUS`；`P6_DEV_AGENT_AUTO_FALLBACK=0` 可关闭自动降级，`P6_DEV_AGENT=0` / `P6_DEV_AGENT_AUTO=0` 可关闭自动启用真实开发 Agent。发生 401/402/403/429/5xx 或连接超时时，开发节点发 `DEV_FALLBACK(mode=local-rule)` 并标 `L1`，交付物 `manifest.mode` 标 `local-fallback`；非模型异常写 `DEV_FAILED` 并转 `retry_dev`，不写假绿灯。
- 2026-11-29 已用 `deepseek-chat` 跑通全链路；P4 作业3真实调用记录见 `docs/p4-assignment3.md` 与 `engineering-log/weekly/`。配置界面见「当前已完成能力 → ⑧ 模型与 API 配置」。

---

## 固定演示主线

答辩建议按「真实数据 → 讨论 → 编排 → 执行 → 人工控制 → 证据回查」推进，对应 `docs/p6-demo-script.md` 与 `docs/p6-acceptance-cases.md`（各步骤对应界面截图见「当前已完成能力 → 工作台界面导览」与「生成应用示例截图」，此处不再重复贴图）：

1. **启动与自检**：`python -m p6 serve --port 3000 --open`，`GET /api/health` 查看状态与模型模式；打开 `http://127.0.0.1:3000/` 确认阶段进度条。
2. **讨论生成规格**：在「Agent 讨论生成规格」输入想法（可勾选在线模型），观察五角色提案、交叉质疑与共识；点「确认基线并进入设计」→「确认 Design Spec」，得到已冻结规格。
3. **待澄清逐项确认**：对橙色卡片中的问题采纳推荐方案或自定义回答，观察推荐方案内容写入 `spec.context.clarifications`。
4. **规格确认与可选评审**：在「规格确认」冻结规格；需要真实模型独立意见时在「真实模型评审」跑四角色评审并做人工 `ACCEPTED/REJECTED` 决定。
5. **流程画布与锁版**：在「项目输入」或载入规格生成 DAG，校验波次后锁定版本（生成 SHA256 digest）；点击节点查看任务定义与证据。
6. **试运行与人工门禁**：在「运行工作台」创建试运行并一键推进；遇到 `WAITING_HUMAN` 时填写确认人、意见与证据引用后通过/驳回；节点检视器可查看 `verification` 等级与未验证范围。
7. **交付物与复盘**：试运行完成后生成前后端交付物（真实启动 + 接口冒烟），启动应用查看效果，或按意见重新生成/回退。
8. **历史任务与证据回查**：在「历史任务」按 `trial_id` 回查源码、日志、版本与证据；用 `python -m p6 verify` 与 `python -m p6 package` 复核持久化与发布包。

---

## 数据库与交付物

### SQLite 持久化

本地数据库 `data/p6.sqlite3`（WAL + 外键），主要表：`runs`、`nodes`、`events`、`artifacts`、`evidence`、`snapshots`、`spec_confirmations`、`workflow_versions`、`workflow_trials`、`final_discussions`、`final_project_drafts`、`studio_reviews`；另有进阶模式使用的 `final_runs`。

- 试运行记录含 `version` 快照、`digest`、`events[]`、`nodes{}`；节点可含 `implementation`（mode/notes/files/workspace/usage）、`test_attempts`、`reviews`、`gate` 与 `verification`（level/mode/unverified_scopes）。`render_trial_log` 导出人类可读日志与未验证范围汇总。

### 生成应用与数据文件

- 交付物落盘 `artifacts/deliverables/<trial_id>/`：`app.py`、`index.html`、`README.md`、`manifest.json`、`smoke.json`；`manifest` 记录端口、模式（real/local-fallback）、文件清单、冒烟结果以及 `persistence` / `persistence_file` / `persistence_smoke`。重新生成先归档到 `versions/vN/`，支持回退。
- 交付物持久化按规格选择（`p6/delivery_smoke.py:wants_persistence`）：显式要求或 CRUD / 学习记录 / 账目类默认落盘到同目录 **`data.json`**（JSON 文件，不是数据库软件：启动读取、变更后原子写盘，删除 `data.json` 即可复位演示）；纯展示类保持内存。`delivery_builder.py` 将决策同时注入后端生成提示词与本地规则补跑模板，并通过 `smoke_persistence` 做「写入探针 → 停服务 → 重启 → 断言数据仍在」的真实重启校验，失败会触发重试或拒绝交付。
- `runtime.json` 记录交付物进程的真实 PID、端口与 URL（如 `{"pid":30636,"port":3141,"url":"http://127.0.0.1:3141/"}`）；`app.py` 默认端口 3138，占用会自动顺延到下一个可用端口。

### 常用接口

```text
GET  /api/health                                   # 服务状态、模型探活与数据库计数
GET  /api/runs · /api/runs/:id · /api/events        # P1 摄入运行与事件
GET  /api/task-graph · /api/node-records · /api/evidence/search
GET  /api/final/cases · /api/final/discussions      # 讨论案例与历史
POST /api/final/discussions · /approve · /confirm-design · /revise
POST /api/specs/generate · /api/specs/confirm       # 规格生成与冻结
POST /api/studio/intake/parse                       # 自然语言 → 结构化 brief
POST /api/studio/review · /api/studio/reviews/:id/decision
POST /api/studio/workflow-versions                  # 冻结工作流版本
POST /api/studio/workflow-trials                    # 创建试运行
POST /api/studio/workflow-trials/:id/action         # advance/pause/resume/approve/reject/retry_*
POST /api/studio/workflow-trials/:id/node-review    # 节点真实模型评审并附着版本摘要
POST /api/studio/workflow-trials/:id/deliverable[/run|/stop|/regenerate|/rollback]
GET  /api/deliveries · /api/studio/runtime-mode     # 交付物清单与运行模式
```

---

## 团队分工

按 P1–P6 模块协作，分工基线见 `docs/action-items.md`：

| 模块 | 主要职责 | 主要目录 |
| --- | --- | --- |
| P1 | 编排内核、状态机、事件与运行记录、版本快照与执行控制 | `orchestrator/core/`、`orchestrator/architecture/`、`orchestrator/contracts/` |
| P2 | 需求分解、任务图与验收条件、DAG 校验 | `orchestrator/decomposer/` |
| P3 | 质量门禁、规则评分、退回与人工复核 | `orchestrator/quality/` |
| P4 | 沙箱调用、开发 Agent、隔离工作区、验证执行器与尝试台账 | `orchestrator/sandbox/` |
| P5 | Studio 控制台、流程可视化、证据与时间线展示 | `frontend/`、`orchestrator/report/` |
| P6 | API 与 SQLite 持久化、讨论与评审、试运行与交付物、送检与发布包 | `p6/`、`scripts/` |

`docs/team-roles.md` 与 `wbs/`、部分 `engineering-log/` 中 1–6 号分工为第一周历史留档，保留作过程证据，不作为当前运行或演示依据。提交与复核规则见 `docs/action-items.md`（状态只走 `transition_task()`、测试数以实跑为准、每次提交前跑通 `orchestrator.demo`）。版本迭代记录：GitHub `main` 8 次提交（2026-12-15 → 12-26）；早期主线 `taskflow` 81 次提交（2026-11-16 → 11-30）；完整梳理见 `送审/工程笔记.md`。

---

## 已知限制

- 单机本地工作台，面向课程答辩；不含生产级多用户鉴权、限流或分布式调度，`P6_API_TOKEN` 为空时默认放行，且允许 `?token=` 传参。
- 本项目后端为 Python 标准库 `http.server` + 本地 SQLite 的常驻服务，不能直接作为 Vercel Serverless（Express/Node 预设）部署；公开仓库用于课程材料与代码审阅，运行请按「快速开始」在本地启动。若需公网部署，应换用支持 Python 常驻进程与持久磁盘的平台，或改造为 Serverless Functions + 托管数据库。
- 规则规划与本地降级不等于真实 AI 产物验收；`L1` 表示静态/规则或本地补跑，只有真实执行与接口通过才标 `L2`，独立业务验收才标 `L3`，未验证范围在节点 `verification.unverified_scopes` 与试运行日志中明确列出。
- 真实模型用量按调用记录，但当前没有跨运行 token 预算熔断与费用估算；`FinalWorkflow` 的工件 SHA256 与缺陷核销链路已实现，尚未接入默认 API 路由，默认主链为 `WorkflowTrials`。
- P6 的若干历史文档（`docs/p6-acceptance-cases.md` 等）仍带 v0.1.0 骨架口径，送检材料需按 `p6/readiness.py` 补齐与更新；Node/Express 附加底座（`app.js`、`src/`）为空壳契约，不是项目主线。
- `INTERNAL_ERROR` 契约定义的 `incident_id` 字段尚未实现，见 `docs/error_memory_contract.md`。
- 语义与规则检查是有限确定性规则，不替代人工语义复核；浏览器真实交互与跨平台部署需按课程环境另行验证。

---

## 相关文档

- 流程与架构：`docs/project-flow.md`、`docs/p1-architecture.md`、`docs/p4-assignment3.md`、`docs/frontend-studio.md`、`docs/current-architecture.md`、`docs/quality-standard.md`
- 验收与演示：`docs/p6-acceptance-cases.md`、`docs/p6-evidence-templates.md`、`docs/p6-demo-script.md`、`docs/action-items.md`、`docs/test-report.md`、`docs/submission-checklist.md`
- 作业说明：`docs/p1-assignment3.md`（P1 接口与演示）、`docs/p4-assignment3.md`（P4 交付与验收映射）
- 工程记录：`送审/工程笔记.md`、`engineering-log/decision-log.md`、`engineering-log/weekly/`、`docs/studio-ux-improvements.md`
