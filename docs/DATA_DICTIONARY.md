# Data Dictionary — `videos` 表（W1–2 冻结版 v1）

本文件定义 **回测/预测用的最小数据集**。所有后续模块（Surrogate、社会模拟、RSI 评估）都从这张表派生特征与标签。

- 一行 = 一条已发布视频
- **特征**：发布时间点已知的内容/账号信息（t0）
- **标签**：发布后 24h / 72h 的真实结果
- 命名：snake_case；时间 ISO-8601 UTC；金额为人民币元（示例）
- 对应 Schema：`schemas/*.schema.json`（预测/治理对象）；本表以本文件 + `validate_videos()` 为准

---

## 1. 标识与元信息

| 字段 | 类型 | 说明 | 备注 |
|---|---|---|---|
| `video_id` | string (PK) | 视频唯一 ID | 不可重复 |
| `creator_id` | string | 创作者匿名 ID | 假名化；映射表不入库 |
| `platform` | enum | `douyin` / `tiktok` / `bilibili` / `xhs` | 可扩展，需同步特征工程 |
| `published_at` | ISO-8601 UTC | 发布时间 | 时区必须带；按此切分 train/test |
| `category` | string | 内容类目（如 知识/搞笑/美食/剧情/测评/情感/生活） | 自由文本，训练时 one-hot |

## 2. 内容特征（发布时可得，t0）

| 字段 | 类型 | 单位 | 说明 |
|---|---|---|---|
| `duration_s` | float | 秒 | 视频总时长 |
| `publish_hour` | int 0–23 | 时 | 发布小时（由 `published_at` 派生） |
| `title_len` | int | 字 | 标题字数 |
| `hashtag_count` | int | 个 | 话题/标签数量 |
| `cover_text_len` | int | 字 | 封面上的文字字数（0 = 无字） |
| `first3s_has_face` | bool | — | 前 3 秒是否出现人脸 |
| `first3s_text_chars` | int | 字 | 前 3 秒屏显文字字数 |
| `hook_type` | enum | — | `curiosity` / `conflict` / `shock` / `pov` / `listicle` / `demo` / `before_after` / `other` |
| `n_shots` | int | 个 | 镜头数 |
| `avg_shot_len_s` | float | 秒 | 平均镜头时长（`duration_s / n_shots`） |
| `voice_present` | bool | — | 是否有人声/配音 |
| `music_present` | bool | — | 是否有 BGM |

> 后续可扩展（W5–6）：`video_embedding`（多模态向量，存 npz/parquet 旁路表）、`cover_embedding`、`audio_embedding`、`ocr_text`、`asr_text`。

## 3. 账号特征（发布时可得，t0）

| 字段 | 类型 | 说明 |
|---|---|---|
| `creator_followers` | int | 发布时粉丝数 |
| `creator_post_age_days` | int | 账号年龄（天） |
| `creator_avg_views_30d` | float | 过去 30 天平均播放量 |
| `creator_avg_tip_rate_30d` | float (0–1) | 过去 30 天平均打赏率（打赏人数 / 播放） |

## 4. 标签（发布后 24h / 72h 结果）

### 4.1 播放与观看

| 字段 | 类型 | 说明 |
|---|---|---|
| `views_24h` / `views_72h` | int | 发布后 24h / 72h 播放量（主标签） |
| `plays_3s_24h` | int | 发布后 24h 的 3 秒有效播放数 |
| `completion_rate_24h` | float (0–1) | 24h 完播率（看完人数 / 播放人数） |

### 4.2 互动（24h / 72h 成对）

| 字段 | 类型 | 说明 |
|---|---|---|
| `likes_24h` / `likes_72h` | int | 点赞数 |
| `comments_24h` / `comments_72h` | int | 评论数 |
| `shares_24h` / `shares_72h` | int | 转发/分享数 |
| `saves_24h` / `saves_72h` | int | 收藏数 |
| `follows_24h` / `follows_72h` | int | 新增关注数 |

### 4.3 打赏（24h / 72h 成对）

| 字段 | 类型 | 说明 |
|---|---|---|
| `tips_gross_24h` / `tips_gross_72h` | float | 打赏总额（用户支付口径，元） |
| `tips_net_24h` / `tips_net_72h` | float | 平台抽成后净额（本仓库示例按 50% 抽成） |
| `tips_count_24h` / `tips_count_72h` | int | 打赏笔数 |

## 5. 派生指标（评测/报告用，不落表）

| 指标 | 公式 | 用途 |
|---|---|---|
| `like_rate` | `likes / views` | 互动率 |
| `comment_rate` | `comments / views` | 讨论度 |
| `share_rate` | `shares / views` | 传播系数 |
| `save_rate` | `saves / views` | 收藏率 |
| `follow_rate` | `follows / views` | 转粉率 |
| `tip_rate` | `tips_count / views` | 打赏率（人数近似用笔数） |
| `tips_per_view` | `tips_gross / views` | 每播放打赏收入 |
| `viral` | `views_72h >= 该账号量级 P90` | 爆款标签（按账号量级分桶） |

## 6. 校验规则（`vse.data.io.validate_videos`）

- 必填列齐全（`REQUIRED_COLUMNS`）
- `video_id` 非空且唯一
- `published_at` 可解析、非空
- 计数/金额/时长 ≥ 0
- 比率（`completion_rate_24h`、`creator_avg_tip_rate_30d`）∈ [0, 1]
- `views_72h >= views_24h`

## 7. 对象契约（JSON Schema）

| Schema | 用途 |
|---|---|
| `schemas/content_genome.schema.json` | RSI 变异对象：hook/标题/封面/脚本/分镜/打包/规格 |
| `schemas/prediction_run.schema.json` | 预测输出：分位数、爆款概率、打赏、归因、校准版本、成本 |
| `schemas/feedback_record.schema.json` | 发布后真实指标回流 |
| `schemas/persona.schema.json` | 模拟 agent（分层/行为参数/钱包） |
| `schemas/experiment.schema.json` | RSI 代际实验（父代/变异/选择） |

示例：`examples/content_genome.example.json`、`examples/prediction_run.example.json`。

## 8. 关于样本数据

`data/sample/videos_sample.csv` 是 **合成数据**（`vse.data.synthetic.generate_videos`，seed=20261227）：900 行、36 个创作者、2026-10-01 起 84 天。生成过程对特征 → 播放/互动/打赏设置了已知关系，仅用于跑通 harness 与测试，**不能当作真实世界的效应量**。

真实数据接入要求见 `data/README.md`；最小字段 = 本文件 §1–§4。
