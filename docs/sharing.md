# 课程分享（实验功能）

使用 scripts/share.py 启动独立的公开工作台。不要将个人 desk.py 端口配置为隧道源站。当前仅支持已核对的数据结构课程及其来源名称。

1. 使用独立 Python 环境安装依赖，运行 python -m pip install -r requirements-share.txt。
2. 运行 python scripts/share.py "课程的 converted 目录" --domain 你的分享域名。默认仅监听 127.0.0.1:58119。
3. 将独立的 Cloudflare Tunnel 配置指向该地址，确认域名、隧道 ID 和末尾的 404 规则。使用独立配置文件启动，避免继承其他站点配置。
4. 使用 HTTPS 访问 /study。访客 Cookie 仅通过 HTTPS 发送。先停止隧道，再正常退出服务。

公开内容为 course.json 中的 Wiki 正文、知识关联和 AI 生成练习。发布者应先逐项审阅正文、引文及题目。原件、原卷、私人修订、宿主 Agent 和导入安装功能不开放。

服务器临时目录按访客隔离。分享者可读取其中的记录。闲置一天后定期清理，正常退出时清理，异常终止可能残留临时文件。服务器重启后无法恢复原会话。建议先小范围试用。
