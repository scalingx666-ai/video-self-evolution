# 视频自进化系统 · 从 0 到 1 架构方案 v0.1

**生成 → 预测 → 改进（自研内核，不依赖现成 Agent 框架）**

- 日期：2026-12-27
- 状态：Architecture Draft（待评审）
- 范围：短视频（15–90s 竖屏为主）的批量生成、效果/打赏预测、RSI 自动改进
- 参考：OpenDirector / ViMax / OpenFilm / video-db Director / open-director 源码拆解（见 §2）；OASIS / MiroFish / AgentSociety 仅作思想参考

---

## 0. TL;DR

一句话：**用「生成器 Studio → 评估器 Predictor（Surrogate + 百万 agent 社会模拟 + 打赏经济）→ 优化器 RSI（变异-选择-反思）」三段式闭环，把短视频创作变成可回测、可归因、可自我改进的搜索问题。**

- **五层**：L0 数据与知识 → L1 生成（Studio）→ L2 预测（Predictor）→ L3 RSI 优化 → L4 发布与回流；治理/成本/安全贯穿。
- **三个关键决策**：
  1. **预测走三级瀑布**：Surrogate（毫秒级/候选）→ 小规模 LLM 模拟（1k–10k agents）→ 百万级混合模拟（只给决赛）。永远不要对全部候选跑 1M。
  2. **模拟内核自研、向量化优先**：Persona × 推荐环境 × 行为策略 × 打赏钱包；核心是参数化概率策略（NumPy/Torch 向量化），LLM 仅采样 1–5% 做语义锚点与评论生成（TriSim 思路：1% LLM + 其余扩散/判别模型，2510.16366 为相关路线）。
  3. **RSI 的 verifier 必须是双层**：模拟器负责排序/归因，真实 backtest / A/B 负责准入；生成器与优化器都不能改评估器，防 reward hacking。
- **顺序**：先数据与回测（第 1–2 周），再生成与模拟；第 6 周前不碰 100 万 agent。
- **已知红线**：MiroFish 无公开精度基准（媒体分析："seed amplifier, not crystal ball"，市场类 0.167，对 seed 敏感，72h 约 $1–4）；LLM 合成用户对个体反应预测未必跑赢文本分类器（2604.19787）；同质化 agent 会饱和（2602.03794）。

---

## 1. 目标、边界与假设

### 1.1 目标闭环

1. 输入 brief（主题/赛道/平台/目标人群/时长/风格/CTA 或商品）→ 生成 N 条候选短视频（含标题、封面、字幕、话题）。
2. 预测每条候选在目标平台的 72h 表现分布：
   - 曝光 → 3s 播放 → 完播 → 点赞/评论/转发/收藏/关注 → 打赏；
   - 输出 p10/p50/p90、爆款概率、打赏收入（平台抽成前/后）。
3. RSI：基于预测与归因生成定向变体（hook / 标题 / 封面 / 节奏 / 结尾 / CTA），评估→筛选→变异→再评估，直到边际收益递减。
4. 人工审批 → 发布 → 24h/72h 真实数据回流 → 校准预测器 → 下一轮。

### 1.2 非目标（v0–v1）

- 不做全自动发布、不做刷量/互赞/平台风控对抗。
- 不做直播实时模拟（先做点播短视频）。
- 不做通用视频编辑器的全部能力：聚焦**可生成、可预测、可变异**的内容单元。
- 不训练基础视频生成模型；通过自研 Model Gateway 调用云 API 或本地推理（vLLM/ComfyUI）。

### 1.3 关键假设（待确认）

| 编号 | 假设 | 不成立时的替代方案 |
|---|---|---|
| A1 | 有至少一个账号/赛道的历史视频 + 24h/72h 指标（播放、点赞、评论、转发、粉丝、打赏） | 用公开数据/自建小样本；先做"内容特征→爆款"的离线模型，模拟只做相对排序 |
| A2 | 有 LLM API 与图像/视频生成 API（或本地 GPU 推理） | 先做"再剪辑/混剪"路线，减少生成依赖 |
| A3 | 初期单机 + 小集群（8–64 vCPU 或 1–8 GPU），按需扩展 | 降级为 surrogate-only 模式 |
| A4 | 平台条款允许 AI 辅助创作 + 人工发布；内容可过审 | 只做离线分析与创意建议 |

### 1.4 自研边界：借鉴思想，不复用代码

| 现成件 | 为什么不当依赖 | 我们借什么 |
|---|---|---|
| MiroFish（AGPL-3.0） | 代码许可有传染性（商用/闭源需评估）；运行依赖 OASIS + Zep Cloud；没有公开精度基准 | 流程：知识图谱 → persona → 双平台模拟 → 报告 agent / 与任意 agent 对话 |
| OASIS（Apache-2.0） | 面向图文社交（X/Reddit）的 21 动作与推荐系统；短视频的完播/推荐/打赏/RSI 需要大幅改造 | 动作空间与推荐系统的建模思想、百万 agent 的分层调度 |
| LangGraph / AutoGen / CrewAI 等 | 编排逻辑被框架锁定；我们需要对评估器、状态机、成本与审计完全可控 | 图/角色/状态机的概念（自研 ~800 行内核） |
| AgentSociety / AgentTorch / Concordia | 规模与场景不同（城市/人口/通用），接入成本高 | 经济模块、persona 校准、分层抽样的做法 |

**自研组件清单**：AgentLoop、ToolRegistry、StateMachine、ArtifactStore、JobQueue、SkillRegistry、FeatureStore、SimKernel、Surrogate、Calibrator、RSI Orchestrator。全部为普通 Python 库，不引入编排框架。

---

