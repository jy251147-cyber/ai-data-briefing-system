# 企业微信经营日报推送项目

## 项目结构
```
企业微信推送消息项目/
├── daily_report.py          # 主脚本
├── config.example.py        # 配置文件模板
├── config.py               # 实际配置文件（需手动创建）
├── db_schema_config.py     # 数据库表结构映射配置
├── db_schema.md            # 数据库结构要求文档
├── requirements.txt        # Python 依赖
└── daily_report.log        # 运行日志（自动生成）
```

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置数据库连接
复制配置文件模板：
```bash
copy config.example.py config.py
```
编辑 `config.py`，填写：
- `DB_CONFIG`：MySQL 连接信息
- `WECHAT_WEBHOOK`：企业微信群机器人 Webhook URL
- `RESTAURANT_NAME`：餐厅名称（用于简报标题）

### 3. 适配你的数据库
编辑 `db_schema_config.py`，根据你的数据库表名和字段名修改：
- `DB_TABLES`：表名映射
- `DB_FIELDS`：字段名映射
- `PAY_WAY_MAP`：支付方式编码对照表

详细说明见 `db_schema.md`。

### 4. 测试运行
```bash
python daily_report.py
```
检查控制台输出和 `daily_report.log` 日志。

### 5. 设置定时任务
- **Windows**：使用任务计划程序，每天 10:00 执行
- **Linux/macOS**：使用 cron，例如 `0 10 * * * cd /path/to/project && python daily_report.py`

## 配置文件示例
```python
# config.py
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'your_user',
    'password': 'your_password',
    'database': 'your_database',
    'charset': 'utf8mb4'
}

# 企业微信群机器人 Webhook URL
WECHAT_WEBHOOK = 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=your_key'

# 餐厅名称
RESTAURANT_NAME = '你的餐厅'
```

## 功能特性
- ✅ 每日自动生成经营简报（营业额、订单量、客单价、人均、储值、支付分布、热销菜品）
- ✅ 环比昨日数据，自动计算增长率
- ✅ 支持储值订单识别与统计
- ✅ 企业微信 Markdown 格式推送
- ✅ 本地备份每日简报文件
- ✅ 完整日志记录
- ✅ 可配置数据库结构，适配不同系统

## 自定义扩展
如需增加更多指标，可：
1. 在 `db_schema_config.py` 中添加新字段映射
2. 在 `daily_report.py` 中添加对应的查询函数
3. 更新 `generate_markdown_report` 函数

## 故障排查
1. **数据库连接失败**：检查 `config.py` 中的连接信息
2. **字段不存在**：检查 `db_schema_config.py` 中的字段映射
3. **Webhook 发送失败**：检查网络连接和 Webhook URL
4. **查看日志**：`daily_report.log` 包含详细错误信息

## 注意事项
- 确保数据库服务器允许远程连接（如适用）
- 企业微信机器人需开启并配置到相应群组
- 定时任务需设置正确的工作目录
- 生产环境建议使用虚拟环境
