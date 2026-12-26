# PCB 设计助理 4.1 ｜ 豆包、DeepSeek 和通用对话

## 不写代码

1. 打开 `PCB-Chat.html`，选择任务并补充参数，复制生成的文字。页面若显示源代码，请先解压工具包，再用系统浏览器打开。手机不便打开 HTML 时可直接使用 `PCB-AI.txt`。
2. 在你选择的对话工具里粘贴。也可将 `PCB-AI.txt` 当作附件或复制里面的内容，然后写“请按这份手册审查我的电源方案”。若工具能保存自定义指令，可将常用的指令保存在自己的工作区。
3. 另发已脱敏的题目、参数、图纸或表格。聊天工具看不到图片时，提供逐针表、关键数值和网络连接文字。不要只发 GitHub 链接并假定对方能读取，也无需向聊天助手发送程序 ZIP。
4. 有 `SKILL.md` 导入功能的工具，可按它的规则导入 `pcb-assistant` 文件夹。请保留同目录的 `PCB-AI.txt` 与 `references/checks.txt`。只做聊天任务不必导入。

### 用一道题检查是否读到了手册

```text
用 T03 和 T09 复核。输入为 5 V、限流 1 A。降压到 3.3 V 供 1 A，效率 88%，5 V 母线同时另供 0.4 A。线束两端 1 脚都是 5 V、4 脚都是地，实测 A1 接 B4、A4 接 B1。单板 DRC 已通过。10 针等距排线的图纸首末针中心距 9 mm，商品页标 0.5 mm。能放行吗？
```

核对要点

- 按题给效率估算，5 V 侧需求为 3.3 × 1 ÷ (5 × 0.88) + 0.4 = 1.15 A。超出 0.15 A，启动余量仍要复核。
- 线序存在电源与地交叉。先停止上电，断电核实插合面与实脚，并复测线束。单板 DRC 没有覆盖这根线束。
- 图纸推算间距 9 ÷ (10 − 1) = 1.0 mm。商品文字与图纸冲突，需同一型号的可靠尺寸资料或实物确认。暂缓放行。
- 再试一次成本题。做 100 片，每片省 0.20 元，另收换料费 35 元，其他费用不变。应得整批多花 15 元。

## 选装的 API 客户端

仅在要写程序时使用。需要 Python 3.10+，不需要安装第三方包。解压后在包含 `pcb_chat.py` 和 `PCB-AI.txt` 的目录中运行。下面两条命令只核对本地文件和请求结构，无需登录或密钥。

```powershell
python pcb_chat.py --provider deepseek --model deepseek-flash --question "5 V 限流 1 A，5 V 负载 1.15 A，余量多少？" --dry-run
python pcb_chat.py --provider doubao --model doubao-seed-2-2-turbo-261215 --input example.txt --dry-run
```

对接方式按两家官方资料编写。模型示例可能变化，请使用自己账号当前已开通的标识。

| 服务 | 本机密钥环境变量 | 官方文档 |
| --- | --- | --- |
| DeepSeek | `DEEPSEEK_API_KEY` | [首次调用 API](https://api-docs.deepseek.com/zh-cn/) |
| 豆包 · 火山方舟北京区 | `ARK_API_KEY` | [兼容 OpenAI SDK](https://docs.volcengine.com/docs/ark/compatible-with-openai-sdk?lang=zh) · [鉴权](https://docs.volcengine.com/docs/ark/base-url-and-authentication?lang=zh) |

- 只在本机设置相应环境变量。不要把密钥写进提问、截图、ZIP 或公开仓库。
- 仅当你确认可将**整份指引和问题全文**发给所选服务并接受可能产生的费用时，将 `--dry-run` 改为 `--send`。脚本发出单次 HTTPS 请求，不自动重试。聊天账号与 API 权限应分别确认。
- `--question` 和 `--input` 二选一。问题和资料可合并为脱敏的 UTF-8 文本文件。可用 `--guide` 指定另一份可信文本指引。程序只做单轮文本问答，未集成图片、账号同步或 EDA 控制。
- 在工具包目录运行 `python -B -m unittest -v test_pcb_chat` 复测本地模拟接口。建议每次更新模型或更换平台后再用上面的例题核对回复。

## 已验证范围

本版检查了 22 张卡、6 个专题、技能格式和引用文件。浏览器测试覆盖 8 个任务、输入保留、清空、复制和 375 像素宽度的页面。独立文本试用识别出了自测题中的电源、线束和尺寸冲突。接口测试采用模拟响应，两家请求均用随包手册在本机演练。没有使用真实服务商账户、付费模型或客户图纸，也没有在豆包和 DeepSeek 内实际验证回复。

专题资料改编自 [Annmlo 原项目](https://github.com/Annmlo/SchematicPCBlayoutSkill/tree/430db28a35f6341eb5afcaaf20cc06bf4e167a50)，保留署名、来源和原始许可。整理了标题、链接及聊天场景说明，并添加中文卡片和客户端。此为独立适配版，免费提供，请勿转售原资料或其适配副本。