## 2. 先看视频 Agent 怎么做：6 个开源项目的拆解与可借鉴点

> 已在工作区浅克隆并阅读源码/文档：OpenDirector、Director、open-director、OpenFilm、ViMax、VideoAgent（README 与目录结构）。

| 项目 | 规模 / 许可 / 语言 | 核心做法 | 我们借什么（不借什么） |
|---|---|---|---|
| **OpenDirector** (ThinkFlowLab) | 1,291★ · Apache-2.0 · Python | 本地 **Project Host** 管项目状态与作业；桌面/浏览器/CLI 共用同一套命令并返回**回执(receipts)**；**Agent Runtime 适配层**接 Pi/OpenCode/Codex/Claude Code 等 CLI；**Skill 库分层**（builtin/user/project）；Chat + Canvas + Timeline；统一模型连接（云 API + 本地 vLLM-Omni）；脚本→分镜；角色替换工坊 | 借：**单一状态源 + 命令回执 + 技能分层 + 统一模型网关 + 版本历史**。不借：桌面壳与完整编辑器 |
| **ViMax** (HKUDS) | 13,734★ · MIT · Python | main_agent / idea2video / script2video；**Story→Storyboard（镜头计划）→ 角色/场景参考 → 关键帧 → 并行渲染 shots → 合成**；Adaptive Mode 让编码 agent 在 code / image / video 间选择；Web UI + Agent Loop + checkpoint | 借：**Story→Scene→Shot 的结构化 artifact、角色/场景一致性引用、镜头级并行与增量重渲染** |
| **OpenFilm** | 11,394★ · MIT · JS | 把任意 coding agent 变成 video agent；用户与 agent **共编同一部片**（实时同步）；Canvas 编辑器；skill/plugin 形态 | 借：**人机共编同一状态、skill 包、可回滚编辑** |
| **Director** (video-db) | 1,622★ · MIT · Python | 规划器 + 一组专家 agent（video_generation / text_to_movie / editing / subtitle / transcription / summarize_video / search / pricing …）+ tools 注册表；"ChatGPT for videos" | 借：**小工具 + 专家 agent 的能力注册表与路由；每个工具可计价** |
| **open-director** (seme-org) | 146★ · LGPL-3.0 · TS | 图节点编排：director → block-planner → recipe agents（script / storyboard / character / location / voice / bgm / art-style / media / research），每个节点独立 prompt | 借：**分阶段分角色的 prompt/recipe 组织、确定性图调度**（图执行器自研） |
| **VideoAgent** (HKUDS) / **Toonflow** | 2,273★ / 25,347★ | 视频理解、检索、时间线剪辑与重制；素材库、分镜、画布、workflow | 借：**素材检索、时间线操作、资产库** |

**六条结论（直接写进架构）**

1. 成熟项目都把「项目 / 时间线」当一等公民状态，而不是让 LLM 在对话里记一切 → 我们做 **Project DAG + Artifact Store**。
2. 生成被拆成**结构化中间产物**（script → storyboard → shot）→ 可只重生成某个镜头/hook，这是 RSI 低成本变异的前提。
3. Agent 与执行解耦：Agent 只产出/修改 artifact；渲染与合成是确定性作业（可重试、幂等、可计价）→ **Job + Receipt + Cost Ledger**。
4. 模型接入统一网关，支持云 API 与本地模型 → **Model Gateway**。
5. Skill / Prompt 版本化、可回滚、可评估 → **Skill Registry**（也是 RSI 经验沉淀的落点）。
6. 人始终可接管 → 发布、预算、高风险动作必须审批。

---

## 3. 总体架构

### 3.1 五层架构

```mermaid
flowchart TB
  subgraph L0[L0 数据与知识层]
    D1[(历史视频/指标)] --- D2[特征库: 多模态 embedding]
    D3[Persona 先验库] --- D4[校准参数库]
    D5[经验/技能库]
  end
  subgraph L1[L1 生成层 Studio]
    G1[Brief→Concept] --> G2[Script/Hook] --> G3[Storyboard/ShotSpec] --> G4[Assets 生成] --> G5[Assembly 渲染] --> G6[Packaging/QC]
  end
  subgraph L2[L2 预测层 Predictor]
    P0[Surrogate 快筛] --> P1[小规模模拟 1k–10k] --> P2[大规模模拟 100k–1M]
    P3[校准与不确定性]
  end
  subgraph L3[L3 RSI 优化层]
    R1[变异算子] --> R2[批量评估（瀑布）] --> R3[选择: Pareto/MAP-Elites] --> R4[反思/经验沉淀] --> R1
  end
  subgraph L4[L4 发布与回流]
    B1[人工审批/排期] --> B2[发布] --> B3[24h/72h 真实指标回流] --> B4[再校准]
  end
  L0 --> L1; L0 --> L2; L1 --> L2; L2 --> L3; L3 --> L1; L3 --> L4; L4 --> L0
```

![architecture](architecture.png)

### 3.2 一次完整运行（12 步）

1. Brief → ContentPlan（角度/人群/承诺/CTA）
2. 生成 K 个 Concept & Hook（8–16 个）
3. 选 Top-C 写完整 Script（beat 级）
4. Storyboard：scene/shot 列表（时长、景别、运镜、画面 prompt、台词、音效、音乐点）
5. 资产生成：关键帧、角色/场景参考、配音、音乐、视频镜头
6. 组装：时间线 + 字幕 + 调色/响度 → MP4（多版本）
7. Packaging：标题/封面/文案/话题/发布时间（多版本）
8. QC：规则 + 视觉/文本 critic → 通过后进入预测
9. 预测瀑布：Surrogate → 决赛小规模模拟 →（可选）百万模拟
10. RSI：按归因生成定向变异 → 回到 3/4/6/7（只改必要部分）→ 迭代 G 代
11. 人工审批 → 发布
12. 24h/72h 真实数据回流 → 计算残差 → 更新校准参数 → 下一轮

