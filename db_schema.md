# 数据库结构要求文档

## 概述
本项目需要访问餐饮系统的三个核心表：订单表、支付记录表、订单菜品明细表。通过修改 `db_schema_config.py` 中的映射，可适配不同表名和字段名。

## 表结构要求

### 1. 订单表（t_order）
| 字段名（示例） | 类型 | 说明 | 必填 |
|----------------|------|------|------|
| ORDER_ID       | 字符串/数字 | 订单唯一标识 | 是 |
| ORDER_DATE     | 字符串/日期 | 下单时间，格式 `%Y/%m/%d`（可配置） | 是 |
| FIANL_PRICE    | 小数 | 最终实收金额 | 是 |
| STATE          | 字符串/数字 | 订单状态字段 | 是 |
| PERSON_NUMBER  | 整数 | 用餐人数，NULL 表示储值订单 | 否 |
| TABLE_NUMBER   | 字符串 | 桌号，NULL 表示储值订单 | 否 |

**状态值**：`STATE = '2'` 表示“已支付”（可配置）

**储值订单判定**：`PERSON_NUMBER IS NULL AND TABLE_NUMBER IS NULL`

### 2. 支付记录表（t_payment）
| 字段名（示例） | 类型 | 说明 | 必填 |
|----------------|------|------|------|
| order_id       | 字符串/数字 | 关联的订单 ID | 是 |
| amount         | 小数 | 支付金额 | 是 |
| way            | 字符串/数字 | 支付方式编码 | 是 |
| type           | 字符串/数字 | 支付类型（收入/退款） | 是 |
| pay_time       | 字符串/日期 | 支付时间 | 是 |

**类型值**：`type = '-1'` 表示“实际收入”（可配置）

### 3. 订单菜品明细表（t_order_food）
| 字段名（示例） | 类型 | 说明 | 必填 |
|----------------|------|------|------|
| food_name_cn   | 字符串 | 菜品名称 | 是 |
| NUMBER         | 整数 | 下单数量 | 是 |
| TOTAL_PRICE    | 小数 | 该菜品总金额 | 是 |
| is_payed       | 字符串/数字 | 是否已支付 | 是 |
| pay_time       | 字符串/日期 | 支付时间 | 是 |

**支付状态**：`is_payed = '1'` 表示“已支付”（可配置）

## 指标计算逻辑

### 营业额
```sql
SELECT SUM(FIANL_PRICE) FROM t_order
WHERE ORDER_DATE >= '日期' AND STATE = '2'
```

### 订单量
```sql
SELECT COUNT(*) FROM t_order
WHERE ORDER_DATE >= '日期' AND STATE = '2'
```

### 客单价
`营业额 ÷ 订单量`

### 储值订单
```sql
SELECT COUNT(*), SUM(FIANL_PRICE) FROM t_order
WHERE ORDER_DATE >= '日期' AND STATE = '2'
  AND PERSON_NUMBER IS NULL AND TABLE_NUMBER IS NULL
```

### 人均消费
```sql
-- 1. 非储值营收 = 总营业额 - 储值营收
-- 2. 总用餐人数 = SUM(PERSON_NUMBER) WHERE PERSON_NUMBER IS NOT NULL
-- 3. 人均 = 非储值营收 ÷ 总用餐人数
```

### 支付方式分布
```sql
SELECT way, COUNT(*), SUM(amount) FROM t_payment
WHERE type = '-1' AND pay_time >= '日期'
GROUP BY way ORDER BY SUM(amount) DESC
```

### 热销菜品 TOP10
```sql
SELECT food_name_cn, SUM(NUMBER), SUM(TOTAL_PRICE) FROM t_order_food
WHERE pay_time >= '日期' AND is_payed = '1' AND TOTAL_PRICE > 0
GROUP BY food_name_cn ORDER BY SUM(NUMBER) DESC LIMIT 10
```

## 适配步骤

1. **检查数据库表结构**：确认你的系统有上述三个表，字段含义一致
2. **修改 `db_schema_config.py`**：
   - 更新 `DB_TABLES` 中的表名
   - 更新 `DB_FIELDS` 中的字段名和常量值
   - 更新 `PAY_WAY_MAP` 支付渠道映射
3. **测试运行**：`python daily_report.py`，观察日志和输出

## 常见问题

### 日期格式不同
修改 `DB_DATE_FORMAT`，如 `%Y-%m-%d`、`%Y%m%d`

### 字段名不同
在 `DB_FIELDS` 中更新对应字段名

### 状态值不同
修改 `state_paid`、`type_real`、`is_paid_yes` 等常量值

### 缺少某些字段
如果缺少储值判定字段，可修改 `get_core_metrics` 中的逻辑，或通过其他方式识别储值订单

## 扩展建议

如需增加更多指标（如翻台率、会员新增等），可：
1. 在 `db_schema_config.py` 中添加新字段映射
2. 在 `daily_report.py` 中添加对应的查询函数
3. 更新简报生成函数 `generate_markdown_report`
