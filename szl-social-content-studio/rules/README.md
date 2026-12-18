# 平台规则 / 算法口径库（rules/）

文件名：`platform-rules.json`；维护脚本：`scripts/rules.py`

## 收录口径（用户 2026-10-08 定）

| 类型 | 是什么 | 硬约束 |
|---|---|---|
| `official` | 平台规则中心 / 官方公告原文或可核对的官方页面 | `source` 必须写明文件名或页面名，有直链填进 `evidence_url` |
| `folk` | 民间实操口径、服务商共识、第三方统计 | **必须写 `source` 出处**；不得标 `high` |

**为什么两类都收**：平台经常不在官方文档里写算法细节（比如标签几个最好、几点发），实际跑号靠的是民间口径；但这些口径没有官方背书，所以必须标出来，让人知道哪句是硬规矩、哪句是经验值。

## 用法

```
python scripts/rules.py stats                       概况：各平台条数、官方/民间、过期/临期
python scripts/rules.py check  --platform xhs       90 天体检（有过期条目退出码为 1）
python scripts/rules.py list   --platform douyin --source-type folk
python scripts/rules.py search 导流                 全文搜，写稿前查某话题最新口径
python scripts/rules.py add --platform xhs --topic "…" --claim "…" \
        --source-type folk --source "出处" --confidence medium --action "写稿时怎么做"
python scripts/rules.py refresh --id douyin-003     核实后置新「上次核实日」，重算截止日
python scripts/rules.py remove --id xhs-999 --reason "官方已废止"   退休归档（xhs-999 是示例占位，别拿真实 id 试）
python scripts/rules.py verify                      结构校验
```

## 90 天过期提醒怎么算

**时钟挂在「上次核实日 `last_verified`」上，不挂在规则发布日上。**
理由：2021 年施行的《微博社区公约》今天依然有效；真正会过期的是「我上次去核实它」这个动作。
所以 `review_by = last_verified + 90 天`，`scripts/rules.py refresh` 就是把这个日期推到今天。

技能层面的硬性动作：**每次要针对某平台写/发内容前，先跑一次 `check --platform <平台>`；报出过期条目时，必须先联网核实再动笔**，并在告知用户时说明哪些口径已经超过 90 天没核。

## 当前库存（2026-11-17 第七次核验后，共 50 条；实时数字以 `rules.py stats` 为准）

| 平台 | 条数 | 官方 / 民间 | 拿到官方直链 |
|---|---|---|---|
| 全平台 | 4 | 2 / 2 | 2 |
| 小红书 | 12 | 7 / 5 | 1 |
| 抖音 / 视频号 | 21 | 18 / 3 | 15 |
| 朋友圈 / 微博 | 7 | 6 / 1 | 5 |
| 知乎 | 6 | 3 / 3 | 2 |

> 2026-11-17 第七次核验新增 9 条：`all-004`、`douyin-018~021`、`xhs-009~012`（复核截止 2027-02-15）。出处可信度分档、以及「存量 41 条本轮未逐条复验」的说明，见 `platform-rules.json` 的 `notes`。

**已知短板（不遮掩）**：
- 小红书 12 条里只有 1 条拿到可核对的直链（且为官方公告的权威媒体转载页）—— 规则入口在 App 内「规则中心/薯管家」，Web 端拿不到稳定 URL，需要人工打开 App 补链后再提置信度。
- 25 条缺 `evidence_url`，其中标记为 official 的是有原文仅缺直链（含抖音生活服务 / 电商学习中心需登录的规则页，正文经公开搜索索引取得）。
- 6 条 `confidence: low`（小红书 CQS 分/9图、抖音发布时间/口播 ASR、微博标签、知乎 AI 文本特征）——**是经验值，别写进机械校验**，只能当参考。
- 朋友圈「发圈频率 / 字数上限」官方无任何明文，因此没凑条目。
