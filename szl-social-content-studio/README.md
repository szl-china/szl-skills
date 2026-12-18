# 自媒体内容工坊 · Social Content Studio

> 一个面向 AI Agent 的全平台中文自媒体写作技能：覆盖小红书 / 抖音 / 视频号 / 朋友圈 / 知乎，内置平台规则口径库、垂类配方、对标账号结构抽取与 AI 味检测，写出来的稿子可核验、可追溯、不踩合规红线。

[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](LICENSE.txt)

---

## 为什么做这个

市面上大多数「AI 写文案」技能是一段提示词，写得好不好全凭模型心情，规则全靠记忆。这个技能把三件通常靠感觉的事变成了**可验证的工程**：

1. **平台规则会过期** —— 内置 53 条平台规则 / 算法口径，每条带来源、可信度分级（official / folk）和 90 天过期提醒。写稿前先跑体检，超过 90 天没核实的条目会报警，逼你去查最新口径，而不是拿旧规则写今天的稿。
2. **垂类配方能自己长** —— 7 个垂类 Profile（宠物 / 女装 / 育儿 / 餐饮 / 美妆个护 / 养生药店 / 公职招录科普）。词库可以从真实语料里挖，缺什么字段明确标出来，不允许 AI 现编。
3. **对标账号只学结构不抄内容** —— 从公开作品里抽「开头干什么、中间怎么推进、结尾留什么钩子」的结构公式，取其骨架、用自己的素材填内容，从机制上避开抄袭。

再加一个 AI 味检测器：把「这段像不像机器写的」量化成 0–100 分，改写前后可对比。

## 能做什么

| 你说 | 它做 |
|---|---|
| 写一篇空气炸锅的小红书种草笔记 | 出标题 + 正文 + 标签，自动避开极限词 |
| 给我起 10 个抖音口播标题 | 出带钩子、能过标题张力自检的标题 |
| 写知乎长文：xxx 怎么选 | 按八段式结构出长图文 |
| 把这段文案 AI 味降下来 | 先打分、再改写、再复测验证分数下降 |
| 小红书现在新规是 XXX | 记进规则库，下次写稿前自动体检 |
| 这是我家的产品资料 | 存进私有知识库，之后按真实数据写，缺的标【待补充】 |

## 目录结构

```
szl-social-content-studio/
├── SKILL.md                  主控路由（agent 读这个，按需加载子文件）
├── CHANGELOG.md              版本变更记录（V3.18）
├── LICENSE.txt               CC BY-NC 4.0 全文
├── references/               分层规则：平台写法、垂类 Profile、合规、标题公式、交付格式
├── rules/                    平台规则库 53 条 + 90 天过期体检
├── verticals/                垂类配方 + 抽词候选
├── benchmarks/               对标账号结构公式库
├── scripts/                  8 个纯标准库 Python 工具
└── knowledge-base/           你的私有资料（运行时生成，不随发布包外流）
```

## 安装

适用于 WorkBuddy / Claude Skill 等支持 `SKILL.md` 的 Agent 环境：

本技能位于合集仓库 `szl-skills` 的 `szl-social-content-studio/` 子目录。克隆后把该子目录复制到技能目录：

```bash
git clone <this-repo> szl-skills
cp -r szl-skills/szl-social-content-studio ~/.workbuddy/skills/
```

重启 Agent，技能自动出现在技能列表。只复制这一个子目录即可，不依赖仓库里的其他内容。

**依赖**：核心 3 个模块（`rules.py` / `vertical.py` / `benchmark.py`）只用 Python 标准库，零依赖。`make_cards.py` 生成图文卡片时需要 Pillow（可选）。

```bash
pip install Pillow   # 仅当需要用 make_cards.py 时
```

## 核心工具

规则库维护：

```bash
python scripts/rules.py check                    # 90 天过期体检
python scripts/rules.py stats                    # 各平台条数 / 官方民间分布
python scripts/rules.py search 导流               # 查某话题最新口径
```

垂类配方：

```bash
python scripts/vertical.py list                  # 各垂类配方完整度
python scripts/vertical.py gap --key pet         # 报缺口：缺什么、需要什么语料
python scripts/vertical.py mine --file 语料.txt --key pet   # 从真实语料抽候选词
```

对标结构抽取：

```bash
python scripts/benchmark.py use --platform xhs --vertical food   # 取可用结构公式
python scripts/benchmark.py verify                                # 反抄袭红线校验
```

AI 味检测：

```bash
python scripts/ai_flavor_check.py --text "你的文案"              # 出 0–100 分和命中痕迹
```

## 合规设计

技能内置三级红线，写稿时分级处理：

- **L1 硬性红线**（医疗承诺 / 极限用语 / 价格误导等）—— 命中即改，不放行
- **L2 规则红线**（平台明文规则）—— 命中必改
- **L3 运营建议**（经验值、民间口径）—— 只提示不阻断，且必须标来源

规则库每条都带 `confidence` 分级：`official`（平台官方明文）与 `folk`（民间经验，必须写出处）。低置信度条目只作参考。

`benchmarks/` 里的结构公式遵循「只抽结构、不抄内容」原则：禁止入库对方的原句、标题原文、具体选题、图片和数据。发布包中的示例账号信息已脱敏。

## 许可证与版权

© 2026 宋忠利（Song Zhongli）

本项目以 **CC BY-NC 4.0**（署名-非商业性使用）发布：

- 可以自由复制、修改、分发、用于个人和非商业目的
- **必须保留作者署名与许可证声明，标明你所做的修改**
- **禁止用于任何商业目的**（付费代写、代运营、商业产品交付等）

完整条款见 [LICENSE.txt](LICENSE.txt)。

## 关于私有资料

`knowledge-base/` 是使用者自己喂资料的地方（产品手册、公司介绍、价目表等），**默认不随发布包外流**。`scripts/package.py` 打包时会自动排除该目录：

```bash
python scripts/package.py --market    # 生成干净的发布包，自动排除私有资料
```

不要在公开仓库的 `knowledge-base/` 里放真实客户数据或商业资料。
