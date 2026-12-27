# 视频 Agent 开源项目拆解笔记（2026-12-27）

> 方法：对 OpenDirector、video-db/Director、seme-org/open-director 做浅克隆（`--depth 1 --filter=blob:none`）并阅读 README / 架构文档 / 目录与关键源码；OpenFilm、ViMax、VideoAgent 通过 GitHub API 读取 README 与顶层目录（克隆超时，未检出全量）。仅用于借鉴设计思想。

## 1. OpenDirector（ThinkFlowLab）
- 1,291★ · Apache-2.0 · Python（+ TypeScript 前端）
- 定位：开源 AI 视频编辑器 / "creative harness"：Start with a script or a clip；Chat + Canvas + Timeline；导出 MP4。
- 关键事实（来自 README / docs/architecture）：
  - **Project Host**：本地 Host 管理项目状态与作业；桌面 App、浏览器、CLI 共用同一份项目状态和同一套命令；命令有校验并返回 **operation receipts**；关闭窗口不影响 Host 与运行中的作业。
  - **Agent Runtime 适配层**：Default（内置 Pi / OpenCode）、OpenCode CLI、Codex、Claude Code、JiuwenSwarm、DeepSeek Harness、Pi、Antigravity、WorkBuddy Code … 通过 JSONL/JSON-RPC 事件流接入。
  - **Skill 库分层**：builtin（包内只读）< user（应用级 store，可导入/更新/导出）< project / workspace（`.opendirector/skills/` 只读覆盖）；有效优先级 project > workspace > user > builtin；`SKILL.md` 元数据发现。
  - **模型连接**：托管 API + 自托管（vLLM-Omni、ComfyUI）；统一能力规则。
  - **数据边界**：项目/资产/编辑历史/凭证留在本机；只把 prompt 与参考素材发给模型服务。
  - 功能：脚本→分镜（DOCX 脚本导入）、Character Replacement Workshop、Motion Studio、时间线导出、生成历史/版本对比、本地模型。
- 可借鉴：**单一状态源 + 命令回执 + 作业模型**；**运行时适配器**（把"agent 执行"当成可插拔外部进程）；**技能分层与只读覆盖**；**模型连接统一**；**生成历史/版本**。
- 代码入口（tree 中可见）：
  - `apps/api/src/opendirector_api/agent.py`（~2770 行，Agent 对话/工具/任务/记忆/上下文压缩）
  - `apps/api/src/opendirector_api/skills.py`、`memory.py`、`motion.py`、`local_models.py`
  - `docs/architecture/agent-runtime.md`、`skill-library.md`、`runtime.md`、`unified-project.md`
  - `packages/agent/skills/`（内置技能）
  - `skills/opendirector/SKILL.md`（给外部 agent 的安装/使用技能）

## 2. ViMax（HKUDS）
- 13,734★ · MIT · Python
- 定位："Agentic Video Generation (Director, Screenwriter, Producer, and Video Generator All-in-One)"：idea / screenplay / novel → 连贯多镜头视频。
- 顶层目录：`main_agent.py`、`main_idea2video.py`、`main_script2video.py`、`agents/`、`pipelines/`、`prompts/`、`tools/`、`agent_runtime/`、`interfaces/`、`integrations/`、`web/`。
- README 要点：
  - 计划故事 → 构建 storyboard → 通过共享的 character / scene 引用维持跨镜头一致性。
  - **Adaptive Mode**（默认）：通用 coding agent 在 code rendering / image generation / video generation 之间选择；支持 400+ 文件项目里编辑与重生镜头。
  - **Workflow Mode**：原 ViMax pipeline；**Code to Video**：不调用视频模型，写代码渲染镜头并合成。
  - 论文 arXiv:2606.07649；Agent Loop + checkpoint + 上下文压缩。
- 可借鉴：**Story→Scene→Shot 结构与"逐镜头"生成/重渲染**；**角色/场景参考一致性**；**多 pipeline 并存（idea2video / script2video / code2video）**；**Adaptive：按成本/质量选生成方式**。

## 3. OpenFilm（openfilm/openfilm）
- 11,394★ · MIT · JS/TS（pnpm monorepo：apps / packages / plugins / skills）
- 定位："The open source AI video agent"：把任何 coding agent 变成 video agent；人和 agent 在同一部片子上实时协作。
- 关键事实：agent 找素材/音乐/配音、写每个 shot 并剪在一起；用户可以在 canvas 上直接改（移动/缩放/旋转/改文字样式）；"whatever the agent changes, you see as it happens; whatever you change, the agent sees too"；提供 skills 与 plugins；内置 agent 或接 Claude Code / Codex。
- 可借鉴：**人机共编的实时共享状态**（同一份 film state）；**skill/plugin 打包形态**；**"可编辑的中间产物"而不是一次性导出**。