### 3.3 设计原则（8 条）

1. **状态在 Project DAG，对话只是入口。**
2. **确定性内核 + LLM 边缘**：能算的不要生成，能规则的不要模型。
3. **Artifact 版本化、内容寻址**：每个镜头/封面/脚本可单独引用、回滚、变异。
4. **评估器独立、版本固定**：生成器/优化器不可修改评估器与校准。
5. **三级瀑布**：便宜的先跑，贵的只给决赛；永远保留 baseline 与空变异对照。
6. **不确定性显式化**：输出分布，不输出点估计；报告置信区间与校准误差。
7. **Human gate & 预算闸门**：发布、超预算、敏感内容必须人工确认。
8. **可审计**：每次预测、变异、选择、发布都能追到输入、模型版本、prompt、seed、成本。

---

## 4. 领域模型与数据契约

### 4.1 对象关系

```
Project 1─* ContentGenome 1─* Variant(Genome) 1─* ShotSpec 1─* Asset
ContentGenome 1─* PredictionRun 1─* Simulation
Variant 1─* Experiment 1─* FeedbackRecord
全局: Skill / Lesson / Calibration / PersonaPrior / ModelProfile
```

### 4.2 核心 Schema（节选）

```jsonc
// ContentGenome：可变异的最小内容单元
{
  "id": "g_01H...", "project_id": "p_...", "parent_id": "g_...|null",
  "version": 3, "mutation": {"op": "hook_rewrite", "params": {"pattern": "curiosity_gap"}},
  "brief": {"topic": "...", "platform": "douyin", "audience": "...", "goal": "views|tips", "duration_ms": 30000},
  "title": {"chosen": "...", "variants": ["...", "..."]},
  "cover": {"asset_id": "a_...", "text_overlay": "...", "frame_ms": 1200},
  "hook": {"duration_ms": 2500, "script": "...", "visual_prompt": "...", "pattern": "curiosity_gap"},
  "script": {"beats": [{"id": "b1", "start_ms": 0, "end_ms": 2500, "purpose": "hook", "text": "..."}]},
  "storyboard": {"scenes": [{"id": "s1", "shots": [{"shot_id": "sh1", "duration_ms": 1800,
      "shot_size": "close_up", "camera": "push_in", "subject": "...", "action": "...",
      "dialogue": "...", "on_screen_text": "...", "sfx": "...", "music_cue": "..."}]}]},
  "packaging": {"caption": "...", "hashtags": ["#..."], "publish_time": "2026-12-28T19:00:00+08:00"},
  "spec": {"aspect": "9:16", "fps": 30, "resolution": "1080x1920"},
  "lineage": {"generation": 4, "elite": true, "tags": ["hook:curiosity", "pace:fast"]}
}
```

```jsonc
// PredictionRun：一次预测
{
  "id": "pr_...", "genome_id": "g_...", "tier": "surrogate|small|large",
  "population": {"n_agents": 10000, "sample": "stratum_v3", "seed": 42},
  "horizon_h": 72, "platform": "douyin", "created_at": "...",
  "prediction": {
    "views": {"p10": 12000, "p50": 48000, "p90": 210000},
    "completion_rate": {"p10": 0.18, "p50": 0.27, "p90": 0.39},
    "like_rate": {"p50": 0.061}, "comment_rate": {"p50": 0.0042},
    "share_rate": {"p50": 0.0031}, "follow_rate": {"p50": 0.0008},
    "tips": {"p_gross_gt_0": 0.021, "gross_p50": 0, "gross_p90": 180, "net_p50": 0, "net_p90": 90},
    "viral_prob": 0.083,
    "drivers": [{"feature": "hook.curiosity", "delta_p50_views": 0.31, "ci": [0.12, 0.49]}]
  },
  "calibration": {"version": "cal_2026_12_27", "global": true},
  "cost": {"llm_usd": 1.2, "gpu_sec": 180, "total_usd": 1.8}
}
```

```jsonc
// FeedbackRecord：真实回流
{"id": "fb_...", "genome_id": "g_...", "post_id": "...", "platform": "douyin",
 "metrics": {"views_24h": 52310, "likes_24h": 2980, "comments_24h": 233,
             "shares_24h": 170, "follows_24h": 41, "tips_gross_24h": 86.5},
 "metrics_72h": {}, "ingested_at": "..."}
```

其余 schema：`Persona`（人口/兴趣/行为参数）、`ActionEvent`（sim 事件）、`Experiment`、`Skill`、`Lesson`、`Calibration`。

### 4.3 状态机

```
BRIEF → CONCEPTS → SCRIPT → STORYBOARD → ASSETS → ASSEMBLY → PACKAGING → QC
      → PREDICTED → SELECTED → APPROVED → SCHEDULED → PUBLISHED → MEASURED
```

- 每状态可回滚；失败重试有上限；`genome_id` 贯穿全程；每次状态转换写 event log。

---

## 5. 模块 A：生成层（Studio）

### 5.1 管线（6 阶段）

