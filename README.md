# szl-skills

> 宋忠利（Song Zhongli）的 WorkBuddy / Agent Skill 合集。每个子目录是一个独立技能，可单独安装、单独使用。

© 2026 宋忠利（Song Zhongli）。各技能按其自带许可证发布，详见每个子目录内的 `LICENSE.txt`。

## 技能列表

| 技能 | 说明 | 许可证 | 状态 |
|---|---|---|---|
| [szl-social-content-studio](szl-social-content-studio/) | 自媒体内容工坊：全平台中文写作，内置 53 条平台规则库、7 个垂类配方、对标结构抽取与 AI 味检测 | CC BY-NC 4.0 | v3.18 |

## 安装

克隆本仓库后，把需要的**单个技能子目录**复制到你的 Agent 技能目录即可，例如安装自媒体内容工坊：

```bash
git clone <this-repo> szl-skills
cp -r szl-skills/szl-social-content-studio ~/.workbuddy/skills/
```

重启 Agent，技能自动出现在技能列表。不需要的技能子目录不复制即可。

## 目录约定

```
szl-skills/
├── README.md                    本文件：合集说明与技能索引
├── .gitignore
└── <skill-name>/                 每个 skill 一个子目录，自包含
    ├── SKILL.md                  agent 主控文件（必需）
    ├── README.md                 该技能的项目说明
    ├── LICENSE.txt               该技能的许可证
    └── ...                       该技能的资源与脚本
```

每个技能**自包含、互不依赖**：只复制你要的那个子目录就能用，不用把整个仓库搬过去。

## 许可证说明

本仓库是容器，本身不附加统一许可证。**每个技能有自己的许可证**，以对应子目录内的 `LICENSE.txt` 为准。当前技能采用 CC BY-NC 4.0（署名-非商业性使用）：可自由复制、修改、分发用于非商业目的，但须保留署名与许可声明，且禁止商用。

## 关于隐私

技能的 `knowledge-base/` 是使用者自己喂资料的私有目录，已加入 `.gitignore` 且被各技能的打包脚本排除，不会随仓库外流。请勿把真实客户数据或商业资料提交到公开仓库。
