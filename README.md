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

凭证要从**手机夸克 App** 抓包获得（网页版 Cookie 已经不能签到）：打开「签到领空间」页面，找任意一个 `drive-m.quark.cn` 请求，复制完整 URL，原样粘贴，不要改动里面的 `+`、`=`、`%xx`。凭证会过期，通知提示失效时重新抓一次。