| 阶段 | 输入 | 输出 | 关键点 |
|---|---|---|---|
| A1 Research & Concept | brief、赛道/竞品检索 | 8–16 个 Concept（angle + promise + hook 方向） | 检索真实高互动的同类视频做参照；禁止直接抄袭 |
| A2 Script / Hook | Concept | beat 脚本（5–9 个 beat：hook/context/conflict/payoff/CTA） | **先定 3 秒钩子**（画面 + 台词 + 屏显字），再扩全篇 |
| A3 Storyboard | 脚本 | `ShotSpec` 列表（时长、景别、运镜、主体、动作、台词、屏显字、音效、音乐点、参考） | beat → scene → shot 三级；镜头 1.5–4s 为主 |
| A4 Assets | Storyboard | 关键帧、角色/场景参考、配音、音乐、镜头视频 | 每个资产带 model/seed/refs/version |
| A5 Assembly | ShotSpec + Assets | 多版本 MP4（9:16 / 1080×1920 / 24–30fps） | 自有 Timeline DSL + FFmpeg；字幕对齐、响度归一 |
| A6 Packaging & QC | 成片 | 标题/封面/文案/话题多版；QC 报告 | 规则 QC + Critic（视觉+文本 rubric） |

### 5.2 自研 Agent 层（目标 ~800 行）

- `AgentLoop`：`observe(project_state) → plan → call_tool(name, args) → validate → write_artifact → check`，最多 N 步，每步写 event。
- `ToolRegistry`：工具 = 名称 + JSON Schema + 成本估计 + 幂等键 + 权限。示例：`gen_keyframe`, `gen_shot_video`, `tts`, `gen_music`, `align_captions`, `render_timeline`, `detect_scenes`, `compose_cover`, `qc_check`, `simulate`, `predict_surrogate`。
- **角色 = 提示词 + 工具子集 + 输出 schema**，不是框架：Ideator → Scriptwriter → Storyboarder → ArtDirector → Editor → Critic；状态机决定顺序，LLM 只在需要判断处介入。
- 人可接管：Web/CLI 修改 artifact → 版本 +1，Agent 基于最新版本继续（借鉴 OpenFilm 共编、OpenDirector 的共享 Project Host）。

### 5.3 镜头级可组合与缓存

- 每个 shot 独立 `shot_id` + `content_hash(prompt, model, seed, refs)`；相同 hash 直接复用（省 GPU/API 费用）。
- 变异只重生成受影响 shot（如改 hook 只重做 shot_1/2 与封面）。
- 支持同 shot 多 "take" 与并排对比；选择由预测分数或人工。

### 5.4 一致性与 QC

- 角色/场景：参考图 + 实体 ID + 受控 seed；一致性评分（人脸/服装 embedding 相似度）作为 gate。
- 字幕：ASR 对齐 + 行宽/字数限制 + 平台安全区（避开 UI 遮挡）。
- 音频：按平台响度目标（约 -14 LUFS），人声/音乐混音比 -12~-9 dB。
- 内容安全：文本/图像/视频多模态审核；音乐与素材版权白名单。

### 5.5 模型网关与成本

- `ModelGateway`：任务类型 → 候选模型（成本/质量/延迟）→ 重试/降级 → 缓存 → 记账。
- 视频生成抽象：`provider.generate(prompt|image|video, duration, aspect, seed) → job → poll → asset`；异步作业 + 预算上限。
- `cost_event` 记录 stage / model / tokens 或 seconds / usd；项目日报。

---

## 6. 模块 B：预测层（核心）

### 6.1 预测指标（漏斗）

| 阶段 | 指标 | 说明 |
|---|---|---|
| 曝光 | impressions / 曝光→3s 播放率 | 推荐与关注页流量 |
| 观看 | 3s 播放率、平均播放时长、完播率、25/50/75/100% 留存 | 分 checkpoint |
| 互动 | 点赞率、评论率、转发率、收藏率、关注转化率 | 各按"曝光"或"播放"分母定义（可配置） |
| 打赏 | 打赏人数占比、人均金额、gross、net（平台抽成后） | 见 §7 |
| 综合 | 爆款概率 P(views_72h ≥ 阈值)、期望观看、期望净打赏 | 阈值按账号量级/平台配置 |

### 6.2 三层瀑布

1. **Surrogate（快筛，<10ms/候选）**：多模态 embedding + 元数据 → 分位数回归（views 分位、完播、like…）；从 100 个候选筛到 10 个。训练数据：历史视频 + 24h/72h 指标；样本少时用先验 + 强正则，只做相对排序。
2. **小规模模拟（1k–10k agents）**：混合策略（LLM 采样 5–10% + 参数化策略 90–95%）；10–60 分钟/次；产出分布与归因。
3. **大规模模拟（100k–1M）**：向量化策略，LLM 只采样 1–5%（评论/语义锚点）；按 persona 分片并行；只给决赛与发布前。
4. **真实 A/B**：小流量发布/投放；唯一真值，用于校准与准入。

```
candidate(100) ──surrogate──▶ shortlist(10) ──1k–10k sim──▶ finalists(3) ──100k–1M sim──▶ top1 ──real A/B──▶ truth
```

### 6.3 模拟内核（自研）

#### 6.3.1 人群（Persona & Population）

- 分层维度：平台 × 年龄段 × 性别 × 城市线级 × 兴趣簇 × 活跃度 × 付费倾向。
- Persona 字段：id、demographics、兴趣向量、行为参数（activity、curiosity、completion_patience、like/comment/share/save/follow propensity、tipping 参数、price sensitivity、social influence）。
- 先验来源：平台公开画像 + 调研/面板 + 历史互动反推；无数据时用 LLM 合成（明确标为 prior，做敏感性分析）。
- **分层配额采样**（不独立同分布混采）；异质性是关键（2602.03794：同质饱和、异质增益）。
- 人口校准：对真实人群边缘分布做 IPF/raking；不足维度做敏感性。

#### 6.3.2 推荐环境（Feed）

