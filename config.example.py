# -*- coding: utf-8 -*-
"""
配置文件模板
============
复制本文件为 config.py，按实际情况填写以下内容。
config.py 已被 .gitignore 忽略，不会提交到仓库。
"""

# ---------- MySQL 数据库配置 ----------
DB_CONFIG = {
    'host': 'your-mysql-host',         # 数据库地址，如 localhost
    'port': 3306,                       # 端口号
    'user': 'your-username',            # 数据库用户名
    'password': 'your-password',        # 数据库密码
    'database': 'spacelab',             # 数据库名
    'charset': 'utf8'                   # 字符集
}

# ---------- 企业微信机器人 Webhook ----------
# 在企业微信群中添加群机器人后，复制此处 Webhook 地址
WECHAT_WEBHOOK = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY"

# ---------- 餐厅名称（显示在简报标题） ----------
RESTAURANT_NAME = "你的项目"
