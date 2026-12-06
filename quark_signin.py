# -*- coding: utf-8 -*-
"""
cron: 30 8 * * *
new Env('夸克网盘签到')

夸克网盘每日签到领空间（青龙面板脚本）。

环境变量 QUARK_COOKIE（也兼容 COOKIE_QUARK），每个账号一行，或用 && 分隔。
每个账号可以写成下面任意一种：
  user=我的夸克; url=<手机 App 抓到的 drive-m.quark.cn 完整请求 URL>
  user=我的夸克; kps=xxx; sign=xxx; vcode=xxx
  <直接贴完整 URL>
只用到 URL 里的 kps、sign、vcode 三个参数；URL 原样粘贴即可，不要改里面的 + = %xx。
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

INFO_URL = "https://drive-m.quark.cn/1/clouddrive/capacity/growth/info"
SIGN_URL = "https://drive-m.quark.cn/1/clouddrive/capacity/growth/sign"
REQUIRED = ("kps", "sign", "vcode")
UA = ("Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36")


class QuarkError(Exception):
    pass


def human(size):
    size = float(size or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size) < 1024 or unit == "TB":
            return f"{size:.0f} {unit}" if unit in ("B", "KB") else f"{size:.2f} {unit}"
        size /= 1024


def parse_account(raw, index):
    """从一段文本里取 user / kps / sign / vcode。

    不用 parse_qs：它会把 + 当成空格，而夸克的参数里可能有字面量 +。
    """
    acc = {"user": f"账号{index}"}
    m = re.search(r"(?:^|[;\s])user=([^;\n]+)", raw)
    if m:
        acc["user"] = m.group(1).strip()
    for key in REQUIRED:
        m = re.search(r"(?:^|[?&;\s])" + key + r"=([^&;\s]+)", raw)
        if m:
            acc[key] = urllib.parse.unquote(m.group(1))
    missing = [k for k in REQUIRED if not acc.get(k)]
    if missing:
        raise QuarkError(f"凭证缺少参数：{', '.join(missing)}")
    return acc


def load_accounts():
    raw = os.getenv("QUARK_COOKIE") or os.getenv("COOKIE_QUARK") or ""
    parts = [p.strip() for p in re.split(r"\r?\n|&&", raw) if p.strip()]
    return parts


def request(method, url, acc, body=None, retries=3):
    params = {"pr": "ucpro", "fr": "android", **{k: acc[k] for k in REQUIRED}}
    full = url + "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    data = json.dumps(body).encode() if body is not None else None
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(full, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                payload = json.loads(e.read().decode("utf-8"))
            except Exception:
                payload = None
            if not isinstance(payload, dict):
                last = f"HTTP {e.code}"
                time.sleep(2 * (attempt + 1))
                continue
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = f"网络错误：{e}"
            time.sleep(2 * (attempt + 1))
            continue
        if payload.get("status") == 200 and payload.get("code") == 0:
            return payload.get("data") or {}
        msg = payload.get("message") or payload.get("msg") or "未知错误"
        if payload.get("code") == 15000:
            msg += "（多半是凭证无效或已过期）"
        raise QuarkError(f"{msg}（code {payload.get('code')}）")
    raise QuarkError(last or "请求失败")


def run_account(raw, index):
    acc = parse_account(raw, index)
    name = acc["user"]
    info = request("GET", INFO_URL, acc)
    sign = info.get("cap_sign") or {}
    if sign.get("sign_daily"):
        today = f"今天已签过，领了 {human(sign.get('sign_daily_reward'))}"
    else:
        result = request("POST", SIGN_URL, acc, body={"sign_cyclic": True})
        today = f"签到成功，领了 {human(result.get('sign_daily_reward'))}"
        info = request("GET", INFO_URL, acc)
        sign = info.get("cap_sign") or {}
    level = "88VIP" if info.get("88VIP") else "普通用户"
    sign_total = (info.get("cap_composition") or {}).get("sign_reward")
    lines = [
        f"【{name}】{level}",
        f"  {today}",
        f"  连签进度：{sign.get('sign_progress', '?')}/{sign.get('sign_target', '?')}",
        f"  签到累计：{human(sign_total)}",
        f"  总容量：{human(info.get('total_capacity'))}",
    ]
    return "\n".join(lines)


def telegram(title, content):
    """notify.py 不可用时的后备：直接用 TG_BOT_TOKEN / TG_USER_ID 发 Telegram。"""
    token, chat = os.getenv("TG_BOT_TOKEN"), os.getenv("TG_USER_ID")
    if not (token and chat):
        print("（notify.py 不可用，也没配 TG_BOT_TOKEN/TG_USER_ID，跳过通知）")
        return
    host = os.getenv("TG_API_HOST") or "https://api.telegram.org"
    if not host.startswith("http"):
        host = "https://" + host
    data = urllib.parse.urlencode({"chat_id": chat, "text": f"{title}\n\n{content}"}).encode()
    try:
        urllib.request.urlopen(f"{host}/bot{token}/sendMessage", data=data, timeout=20).read()
        print("Telegram 通知已发送")
    except Exception as e:
        print(f"Telegram 通知失败：{e}")


def notify(title, content):
    print(f"{title}\n{content}")
    try:
        sys.path.append("/ql/data/scripts")
        from notify import send  # 青龙自带，依赖 requests
    except Exception as e:
        print(f"（青龙 notify.py 不可用：{e}，改用内置 Telegram）")
        telegram(title, content)
        return
    send(title, content)


def main():
    accounts = load_accounts()
    if not accounts:
        notify("夸克签到：未配置", "请在青龙「环境变量」里添加 QUARK_COOKIE。")
        sys.exit(1)
    blocks, failed = [], 0
    for i, raw in enumerate(accounts, 1):
        try:
            blocks.append(run_account(raw, i))
        except Exception as e:
            failed += 1
            blocks.append(
                f"【账号{i}】❌ {e}\n"
                "  如果提示登录/凭证失效：用 Reqable 重新抓包，更新 QUARK_COOKIE。\n"
                "  去 设置 -> 通用 -> 关于本机 -> 证书信任设置 里把 Reqable CA 的信任打开再进行抓取。"
            )
    title = "夸克签到" + ("：有失败 ❌" if failed else "：完成 ✅")
    notify(title, "\n\n".join(blocks))
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