- 每 tick：用户活跃 → 会话 → 曝光槽位。
- 候选池 = 目标视频 + 同期竞争视频（按赛道分层采样，固定 distractor 集）。
- 排序：`score = w_i·interest + w_q·quality + w_s·social_proof + w_f·freshness + w_c·creator_affinity + ε`，softmax top-k 采样。
  - interest：persona 兴趣向量 · video 多模态 embedding（或小 MLP）；
  - social_proof：好友点赞/转发（log 压缩）；
  - creator_affinity：关注/历史互动；
  - 非目标视频被选中也计入曝光消耗。
- 反馈回路：点赞/完播/转发 → 后续曝光加权；转发 → 社交图谱扩散（rich get richer）。
- 权重初版用先验，之后用历史数据拟合（似然/校准）。

#### 6.3.3 行为策略（Action Space v0）

对每个"曝光"依次：

1. **skip（0s 划走）vs watch**：`P(watch) = σ(f(hook_strength, interest, cover/title 匹配, 疲劳))`。
2. **retention**：分段概率到达 25/50/75/100%；由完播倾向、节奏特征、兴趣决定；输出 watch_time。
3. **观看后动作**（条件概率；用潜变量"参与倾向" g 让 like/comment/share 相关）：
   - like / dislike（watch ≥ 50%）、comment / share / save（watch ≥ 75%）、follow（complete & 喜欢）；share 触发社交扩散。
4. **打赏**（§7）：仅 complete / 高唤醒时触发。
5. 评论内容：仅对采样 1–5% 的 agent 用 LLM 生成（用于报告与定性洞察）。

> 动作空间可对照 OASIS 的 21 种动作（post / repost / like / follow / comment / do nothing 等）逐项重定义为短视频语义；图文场景的"发帖/转发"在这里变成"发布/分享给好友或群"。

| 动作 | 触发条件 | 参数化 |
|---|---|---|
| skip | 曝光 | σ(θ·x) |
| 3s view | 非 skip | 阈值/概率 |
| complete | retention 曲线 | 分段概率 |
| like / dislike | watch ≥ 50% | σ(θ·x + g) |
| comment / share / save | watch ≥ 75% | σ(θ·x + g) |
| follow | complete & 喜欢 | σ(θ·x) |
| tip(amount) | complete & 高唤醒 | 两段：是否打赏 × 档位 |
| no-action | 默认 | — |

#### 6.3.4 时间、传播与动力学

- tick = 1 min，horizon = 72h；按小时活跃曲线采样在线用户。
- 曝光来源：关注页 + 推荐 + 分享（三条）。
- 分享扩散：分享 → 好友/群（按图谱边采样）→ 新增曝光；图含同好社区（homophily）+ 弱连接。
- 冷启动：初始曝光分给种子人群（粉丝 + 兴趣匹配），例如总预算的 1–5%。
- 疲劳：同一用户重复曝光同视频 → skip↑。
- 终止：固定 72h 或仿真预算耗尽。

#### 6.3.5 输出与不确定性

- 每次模拟 N 个 seed（5–10）→ 分位数（p10/p50/p90）、爆款概率、区间。
- 归因：对关键特征做反事实（hook ±20%、封面点开率、时长、CTA 位置）→ `drivers` 带 CI。
- 输出传播曲线、漏斗、打赏分布；可视化在审核页。

### 6.4 校准

- **全局**：预测 views 分布 vs 历史分布（按创作者量级分层）→ 分位数映射/保序回归；like/completion/tip 同理。
- **账号级**：从该账号历史估计 creator_affinity、粉丝活跃、基线爆款率 → 调 persona 种子与推荐权重。
- **在线更新**：每次 FeedbackRecord → 残差 → 指数滑动（周级）。
- **版本化**：`calibration_id` 随预测落库；可回滚。
- **体检**：可靠性图、Brier、区间覆盖率（PICP）。

### 6.5 Backtest 与评测协议

- 数据集：历史视频（特征只用发布时可得：封面/标题/首 3 秒/脚本/时长/账号统计/发布时间/话题）；标签 = 24h/72h 指标。
- 切分：按时间（训练 < T，测试 > T）+ 按创作者分组（防泄漏）；至少 2 个时间窗。
- 基线：
  - B0 全局中位数 / 同类账号均值；
  - B1 GBDT（metadata + 文本）；
  - B2 多模态模型（视觉 + 音频 + 文本 embedding）；
  - B3 LLM zero-shot（参照 2604.19787、ACL'25 做法）；
  - B4 我们的 Surrogate / 模拟器。
- 指标：Spearman（排序）、log-MAE、分位校准误差、Top-10% 命中率（爆款识别 P@K）、打赏总额 MAE、**决策收益**（被选中 vs 随机）。
- 消融：去模拟 / 去打赏 / 同质 vs 异质 / 有无校准 / 不同 LLM 比例。
- 建议通过线（需按数据调整）：排序 Spearman ≥ 0.45 且比 metadata baseline 高 ≥10%；Top-decile 命中 ≥ baseline；区间覆盖率 ≥ 80%；否则模拟只用于相对排序。

### 6.6 规模分档与成本（示例，需实测）

| 档位 | agents | LLM 占比 | 单次耗时 | 相对成本 | 用途 |
|---|---|---|---|---|---|
| Surrogate | — | — | <1s | 1× | 全量候选快筛 |
| S | 1k–10k | 5–10% | 10–60 min | ~10–100× | 决赛、归因 |
| M | 100k | 2–5% | 1–3 h（分片） | ~100–300× | 发布前 |
| L | 1M | 1% | 数小时 | ~500–1000× | 里程碑/大版本，不常用 |

