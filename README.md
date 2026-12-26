# Codex PCB Toolkit

给 Codex 用的 PCB 设计工具箱。用一个 `$pcb-suite` 入口调用电路设计、原理图审查、嘉立创 EDA、KiCad、PCB 布局布线和出板复核技能。

**V4 公开精简版**　[下载安装包](https://github.com/skylucao/codex-pcb-toolkit/raw/refs/heads/main/pcb-toolkit-v4.zip) · [校验值](SHA256SUMS.txt) · [测试与限制](TESTS.md) · [来源和许可](THIRD-PARTY-NOTICES.md)

## 快速安装

需要 Python 3.10 或更新版本。下载 **pcb-toolkit-v4.zip**，在下载目录打开终端。运行前可先查看 [安装器源码](installer.py)，核对下载文件的 SHA-256。

```powershell
python .\pcb-toolkit-v4.zip --verify
python .\pcb-toolkit-v4.zip --dry-run
python .\pcb-toolkit-v4.zip
```

Windows 也可将上述安装包解压到新目录，双击 `install.cmd`。默认离线安装 **29 个技能**，包括统一入口。无需另装 Python 依赖。安装后新开 Codex 对话。

### 可选的第 30 个技能

如需 [嘉立创 CLI 操作指引](https://github.com/Annmlo/JLC_CLI_SKILL/tree/3f506859660c2749620db336941ffb276c8dcacc)，可直接改用下面的命令，也可在安装后补装。它会从作者仓库的固定提交下载 4 个文件，逐个验证 SHA-256 后写入。下载或校验失败将停止安装。

```powershell
python .\pcb-toolkit-v4.zip --with-jlc-cli
```

这个选项只安装操作指引。嘉立创 EDA、CLI 程序、KiCad、仿真器、Run API Gateway 及宿主插件均需另行准备。更新检查单列未安装的选装项。Playwright 脚本需要 Bash 和 npx。

> **旧桥仅限可信环境。** 安装器不会启动服务。兼容旧客户端的本机桥允许跨来源请求，不提供调用者身份校验。仅在隔离的可信环境中临时开启，使用完立即停止。只查 API 文档无需启动。

## 试一试

在 Codex 中输入自然语言，或明确点名入口。

- `$pcb-suite 帮我检查这块主板的电源走线、回流路径和连接器方向，先列出风险和测点。`
- `$pcb-suite 复核这版原理图，分开列出已确认问题和需要实测的项目。`
- `$pcb-suite 仅检查更新，不修改文件。`

| 环节 | 包内示例 |
| --- | --- |
| 方案与原理图 | 电源设计、数据手册、外设接口、STM32、原理图审查 |
| EDA | 嘉立创 API 2.0.1 参考与旧桥适配、EPRJ3 2.2.13、KiCad |
| PCB | 摆件、布线、差分等长、电源、回流、机械净距 |
| 复核 | 仿真、硬件评审、改版和发布检查 |

## 安装范围与撤销

- 默认写入 `CODEX_HOME`，未设置时使用用户目录下的 `.codex`。试装可追加 `--home "D:\PCB-Test"`。
- 仅覆盖已识别的旧版本。备份与变更清单放在目标目录的 `pcb-suite-backups`。遇到未知定制会保留并提示，统一入口或全局规则有未识别的改动时会停止。
- 安装会在目标目录的 `AGENTS.md` 添加 PCB 使用前检查规则。调用时可能访问上游仓库查询版本，不会自动升级。离线可指定 `--offline` 给更新检查脚本。给安装器追加 `--remove-rule` 只移除该规则，技能文件仍保留。
- 首次实用前，请在工程副本和正确的客户端会话中核对结果。真实编辑器的测试范围见 [测试记录](TESTS.md)。

本项目为独立整理的免费适配版，保留各上游许可。Annmlo 的相关资料禁止转售，详见 [许可原文](LICENSE-Annmlo.txt)。
