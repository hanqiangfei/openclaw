# 百度网盘自动签到

- Cookie 文件：`/root/.openclaw/secrets/baiduwp-cookie.txt`，权限建议 `600`
- 日志：`/root/.openclaw/logs/baiduwp-checkin.log`
- 手动测试：
  ```bash
  python3 /root/.openclaw/workspace/baiduwp-checkin/baiduwp_checkin.py --dry-run
  python3 /root/.openclaw/workspace/baiduwp-checkin/baiduwp_checkin.py
  ```
- cron 建议：每天 UTC 00:20 左右运行，并随机延迟最多 30 分钟：
  ```cron
  20 0 * * * /usr/bin/python3 /root/.openclaw/workspace/baiduwp-checkin/baiduwp_checkin.py --random-delay 1800 >> /root/.openclaw/logs/baiduwp-checkin.cron.log 2>&1
  ```

## 获取 Cookie
浏览器打开 https://pan.baidu.com 并登录 → F12 → Network/网络 → 刷新 → 点任意 pan.baidu.com 请求 → Request Headers → 复制完整 Cookie。