- 关键：向量化策略 + 缓存 + 分层抽样 + 早停（surrogate 置信足够就跳过模拟）。
- 只对"决赛 3–10 条"跑全量模拟；候选生成用 surrogate。

### 6.7 文献站位

- **底座**：OASIS（2411.11581，1M agents、X/Reddit、21 动作、推荐系统）；MiroFish（88,870★，AGPL-3.0，OASIS 驱动 + 知识图谱 persona + 报告 agent；无公开精度基准）；AgentSociety（2502.08691；2: 2607.11895，经济模块）；AgentTorch（2409.10568、2507.09901）；Concordia；SocioVerse；YuLan-OneSim。
- **短视频场景**：LLM-Augmented Digital Twin（2603.11333，User/Content/Interaction/Platform 四 twin，Interaction twin 模拟"滑动→hook→完播→互动"）；LiveSim（2608.26849，直播礼物/关注）。
- **爆款预测**：PopSim（2512.02533）；TRAIL（2602.04225）；ECP-Bench（2609.22150）；LLMPopcorn（2502.12945）；"Will It Go Viral?"（2605.18653）；LUMINA（CVPR'26 Findings）；ACL'25 "LLMs Are Natural Video Popularity Predictors"（LLM 82%，+NN 85.5%）；TriSim/LLM+diffusion（2510.16366）。
- **谨慎证据**：2604.19787（合成用户个体预测 70.7%，MCC 0.29 vs TF-IDF 0.36）；2612.12613（显式交互不一定有预测价值）；2607.02464（scaling 未必提升保真度）；2607.26348 / 2605.20767（合成用户失效与"干预错觉"）；2606.13003（多智能体优势的幻觉）。

---

## 7. 模块 C：打赏与付费

### 7.1 现状

- 学术：礼物赠送预测（MMBee KDD'24 [2407.00056]、TDGNN 等）是"观看→送礼"的多模态时序预测；LiveSim 有 gifts 动作；**没有 LLM agent 社会模拟中的打赏决策标准模型/benchmark** → 自建。
- 可参考：AgentSociety 经济模块（消费/就业）、TwinMarket（金融市场）、EconSimulacra（社会经济数字孪生）。

### 7.2 模型（v0）

对每个 agent 在观看完 / 情绪被唤起后：

- 状态变量：日预算 B_i；与创作者关系 a_i（关注/历史互动/粉丝等级）；视频唤醒度 e（音频/画面/剧情高潮的多模态特征）；社会证明 s（可见他人打赏，log）；内容质量 q；价格敏感度 κ_i。
- 两段决策：
  1. `P(tip) = σ(β0 + β1·e + β2·a + β3·s + β4·q + β5·1[B_i>0] − β6·κ_i)`
  2. 金额：档位 {1, 5, 10, 30, 60, 100, …} × 预算约束 × 情感强度（有序 logit 或 lognormal）。
- 动态：预算消耗、冷却、从众（看到别人打赏 → p↑）、打赏高峰对齐剧情高潮。
- 平台：`net = gross × (1 − platform_cut)`；报告付费率、人均、gross/net。
- 输出：`tips {p_gross_gt_0, gross_p50/p90, net_p50/p90, top_segment_contrib}` + 归因/敏感性。

### 7.3 校准与验证

- 数据：账号真实打赏流水（按视频、价格档、时间）；没有 → 输出先验 + 敏感性区间，不给点预测。
- 校准：匹配打赏率、人均金额、集中度（Lorenz）/日内分布；分新粉/老粉/路人。
- 验证：留出视频的区间覆盖；宏观守恒；反事实弹性（hook↑→完播↑→打赏↑）。

### 7.4 真实支付（后置）

- 真实变现：平台分成 API / 直播礼物；或 x402 微支付（x402-foundation/x402，6,889★；相关论文 402Pilot 2608.01341、A402 2603.01179、Five Attacks on x402 2605.11781 提示安全风险）。
- **v0 不接真实支付**，只做模拟。

---

## 8. 模块 D：RSI 内容自改进

### 8.1 循环

```
Elite ← initial candidates (from Studio)
for gen in 1..G:
   mutations ← propose(Elite, operators, lessons, bandit_weights)   # 8–24 个
   quick ← surrogate(mutations)                                      # 全部
   finalists ← top-k(quick)                                          # 3–8
   preds ← simulate(finalists)                                       # 小/大规模
   Elite ← select(Elite + finalists by Pareto + novelty)
   archive.add(Elite)
   lessons ← reflect(preds, failures) → Skill/Lesson store
   bandit.update(operators, observed lift)
   if real_feedback_available: validate & recalibrate
```

- 每代保留 baseline 与"空变异"对照（测噪声/显著性）。

### 8.2 基因组与变异算子

- 可独立变异：hook（首 3s 画面/台词/字幕）、标题、封面、叙事结构（beat 顺序/增删）、镜头节奏、单 shot 内容、配音情绪、BGM、CTA、发布时间、话题。
- 算子库（v0）：`hook_rewrite`（curiosity/conflict/shock/POV/listicle/demo/before-after）、`title_variant`（数字/疑问/对比/身份/损失厌恶）、`cover_variant`（选帧+大字+高对比）、`pacing`（缩短前 3s、pattern interrupt、前移 payoff）、`beat_edit`（加冲突/减铺垫/提前 CTA）、`shot_regen(shot_id)`、`audio`（BGM/语速/音色）、`packaging`（发布时间/话题/caption）。
- 每个算子记录成本、适用条件、历史成功率（bandit）。

### 8.3 选择算法（v0）

