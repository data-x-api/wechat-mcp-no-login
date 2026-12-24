#!/usr/bin/env python3
"""公众号 MCP：让 AI 找公众号、列历史文章、读全文、查阅读数和评论。不用扫码，不用公众号后台，不用 Cookie。

这是一个标准输入输出（stdio）的 MCP 服务，由 Claude Code、Codex、Cursor 这类客户端启动。
Python 3.9+，只用标准库。Key 放在环境变量 DATAXAPI_API_KEY；DATAXAPI_MAX_SPEND 可以限制一次启动最多花多少美元。
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import uuid
from decimal import Decimal
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


class Stay(HTTPRedirectHandler):
    """不跟跳转：urllib 跳到别的域名也会带着 Key。"""

    def redirect_request(self, *_):
        return None


OPEN = build_opener(Stay).open

NAME = "wechat-mcp-no-login"
VERSION = "0.1.0"
SOURCE = f"gh-{NAME}"
SIGN_UP = f"https://dataxapi.com/zh/signin/?button={SOURCE}"
INSTRUCTIONS = "读微信公众号的公开文章，不需要扫码登录。按名字找到公众号的 gh_ 编号后，用编号列文章。每次工具调用按说明里的价格扣费，出错不收费；返回里的 charged_usd 是这一次实际扣的。只能读，不能发文章。"

URL = {"type": "string", "description": "公众号文章链接（mp.weixin.qq.com），长链接、/s/ 短链接或整段分享文字都行"}
LONG_URL = {"type": "string", "description": "公众号文章的长链接，带 __biz、mid、idx、sn；/s/ 短链接查不了，list_articles 返回的就是长链接"}
ACCOUNT = {"type": "string", "description": "公众号原始编号，gh_ 开头；用 search_accounts 按名字查到"}
QUERY = {"type": "string", "description": "搜索词"}
CURSOR = {"type": "string", "description": "翻页用：上一次返回的 next_cursor，原样传回，其他参数不变"}

# 工具名 → (接口, 说明, 参数, 必填)
TOOLS = {
    "search_accounts": ("wechat.accounts.search", "按名字或关键词找公众号，返回 gh_ 编号、微信号、简介、认证主体和原创文章数。每次 $0.02。", {"query": QUERY, "cursor": CURSOR}, ["query"]),
    "list_articles": (
        "wechat_mp.accounts.articles.list",
        "列出一个公众号发过的文章，从新到旧：标题、摘要、链接、发布时间、头条还是次条。每次一页，$0.02。",
        {"account": ACCOUNT, "cursor": CURSOR},
        ["account"],
    ),
    "read_article": ("wechat_mp.articles.get", "读一篇公众号文章的全文：标题、正文、发布时间、公众号名称。每次 $0.02。", {"url": URL}, ["url"]),
    "get_article_stats": ("wechat_mp.articles.metrics", "查一篇公众号文章此刻的阅读、点赞、推荐、分享、收藏、评论数。要带 __biz 的长链接，list_articles 给的就是。每次 $0.02。", {"url": LONG_URL}, ["url"]),
    "get_article_comments": ("wechat_mp.articles.comments.list", "读一篇公众号文章的精选评论，每次一页，$0.02。", {"url": URL, "cursor": CURSOR}, ["url"]),
    "search_articles": (
        "wechat.posts.search",
        "用微信搜一搜按关键词搜公众号文章，返回标题、摘要、公众号名称、发布时间和链接。每次 $0.02。",
        {
            "query": QUERY,
            "sort": {"type": "string", "enum": ["relevance", "latest", "popular"], "description": "按相关、按最新、按热度"},
            "published_within": {"type": "string", "enum": ["day", "week", "half_year"], "description": "只要最近一天、一周或半年内发布的"},
            "cursor": CURSOR,
        },
        ["query"],
    ),
    "get_account": ("wechat_mp.accounts.get", "查一个公众号的资料：名称、IP 属地、原创文章数、关联的视频号。每次 $0.02。", {"account": ACCOUNT}, ["account"]),
}


def params_of(name: str, arguments: dict) -> dict:
    """工具的参数换成接口的参数。"""
    params = dict(arguments)
    if "account" in params:
        account = str(params.pop("account")).strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]+", account):
            raise RuntimeError(f"account 要填 gh_ 开头的编号，先用 search_accounts 查“{account}”（没有调用，没有扣费）")
        params["id"] = account
    if name == "search_articles":
        params["type"] = "article"
    params["view"] = "standard" if name == "read_article" else "compact"
    return params


API = "https://api.dataxapi.com/v1/"
PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
LIMIT = os.environ.get("DATAXAPI_MAX_SPEND", "").strip()  # 可选：这次启动最多花多少美元
spent = Decimal(0)


def call_api(capability: str, params: dict) -> dict:
    """调一次接口。同一次调用重试时用同一个编号，不会扣两次。"""
    key = os.environ.get("DATAXAPI_API_KEY", "").strip()
    if not key:
        raise RuntimeError(f"缺 DATAXAPI_API_KEY。到这里注册领 Key，注册送 $0.10 试用，够试 5 次，不用绑卡：{SIGN_UP}")
    headers = {"Authorization": f"Bearer {key}", "X-Source": SOURCE, "User-Agent": SOURCE, "Idempotency-Key": str(uuid.uuid4())}
    if LIMIT:
        left = Decimal(LIMIT) - spent
        if left <= 0:
            raise RuntimeError(f"已经花了 ${spent}，到了 DATAXAPI_MAX_SPEND 设的 ${LIMIT}，没有再调。要继续就调高它并重启客户端")
        headers["X-Max-Price"] = str(left)
    request = Request(API + capability.replace(".", "/") + ("?" + urlencode(params) if params else ""), headers=headers)
    for last in (False, True):
        try:
            with OPEN(request, timeout=120) as response:
                return json.load(response)
        except HTTPError as error:
            try:
                answer = json.load(error)
            except (OSError, ValueError, HTTPException):
                answer = {}
            if not last and answer.get("retry", "yes" if error.code in (429, 500, 502, 503, 504) else "no") in ("yes", "once", "same_key"):
                time.sleep(min(int(answer.get("retry_after_seconds") or 3), 30))
                continue
            charged = Decimal(str(answer.get("amount") or 0)) if answer.get("charged") is True else Decimal(0)
            pay(charged)
            cap = f"；DATAXAPI_MAX_SPEND 设的是 ${LIMIT}，已经花了 ${spent}" if LIMIT else ""
            raise RuntimeError(f"{answer.get('message_zh') or answer.get('message') or f'HTTP {error.code}'}（这次扣了 ${charged}{cap}）") from error
        except (OSError, ValueError, HTTPException) as error:
            if last:
                raise RuntimeError(f"没收到完整回答：{error}。这一次扣没扣，在控制台的用量里看") from error
            time.sleep(3)
    raise AssertionError


def pay(amount: Decimal) -> None:
    global spent
    spent += amount


def call_tool(name: str, arguments: dict) -> dict:
    if name not in TOOLS:
        return {"content": [{"type": "text", "text": f"没有这个工具：{name}"}], "isError": True}
    capability, _, properties, required = TOOLS[name]
    missing = [each for each in required if not arguments.get(each)]
    if missing:
        return {"content": [{"type": "text", "text": f"缺参数：{'、'.join(missing)}（没有调用，没有扣费）"}], "isError": True}
    try:
        answer = call_api(capability, params_of(name, {k: v for k, v in arguments.items() if k in properties and v not in (None, "")}))
    except RuntimeError as error:
        return {"content": [{"type": "text", "text": str(error)}], "isError": True}
    amount = Decimal(str(((answer.get("meta") or {}).get("billing") or {}).get("amount") or 0))
    pay(amount)
    result = {"data": answer.get("data"), "next_cursor": (answer.get("page") or {}).get("next_cursor"), "charged_usd": str(amount), "spent_usd_since_start": str(spent)}
    return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}


def handle(message: dict) -> dict | None:
    if not isinstance(message, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "一行一条 JSON-RPC 消息"}}
    method, rid = message.get("method"), message.get("id")
    if rid is None:
        return None  # 通知，不用回
    params = message.get("params") or {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        result = {
            "protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": NAME, "version": VERSION},
            "instructions": INSTRUCTIONS,
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {
            "tools": [
                {"name": name, "description": doc, "inputSchema": {"type": "object", "properties": props, "required": need}, "annotations": {"readOnlyHint": True}}
                for name, (_, doc, props, need) in TOOLS.items()
            ]
        }
    elif method == "tools/call":
        result = call_tool(params.get("name"), params.get("arguments") or {})
    else:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"不支持：{method}"}}
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def main() -> None:
    if LIMIT:
        try:
            assert Decimal(LIMIT) > 0 and Decimal(LIMIT).is_finite()
        except (AssertionError, ArithmeticError):
            sys.exit("DATAXAPI_MAX_SPEND 要写成大于 0 的数，比如 1 或 0.5（美元）")
    if "--version" in sys.argv[1:]:
        return print(f"{NAME} {VERSION}")
    if "--tools" in sys.argv[1:]:  # 不用 Key，看有哪些工具
        return print("\n".join(f"{name}：{doc}" for name, (_, doc, _, _) in TOOLS.items()))
    if sys.stdin.isatty():
        print(f"{NAME} 是给 AI 客户端启动的 MCP 服务，不用自己运行。接法见 https://github.com/data-x-api/{NAME}", file=sys.stderr)
    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        try:
            reply = handle(json.loads(line))
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "不是合法的 JSON"}}
        if reply is not None:
            sys.stdout.buffer.write(json.dumps(reply, ensure_ascii=False).encode("utf-8") + b"\n")
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
