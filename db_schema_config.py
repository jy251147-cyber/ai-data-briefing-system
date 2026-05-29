# -*- coding: utf-8 -*-
"""
数据库表结构配置
==================
按你的实际数据库修改以下映射，即可适配自有系统。
详细字段含义参见 db_schema.md。
"""

# ---------- 表名映射 ----------
DB_TABLES = {
    'order': 't_order',           # 订单表
    'payment': 't_payment',       # 支付记录表
    'order_food': 't_order_food', # 订单菜品明细表
}

# ---------- 字段映射 ----------
DB_FIELDS = {
    # 订单表字段
    'order': {
        'order_id':      'ORDER_ID',        # 订单 ID
        'order_date':    'ORDER_DATE',       # 下单时间（字符串格式 Y/m/d）
        'final_price':   'FIANL_PRICE',      # 最终实收金额
        'state':         'STATE',            # 订单状态字段
        'state_paid':    "'2'",              # 已支付状态值
        'person_number': 'PERSON_NUMBER',    # 用餐人数
        'table_number':  'TABLE_NUMBER',     # 桌号
    },
    # 支付记录表字段
    'payment': {
        'order_id':  'order_id',             # 关联订单 ID
        'amount':    'amount',               # 支付金额
        'way':       'way',                  # 支付方式编码
        'type':      'type',                 # 支付类型（收入/退款）
        'type_real': '-1',                   # 实际收入类型值
        'pay_time':  'pay_time',             # 支付时间
    },
    # 订单菜品明细表字段
    'order_food': {
        'food_name':     'food_name_cn',     # 菜品名称
        'quantity':      'NUMBER',           # 下单数量
        'total_price':   'TOTAL_PRICE',      # 该菜品总金额
        'is_paid':       'is_payed',         # 是否已支付
        'is_paid_yes':   "'1'",              # 已支付标记值
        'pay_time':      'pay_time',         # 支付时间
    },
}

# ---------- 日期格式（数据库中日期的存储格式） ----------
DB_DATE_FORMAT = '%Y/%m/%d'

# ---------- 支付方式对照表 ----------
# 支付渠道 way 字段值 → 显示名称，按你的系统配置
PAY_WAY_MAP = {
    '0': '现金', '1': '微信', '2': '支付宝', '3': '会员卡',
    '4': 'POS机', '5': '商场卡', '6': '市场活动', '7': '挂账',
    '8': '美团外卖', '9': '美团', '10': '免单', '11': '折扣',
    '12': '储值实收券', '13': '交通银行', '14': '招商银行',
    '15': '支付宝口碑', '16': '分销平台', '17': '代金券',
    '18': '联联周边游', '19': '千千惠生活', '20': '享库存',
    '21': '旅划算', '22': '其他一', '23': '其他二',
    '24': '抖音', '25': '其他三', '26': '其他四'
}