- 多目标：P(viral)、E[views]、E[completion]、E[tips]、成本、合规。
- NSGA-II / 加权标量化 + 约束；MAP-Elites 网格（hook 类型 × 节奏 × 主题）保持多样性。
- 算子选择：Thompson Sampling / UCB；早停：连续 2 代无提升或预算耗尽。
- 与真实 A/B 结合：Top-1 进小流量测试，贝叶斯更新。

### 8.4 反思与经验（GEPA 思路）

- 每次失败/提升，LLM 写一条可迁移经验（≤200 字），例如"3s 内人脸特写 + 疑问句 → 完播 +6%"。
- 经验进入 `Skill/Lesson Store`（带证据、适用人群、过期时间）；下一轮注入变异 prompt；同 GEPA（2507.19457）的 reflective prompt evolution。
- 经验可被反证：证据与置信度落库，周级衰减/清理。

### 8.5 防作弊 / 防过拟合 / 安全

- 评估器版本固定；RSI 不能改评估代码、校准参数、评估 prompt。
- 黄金集：一批真实历史视频；任何变异入精英集前须在黄金集上不劣化。
- 模拟-现实差距监控：每周比较；Spearman 掉到阈值下 → 冻结 RSI、先校准。
- 空变异/Sham 对照；多重比较校正。
- 预测与真实双门槛：只在模拟器上涨 → 标记 suspected hack，人工审查。
- 安全：内容审核、版权检测、禁止违规话术；发布人工确认。
- 漂移（RSI-Drift 2612.21771）：平台/世界变化时旧策略失效 → 滚动回测 + 经验过期。

### 8.6 从 Harness-RSI 到 Model-RSI（路线）

- v0：只进化"内容配置"（prompt/hook/标题/封面/结构），权重不动。
- v1：进化 harness（Studio 的 prompt 模板、工具选择、生成参数）→ OpenRSI、RSI-Galaxy（2612.41368）、NavRSI（2612.25663）、RSI-Exam（2612.12838）。
- v2：用轨迹做 SFT/RL（AgentJet 2606.04484 等）→ Model-RSI（成本高，后置）。

### 8.7 参考工作

- SwarmRSI（2610.20431）、NOVA-AutoResearch（2612.08441）、Raven（2609.33439）、SwarmEvolve（2611.08483）；
- COEVO（2609.33398）、RSIgen（2610.18688）、E-SPL（2602.14697）、GEPA（2507.19457）、AlphaEvolve（2506.13131）、OpenEvolve、EvoMap/evolver、OpenRSI、DGM、AI Scientist；
- RSI-Exam（2612.12838）、RSI-Drift（2612.21771）、RSI-Scale（2612.40527）；
- 综述：2507.21046、2508.07407、2601.12538、2610.00093。

---

## 9. 工程实现

### 9.1 仓库结构（monorepo，先模块化单体）

```
/video-rsi
  apps/api/            # FastAPI：项目/审核/查询
  apps/worker/         # 作业执行：生成/渲染/模拟/评估
  packages/core/       # 领域模型、schema、状态机、事件
  packages/studio/     # 生成管线、tools、模型网关、渲染
  packages/sim/        # persona、feed、行为策略、打赏、kernel、校准
  packages/surrogate/  # 特征、训练、推理、校准
  packages/rsi/        # 算子、选择、档案、反思、guardrails
  packages/evals/      # backtest、指标、报表
  infra/               # docker compose、迁移脚本
  data/schemas/        # 全部 JSON Schema / 样例
```

### 9.2 服务与数据流

| 服务 | 职责 |
|---|---|
| api | 项目/审核/查询；启动与取消 run |
| worker | 消费队列：生成、渲染、模拟、评估、回流解析 |
| scheduler | 定时：校准、周报、重跑 |
| model-gateway | 统一模型调用/重试/缓存/记账 |
| sim-engine（库+worker） | 分片执行模拟、汇总 |
| surrogate（库+worker） | 特征、推理、训练 |
| collector | 拉取/导入真实 24h/72h 指标 |

### 9.3 技术选型（不依赖 Agent 框架）

- Python 3.12；FastAPI；Postgres（业务）+ S3/MinIO（资产）+ DuckDB/ClickHouse（指标）+ Qdrant/pgvector（embedding）。
- 队列：Postgres `SKIP LOCKED` 起步 → NATS/Kafka（规模化后）。
- 数值：NumPy / PyTorch（surrogate / 向量化策略）；asyncio + 进程池；sim 按 persona 分片。
- 渲染：FFmpeg CLI + 自有 Timeline DSL。
- **自研组件**：AgentLoop / ToolRegistry / StateMachine / ArtifactStore / JobQueue / SkillRegistry / FeatureStore / SimKernel / RSI Orchestrator。
- 明确不用：LangGraph / AutoGen / CrewAI 等编排框架、OASIS / MiroFish 代码；只借鉴思想与接口设计。

### 9.4 并发与规模

- 无状态 worker；`job_key = hash(inputs)` 幂等；重试上限/超时/缓存。
- 模拟分片：按 persona 桶（如 128 桶）并行，每桶独立 seed；汇总写对象存储。
- 规模增长顺序：Surrogate → 1k sim → 10k → 100k → 1M；每一级都先过成本/收益评估。

### 9.5 可观测性与成本

- 每次 run 有 trace（步骤、工具、模型、耗时、token/GPU 秒、USD）。
- Dashboard：预测 vs 真实、校准误差（可靠性图）、RSI 代际曲线（Pareto 前沿）、算子胜率、单条视频成本。

### 9.6 安全与合规

- 内容安全（文本/图像/视频）、隐私（仅合成 persona，不采集个人数据）、审计、权限（只有人能点发布）。
- Prompt 注入防护：把抓取内容/评论当作不可信数据；工具权限白名单。