## 4. video-db/Director
- 1,622★ · MIT · Python
- 定位："Framework to build video agents that can reason through complex video tasks like search, editing, compilation, generation etc & instantly stream the results."（"ChatGPT for videos"）
- 结构：
  - `backend/director/agents/`：`base.py`、`video_generation.py`、`text_to_movie.py`、`editing/`（agent + code_executor + code_runner + media_handler）、`subtitle.py`、`transcription.py`、`summarize_video.py`、`search.py`、`frame.py`、`audio_generation.py`、`clone_voice.py`、`dubbing.py`、`voice_replacement.py`、`pricing.py`、`prompt_clip.py`、`censor.py`、`download.py`、`upload.py`、`web_search_agent.py`、`slack_agent.py` …
  - `backend/director/tools/`：`beatoven.py`、`elevenlabs.py`、`composio_tool.py` 等
- 可借鉴：**"专家 agent 注册表 + 小工具注册表"**；**把计价（pricing）作为 agent 能力的一部分**；任务 = 自然语言 → 规划器路由到专家 agent；每个 agent 小而独立。

## 5. seme-org/open-director
- 146★ · LGPL-3.0 · TypeScript（Next.js）
- 定位：一句话到成片；创意模式（AI 导演全流程）与批量模式（批量短视频）。
- 结构（`apps/web/src/server/agent/`）：
  - `graph/graph.ts`、`graph/edges/`（agent-tool、decide-start、runner-loop）、`graph/nodes/`（director、block-planner、decide-start）
  - `graph/nodes/prompts/`：art-style、bgm、character、location、media、script、storyboard、voice（每个 recipe 一个 prompt）
  - `graph/nodes/recipe/`：art-style-agent、bgm-agent、character-agent、location-agent、media-agent、research-agent、script-agent、storyboard-agent、voice-agent
- 可借鉴：**图/节点式的"recipe agent"分工与独立 prompt**；**一个节点只做一件事**（写脚本、定角色、定场景、出分镜、定声音、配乐…）；**导演节点 + 规划块**。图执行器可以自研，不必用同一框架。

## 6. HKUDS/VideoAgent
- 2,273★ · MIT · Python
- "All-in-One Agentic Framework for Video Understanding and Editing, and Remaking"；Light Mode 用 Pi；语义检索、镜头索引、时间线操作；arXiv:2606.23327。

## 7. 横向对比与注释
| 维度 | OpenDirector | ViMax | OpenFilm | Director | open-director |
|---|---|---|---|---|---|
| 状态/工程 | Project Host + receipts + jobs | project + checkpoint | 共享 film state + canvas | agent 会话 + tool registry | graph 节点 + prompt |
| Agent 接入 | 多 CLI 适配器 | 内置 agent + web | coding agent + 插件 | 自研规划器 | 自研 graph |
| 视频生成 | 云 API + 本地 vLLM-Omni | image/video/code 三模式 | 调外部工具/模型 | 接 VideoDB 与工具 | 调外部模型 |
| 亮点 | 技能库/回执/数据边界 | 镜头级一致性 + 并行渲染 | 人机共编 | 专家 agent 细粒度 | recipe 节点解耦 |

## 8. 对我们方案的直接输入（10 条）
1. 做 **Project Host**：唯一状态源 + 命令校验 + 回执（job id/结果哈希/成本）。
2. 做 **Artifact DAG**：Brief→Concept→Script→Storyboard→ShotSpec→Asset→Cut→Packaging→Prediction→Lesson。
3. **镜头级 ID 与 content_hash**，支持单镜头重生成、take 对比、回滚。
4. **Agent = prompt + 工具子集 + 输出 schema**，由确定性状态机编排；LLM 只在判断点介入。
5. **运行时可插拔**：不自建庞大的 agent 框架；但可像 OpenDirector 那样接外部 coding agent 作为"创意助手"。
6. **Skill 分层**：builtin / user / project；RSI 产生的经验以 Skill/Lesson 形式入库、版本化、可回滚。
7. **模型网关**：云 + 本地（vLLM/ComfyUI）；按任务选模型；记账。
8. **并行与增量**：镜头级并行渲染，变异只重跑受影响节点（省钱的关键）。
9. **Human-in-the-loop**：发布、预算、敏感内容必须人工确认。
10. **评估器独立**：生成/优化都不能改评估与校准。
