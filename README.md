# qinglong-scripts

青龙面板自用脚本。

## quark_signin.py：夸克网盘每日签到领空间

- 默认每天 08:30（北京时间）运行，签到后通过青龙的通知渠道发送结果。
- 只依赖 Python 标准库。

### 青龙订阅

订阅管理 → 新建订阅：

- 链接：`https://github.com/dgcjj/qinglong-scripts.git`
- 分支：`main`
- 白名单：`quark_signin`
- 定时更新：`0 6 * * *`

### 环境变量 `QUARK_COOKIE`

每个账号一行（或用 `&&` 分隔），任选一种写法：

```
user=我的夸克; url=https://drive-m.quark.cn/1/clouddrive/capacity/growth/info?...完整URL...
user=我的夸克; kps=xxx; sign=xxx; vcode=xxx
```

凭证要从**手机夸克 App** 抓包获得（网页版 Cookie 已经不能签到）。凭证会过期，通知提示失效时重新抓一次。

### 用 Reqable 抓包（iPhone 实测可用）

1. App Store 安装 **Reqable**，按 App 内提示安装并信任它的 CA 证书（设置 → 通用 → 关于本机 → 证书信任设置，打开 Reqable 证书的开关）。
2. 在 Reqable 里开始抓包（允许添加 VPN）。
3. 打开夸克 App，进入「签到领空间」页面，停几秒。
4. 回 Reqable，搜索 `growth`，找 `drive-m.quark.cn/1/clouddrive/act/growth/reward`（或 `capacity/growth/info`）请求，复制完整 URL。
5. 原样粘贴到 `QUARK_COOKIE` 的 `url=` 后面，不要改动里面的 `+`、`=`、`%xx`。

注：Stream 试过没成功（证书装不上），直接用 Reqable。
