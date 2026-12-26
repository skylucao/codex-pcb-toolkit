# 来源与使用范围

Codex PCB Toolkit V4 是独立适配和集成版本。各上游作者保留相应权利。本项目没有采用一份统一许可证覆盖所有第三方内容。内层包为 `skills-v4.zip`，以下相对路径按安装后的 `skills` 目录列出。

| 内容及来源 | 许可与适配 |
| --- | --- |
| [Annmlo / SchematicPCBlayoutSkill](https://github.com/Annmlo/SchematicPCBlayoutSkill/tree/430db28a35f6341eb5afcaaf20cc06bf4e167a50) | Copyright (c) 2026 Annmlo · [Annmlo No-Resale License 1.0](LICENSE-Annmlo.txt)。免费再分发，禁止转售。已适配 22 个技能入口、5 个共用文件的路径和索引，3 份材料按需引用。详见 `pcb-suite/references/annmlo/LOCAL.md`。本版本由项目维护者整理，未经 Annmlo 官方发布。 |
| [EasyEDA API](https://github.com/easyeda/easyeda-api-skill/tree/9c1ae6ade398e1b1eafda4ea9d9e2b6931ed7e43) | 上游 SKILL.md 标注 MIT，随附 [MIT 条款](LICENSE-EasyEDA-API.txt)。保留旧版本地 WebSocket 桥，修正重连和多窗口请求，适配 Codex 字段。依赖 [ws](https://github.com/websockets/ws) 的 MIT 许可在 `easyeda-api/node_modules/ws/LICENSE`。 |
| [EasyEDA EPRJ3](https://github.com/easyeda/easyeda-eprj3-skill/tree/594be6ebd1febc3001fd3aa3787eba7ffbd37b47) | MIT · `easyeda-eprj3/LICENSE`。 |
| [KiCad Agent](https://github.com/Seahan1/kicad-agent/tree/f1798ab69ead04c71d36209e785a5d2aef12d365) | 保留 Windows 检查适配。许可原文在 `pcb-suite/references/licenses/kicad-agent-LICENSE`。 |
| [Electronics](https://github.com/magnus919/agent-skills/tree/0c4855fa7ece44b6280afdf4d99db4a5ca2f6d23/electronics) | MIT · `pcb-suite/references/licenses/electronics-LICENSE.md`。 |
| [Playwright skill](https://github.com/openai/skills/tree/main/skills/.curated/playwright) | `playwright/LICENSE.txt` 和 `playwright/NOTICE.txt`。 |
| [Frontend Design](https://github.com/anthropics/skills/tree/main/skills/frontend-design) | `frontend-design/LICENSE.txt`。 |
| [JLC CLI skill](https://github.com/Annmlo/JLC_CLI_SKILL/tree/3f506859660c2749620db336941ffb276c8dcacc) | 不随包分发。仅在选择 `--with-jlc-cli` 时从原仓库获取，请遵守原作者条款。 |

统一入口、安装流程、校验、版本检查和本地兼容性测试由本项目整合。包内的来源记录在 `pcb-suite/references/sources.json`。未捆绑宿主托管的浏览器、PDF、表格技能和系统安装器，也没有附带编辑器、私有项目和历史备份。

## 通用聊天版 4.1

专题资料改编自 [Annmlo 原项目](https://github.com/Annmlo/SchematicPCBlayoutSkill/tree/430db28a35f6341eb5afcaaf20cc06bf4e167a50)，保留署名、来源和原始许可。整理了标题、链接及聊天场景说明，并添加中文卡片和客户端。此为独立适配版，免费提供，请勿转售原资料或其适配副本。
