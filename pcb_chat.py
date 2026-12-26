"""PCB-AI 单轮文本客户端，Python 3.10+，默认仅在本机检查请求。"""
import argparse
from http.client import HTTPSConnection, HTTPException
import json
import os
from pathlib import Path
import re
import sys


# https://api-docs.deepseek.com/zh-cn/
# https://docs.volcengine.com/docs/ark/base-url-and-authentication?lang=zh
PROVIDERS = {
    "deepseek": ("api.deepseek.com", "/chat/completions", "DEEPSEEK_API_KEY"),
    "doubao": ("ark.cn-beijing.volces.com", "/api/v3/chat/completions", "ARK_API_KEY"),
}
GUIDE = Path(__file__).resolve().with_name("PCB-AI.txt")


class ClientError(Exception):
    """Only safe, locally generated diagnostics are displayed."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's usual error includes unrecognized arguments, possibly secrets.
        self.print_usage(sys.stderr)
        self.exit(2, "参数不正确。请用 --help 查看用法，密钥只能通过环境变量提供。\n")


def arguments(argv):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--provider", required=True, choices=PROVIDERS)
    parser.add_argument("--model", required=True, help="已开通的模型 ID 或方舟接入点 ID")
    parser.add_argument("--guide", type=Path, default=GUIDE, help="可信的 UTF-8 系统指引，默认同目录 PCB-AI.txt")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--question", help="单轮问题，注意命令行可能保留历史")
    source.add_argument("--input", type=Path, help="问题及脱敏资料所在的 UTF-8 文本文件")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="仅本地检查，不读取密钥，不调用 API（默认）")
    mode.add_argument("--send", action="store_true", help="将系统指引和问题全文发送到指定官方 API，可能产生费用")
    parser.add_argument("--timeout", type=int, default=120, help="网络操作超时秒数，默认 120")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,255}", args.model):
        raise ClientError("请检查模型 ID。")
    if not 1 <= args.timeout <= 3600:
        raise ClientError("超时须为 1 到 3600 秒。")
    return args


def read_text(path, label):
    try:
        if not path.is_file():
            raise ClientError(f"找不到{label}文件，请检查路径。")
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError, ValueError):
        raise ClientError(f"无法读取{label}，请使用 UTF-8 文本文件。") from None


def send(provider, payload, timeout):
    host, path, variable = PROVIDERS[provider]
    key = os.environ.get(variable, "").strip()
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise ClientError(f"请在本机设置有效的 {variable} 环境变量。")
    # A single HTTPS request. No redirects, third-party relays or automatic retries.
    conn = HTTPSConnection(host, timeout=timeout)
    try:
        conn.request("POST", path, payload, headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json; charset=utf-8",
        })
        response = conn.getresponse()
        if response.status != 200:
            advice = {
                400: "请检查模型和输入长度。",
                401: "请核对 API 密钥。",
                402: "请核对账户余额。",
                403: "请检查模型权限。",
                404: "请核对模型或接入点 ID。",
                429: "请检查配额或稍后再试。",
            }.get(response.status, "请核对服务状态。")
            raise ClientError(f"HTTP {response.status}。{advice}")
        raw = response.read(8 * 1024 * 1024 + 1)
        if len(raw) > 8 * 1024 * 1024:
            raise ClientError("响应超过 8 MiB，未输出。")
    finally:
        conn.close()
    try:
        choice = json.loads(raw.decode("utf-8"))["choices"][0]
        text = choice["message"]["content"]
        if not isinstance(text, str) or not text.strip():
            raise ValueError()
        if choice.get("finish_reason") == "length":
            print("提示：输出达到长度上限，答复不完整。", file=sys.stderr)
        return text.replace(key, "[已隐藏]")
    except (KeyError, IndexError, TypeError, ValueError, RecursionError):
        raise ClientError("未收到可显示的文本答复，请检查模型及接口兼容性。") from None


def main(argv=None):
    try:
        args = arguments(argv)
        guide = read_text(args.guide, "系统指引")
        question = read_text(args.input, "问题") if args.input else args.question
        if any(not x.strip() or "\x00" in x for x in (guide, question)):
            raise ClientError("指引和问题均须为非空文本。")
        payload = json.dumps({
            "model": args.model,
            "messages": [
                {"role": "system", "content": guide},
                {"role": "user", "content": question},
            ],
            "stream": False,
        }, ensure_ascii=False).encode("utf-8")
        if args.send:
            print(send(args.provider, payload, args.timeout))
        else:
            host, path, _ = PROVIDERS[args.provider]
            print(f"离线演练通过，未调用 API。目标 https://{host}{path}")
            print(f"系统指引 {len(guide)} 字符，问题 {len(question)} 字符，请求 {len(payload)} 字节。")
            print("确认可分享这两项全文后，使用 --send 替代 --dry-run。服务商可能计费。")
        return 0
    except ClientError as exc:
        print(exc, file=sys.stderr)
    except TimeoutError:
        print("请求超时，未自动重试。请先检查服务端用量。", file=sys.stderr)
    except (OSError, HTTPException, UnicodeError):
        print("网络或编码错误，未自动重试。请检查连接与 UTF-8 设置。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main())