---

## 10. 12 周落地路线图与验收标准

| 周 | 里程碑 | 交付 | 验收标准 |
|---|---|---|---|
| W1–2 | 数据与回测骨架 | 历史数据集、backtest harness、B0–B2 基线 | 指标可复现；基线报告 |
| W3–4 | Studio MVP | 一条 brief → 3–5 条 15–30s 视频（脚本/分镜/生成/合成/封面） | 人工可看懂；时长/字幕/响度达标；单条成本可接受 |
| W5–6 | 预测 v0 | Surrogate、persona v1、1k sim、打赏 v1 | 回测 vs baseline；区间覆盖 ≥80% |
| W7–8 | 校准 + 10k/100k 混合 | 校准版本、分位数输出、消融实验 | 排序提升；成本可控 |
| W9–10 | RSI v0（shadow） | 变异→评估→选择→归档；无自动发布 | 8 代内 sim 提升 ≥15% 且黄金集不劣化 |
| W11–12 | 真实 A/B + 回流 | 2–3 条/周发布；24h/72h 回流再校准 | 预测误差下降 ≥10%；决策收益为正 |

---

## 11. 风险清单

| 风险 | 触发信号 | 应对 |
|---|---|---|
| 模拟保真度不足（seed 敏感、同质化） | 回测差、区间覆盖低 | 异质 persona、分层采样、校准、只做相对排序 |
| LLM 成本失控 | 单条成本超预算 | 瀑布 + 向量化 + 缓存 + 早停 |
| Reward hacking / 过拟合模拟器 | 模拟涨、真实不涨 | 双门槛、黄金集、空变异、评估器冻结、人工审查 |
| 数据缺失（尤其打赏） | 无真实流水 | 先验 + 敏感性区间；不输出点预测 |
| 平台变化/算法漂移 | 回测误差突增 | 周级再校准 + 漂移检测（RSI-Drift） |
| 合规/版权/安全 | 审核不通过 | 审核 gate、版权白名单、人工确认、禁止违规话术 |
| 团队把模拟当"水晶球" | 对外承诺精度 | 明确话术：预测是排序与决策工具，不是保证 |

---

## 12. 参考

**视频 Agent 开源（已拆）**
- ThinkFlowLab/OpenDirector — https://github.com/ThinkFlowLab/OpenDirector （1,291★, Apache-2.0）
- HKUDS/ViMax — https://github.com/HKUDS/ViMax （13,734★, MIT）
- openfilm/openfilm — https://github.com/openfilm/openfilm （11,394★, MIT）
- video-db/Director — https://github.com/video-db/Director （1,622★, MIT）
- seme-org/open-director — https://github.com/seme-org/open-director （146★, LGPL-3.0）
- HKUDS/VideoAgent — https://github.com/HKUDS/VideoAgent （2,273★）
- HBAI-Ltd/Toonflow-app — https://github.com/HBAI-Ltd/Toonflow-app （25,347★）

**社会模拟底座**
- OASIS — arXiv:2411.11581 · https://github.com/camel-ai/oasis
- MiroFish — https://github.com/666ghj/MiroFish （88,870★, AGPL-3.0）
- AgentSociety — arXiv:2502.08691 · AgentSociety 2 — arXiv:2607.11895 · https://github.com/tsinghua-fib-lab/AgentSociety
- AgentTorch — arXiv:2409.10568、2507.09901 · https://github.com/agenttorch/agenttorch
- Concordia — https://github.com/google-deepmind/concordia
- LLM-Augmented Digital Twin — arXiv:2603.11333 · LiveSim — arXiv:2608.26849

**短视频/热度预测**
- PopSim — arXiv:2512.02533
- TRAIL — arXiv:2602.04225
- ECP-Bench — arXiv:2609.22150
- LLMPopcorn — arXiv:2502.12945
- Will It Go Viral? — arXiv:2605.18653
- LUMINA — CVPR 2026 Findings
- LLMs Are Natural Video Popularity Predictors — ACL 2025 Findings
- LLM + Diffusion 社会模拟（TriSim 线）— arXiv:2510.16366
- LLM Agents Predict Social Media Reactions… — arXiv:2604.19787

**打赏 / 支付**
- MMBee — arXiv:2407.00056 (KDD'24)
- x402 — https://github.com/x402-foundation/x402 · 402Pilot — arXiv:2608.01341 · A402 — arXiv:2603.01179 · Five Attacks on x402 — arXiv:2605.11781
- TwinMarket — https://github.com/FreedomIntelligence/TwinMarket · EconSimulacra — arXiv:2606.26883

**RSI**
- SwarmRSI — arXiv:2610.20431 · NOVA-AutoResearch — arXiv:2612.08441 · Raven — arXiv:2609.33439 · SwarmEvolve — arXiv:2611.08483
- COEVO — arXiv:2609.33398 · RSIgen — arXiv:2610.18688 · E-SPL — arXiv:2602.14697 · GEPA — arXiv:2507.19457 · AlphaEvolve — arXiv:2506.13131
- RSI-Exam — arXiv:2612.12838 · RSI-Drift — arXiv:2612.21771 · RSI-Galaxy — arXiv:2612.41368 · NavRSI — arXiv:2612.25663
- OpenRSI — https://github.com/study8677/openrsi · EvoMap/evolver — https://github.com/EvoMap/evolver · OpenEvolve — https://github.com/algorithmicsuperintelligence/openevolve · DGM — https://github.com/jennyzzt/dgm

---

*本文件为架构草案（v0.1）。下一步：将其拆成里程碑任务清单与接口契约（JSON Schema），先落地 W1–2 的 backtest harness 与数据字典。*
