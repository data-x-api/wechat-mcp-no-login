# 公众号 MCP，不用扫码：在 Claude Code、Cursor、Codex 里读公众号文章、阅读数和评论

**WeChat Official Accounts MCP server without login or QR code.** [English](#english)

让 AI 直接读微信公众号：按名字找公众号，列出它发过的文章，读全文，查阅读、点赞、分享数和精选评论，用搜一搜按关键词找文章。**不用扫码，不用公众号后台，不用微信读书账号，不用 Cookie**，所以不会登录过期，也不会碰到后台的 `200013` 频率限制。只读，不能发文章。

7 个工具，一次 $0.02，出错不收费。数据来自 [DataXAPI](https://dataxapi.com/zh/?ref=gh-wechat-mcp-no-login)，要一把它的 Key：[免费拿，注册送 $0.10 试用，够试 5 次，不用绑卡](https://dataxapi.com/zh/signin/?button=gh-wechat-mcp-no-login)。

## 一分钟接上

先装 [uv](https://docs.astral.sh/uv/)（自带 Python，不用另装）。把 `dx_...` 换成你的 Key。

**Claude Code**

```bash
claude mcp add wechat -s user -e DATAXAPI_API_KEY=dx_... -- uvx --from https://github.com/data-x-api/wechat-mcp-no-login/archive/refs/heads/main.tar.gz wechat-mcp-no-login
```

**Cursor**：`~/.cursor/mcp.json`。Claude Desktop、Cherry Studio、Windsurf、Trae 等也是这一段。

```json
{
  "mcpServers": {
    "wechat": {
      "command": "uvx",
      "args": ["--from", "https://github.com/data-x-api/wechat-mcp-no-login/archive/refs/heads/main.tar.gz", "wechat-mcp-no-login"],
      "env": { "DATAXAPI_API_KEY": "dx_..." }
    }
  }
}
```

**Codex**：`~/.codex/config.toml`

```toml
[mcp_servers.wechat]
command = "uvx"
args = ["--from", "https://github.com/data-x-api/wechat-mcp-no-login/archive/refs/heads/main.tar.gz", "wechat-mcp-no-login"]
env = { DATAXAPI_API_KEY = "dx_..." }
```

不想装 uv：下载 [server.py](server.py) 一个文件，把上面的 `uvx --from https://github.com/data-x-api/wechat-mcp-no-login/archive/refs/heads/main.tar.gz wechat-mcp-no-login` 换成 `python3 /完整路径/server.py`。只用 Python 标准库，3.9 以上。

接上以后直接用中文说：

```text
看看公众号“36氪”最新 6 篇文章的阅读和分享数，把分享最多的那篇读完，用三句话讲清楚。
```

## 有哪些工具

| 工具 | 做什么 | 每次 |
|---|---|---|
| `search_accounts` | 按名字或关键词找公众号：`gh_` 编号、微信号、简介、认证主体、原创文章数 | $0.02 |
| `list_articles` | 一个公众号发过的文章，从新到旧：标题、摘要、链接、发布时间、头条还是次条 | $0.02 |
| `read_article` | 一篇文章的全文 | $0.02 |
| `get_article_stats` | 一篇文章此刻的阅读、点赞、推荐、分享、收藏、评论数 | $0.02 |
| `get_article_comments` | 一篇文章的精选评论，一次一页 | $0.02 |
| `search_articles` | 用微信搜一搜按关键词找公众号文章 | $0.02 |
| `get_account` | 一个公众号的 IP 属地、原创文章数、关联的视频号 | $0.02 |

文章给 `mp.weixin.qq.com` 的链接。查阅读数要带 `__biz` 的长链接，`list_articles` 列出来的就是。

## 真跑一次

2026-12-25，在 Claude Code 里问“36氪”最新 6 篇的数据，它调了 9 次，一共 $0.18。答案里的表：

| 文章 | 发布时间 | 位置 | 阅读 | 分享 |
|---|---|---|---:|---:|
| 蛰伏5年，奔驰宝马们的反击战哑火了丨深氪 | 12-24 17:00 | 头条 | 43,385 | 1,065 |
| 算力阶级 | 12-24 21:27 | 头条 | 20,531 | 1,065 |
| 今年最火的小生意，两个月赚了上千万 | 12-24 21:27 | 次条 | 14,998 | 590 |
| 36氪「FRONTIER·2027未来生活前瞻企业100」招募启动 | 12-24 17:00 | 次条 | 1,412 | 43 |
| 对标星链四代路线，510所博士创业卫星电推进器，一年半获四轮融资丨36氪首发 | 12-24 21:27 | 第 3 条 | 699 | 17 |
| 人类首次：星舰实现「一塔双捕」，火箭完全复用时代正在到来 | 12-24 21:27 | 第 4 条 | 522 | 17 |

接着它读完了第一篇的全文，写成三条要点。

## 花多少，怎么封顶

- 每个工具的返回里有 `charged_usd`（这一次扣了多少）和 `spent_usd_since_start`（这次启动以来一共多少），AI 能直接告诉你。
- 在 `env` 里加 `"DATAXAPI_MAX_SPEND": "1"`，这次启动最多花 $1，到了就停，不会再调。
- 找一个号、列一页文章、读其中 5 篇的全文，是 7 次，$0.14。

## 常见问题

### Cursor、Claude Code 能直接读公众号文章吗？

单篇公开文章，AI 自带的网页读取有时能打开，常碰到的是“环境异常”的验证页。阅读数、评论、一个号发过哪些文章，网页上本来就没有。接上这个 MCP，把文章链接贴给它，或者只说公众号的名字就行。

### 扫码登录的公众号 MCP 隔几天就掉，怎么办？

要扫码的，用的是你自己公众号后台或微信读书的登录，过期就得重新扫，抓快了还会被限制。这个只认一把 Key，不过期，不碰你的任何账号。

### 能拿到阅读量和在看数吗？

能。`get_article_stats` 返回此刻的阅读、点赞、推荐（也就是“在看”）、分享、收藏、评论数。阅读超过 10 万的，微信页面上只显示“10万+”，这时返回 100001，意思是超过 10 万，不是准确数。

### 能搜全部公众号里提到某个词的文章吗？

`search_articles` 用的是微信搜一搜，按相关程度给，一次一页，可以往后翻。它不是全量数据库，翻不到每一篇。

### 想批量导出一个号的历史文章，或者订阅更新？

批量导出成 Markdown 和 CSV 用 [wechat-article-export](https://github.com/data-x-api/wechat-article-export)，变成 RSS 用 [wechat-rss](https://github.com/data-x-api/wechat-rss)，自己写代码用 [wechat-api](https://github.com/data-x-api/wechat-api)。

### 视频号、小红书也要查？

用 DataXAPI 的远程 MCP，一个地址全都有：`https://api.dataxapi.com/mcp`，[各个 AI 怎么填](https://dataxapi.com/zh/mcp/?ref=gh-wechat-mcp-no-login)。只查小红书的，用 [xiaohongshu-mcp-no-login](https://github.com/data-x-api/xiaohongshu-mcp-no-login)。

## 说明

- 非官方项目，和微信、腾讯没有关系。只读公开发布的文章，转载或商用请先取得原作者授权。不碰你的微信，也读不到聊天记录和朋友圈。
- 文件里只有调用接口的代码，Key 只发给 `api.dataxapi.com`。
- 问题和建议[提 issue](https://github.com/data-x-api/wechat-mcp-no-login/issues)，或写信到 support@dataxapi.com。MIT 许可证。

## English

A read-only MCP server for WeChat Official Accounts (公众号) that needs no WeChat login: no QR code, no admin account, no cookies. Seven tools let Claude Code, Cursor, Codex and other MCP clients find an account by name, list what it published, read an article in full, get its reads, likes and shares, read the featured comments, and search articles by keyword. $0.02 a call; errors are free.

```bash
claude mcp add wechat -s user -e DATAXAPI_API_KEY=dx_... -- uvx --from https://github.com/data-x-api/wechat-mcp-no-login/archive/refs/heads/main.tar.gz wechat-mcp-no-login
```

[Get a key](https://dataxapi.com/signin/?button=gh-wechat-mcp-no-login): $0.10 of free trial credit, 5 calls here, no card. Set `DATAXAPI_MAX_SPEND=1` to stop a session at $1. The JSON for Cursor and the TOML for Codex are above. It reads published articles only, not chats or Moments. Unofficial.
