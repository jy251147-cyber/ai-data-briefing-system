# -*- coding: utf-8 -*-
"""
餐饮经营日报 · 自动推送脚本
==============================
功能：每日从 MySQL 拉取经营数据，生成 Markdown 简报并推送到企业微信群机器人。
适配你自己的数据库：修改 db_schema_config.py 中的表名和字段映射即可。

部署方式：Windows 任务计划程序 / Linux cron，每日 10:00 执行。

前置步骤：
  1. pip install -r requirements.txt
  2. 复制 config.example.py 为 config.py，填写数据库/Webhook 信息
  3. 按你的数据库结构修改 db_schema_config.py 中的映射
  4. 执行 python daily_report.py 测试
"""

import pymysql
import requests
import json
import logging
import os
from datetime import datetime, timedelta

# ---------- 加载配置 ----------
try:
    from config import DB_CONFIG, WECHAT_WEBHOOK, RESTAURANT_NAME
except ImportError:
    print("错误: 未找到 config.py，请复制 config.example.py 并填写。")
    raise

from db_schema_config import DB_TABLES, DB_FIELDS, DB_DATE_FORMAT, PAY_WAY_MAP

# ---------- 表名简写 ----------
T_ORDER = DB_TABLES['order']
T_PAY   = DB_TABLES['payment']
T_FOOD  = DB_TABLES['order_food']

# ---------- 订单表字段 ----------
F_ORDER_ID      = DB_FIELDS['order']['order_id']
F_ORDER_DATE    = DB_FIELDS['order']['order_date']
F_PRICE         = DB_FIELDS['order']['final_price']
F_STATE         = DB_FIELDS['order']['state']
F_STATE_PAID    = DB_FIELDS['order']['state_paid']
F_PERSON        = DB_FIELDS['order']['person_number']
F_TABLE         = DB_FIELDS['order']['table_number']

# ---------- 支付表字段 ----------
F_PAY_ORDER = DB_FIELDS['payment']['order_id']
F_PAY_AMT   = DB_FIELDS['payment']['amount']
F_PAY_WAY   = DB_FIELDS['payment']['way']
F_PAY_TYPE  = DB_FIELDS['payment']['type']
F_PAY_REAL  = DB_FIELDS['payment']['type_real']
F_PAY_TIME  = DB_FIELDS['payment']['pay_time']

# ---------- 菜品表字段 ----------
F_FOOD_NAME   = DB_FIELDS['order_food']['food_name']
F_FOOD_QTY    = DB_FIELDS['order_food']['quantity']
F_FOOD_PRICE  = DB_FIELDS['order_food']['total_price']
F_FOOD_PAID   = DB_FIELDS['order_food']['is_paid']
F_FOOD_PAID_Y = DB_FIELDS['order_food']['is_paid_yes']
F_FOOD_TIME   = DB_FIELDS['order_food']['pay_time']


def setup_logger():
    logger = logging.getLogger('daily_report')
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler('daily_report.log', encoding='utf-8')
    ch = logging.StreamHandler()
    fmt = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    fh.setFormatter(fmt)
    ch.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger


def get_date_range():
    today = datetime.now()
    report_date = today - timedelta(days=1)
    base_date = today - timedelta(days=2)

    def fmt_db(dt):
        return dt.strftime(DB_DATE_FORMAT)

    return {
        'report_date': report_date,
        'report_date_str': fmt_db(report_date),
        'base_date': base_date,
        'base_date_str': fmt_db(base_date),
    }


def connect_db():
    return pymysql.connect(**DB_CONFIG)


def _date_filter(date_str, field=F_ORDER_DATE):
    """生成日期范围过滤条件"""
    return f"{field} >= '{date_str}' AND {field} < '{date_str} 23:59:59'"


def get_core_metrics(cursor, date_str):
    """核心指标：营业额、订单量、客单价、人均、储值"""
    flt = _date_filter(date_str)

    # 营业额 / 订单量 / 客单价
    cursor.execute(f"""
        SELECT COUNT(*), SUM({F_PRICE}), AVG({F_PRICE})
        FROM {T_ORDER}
        WHERE {flt} AND {F_STATE}={F_STATE_PAID}
    """)
    row = cursor.fetchone()
    order_count = row[0] or 0
    revenue = float(row[1] or 0)
    avg_price = float(row[2] or 0)

    # 储值订单：人数和桌号均为 NULL
    cursor.execute(f"""
        SELECT COUNT(*), SUM({F_PRICE})
        FROM {T_ORDER}
        WHERE {flt} AND {F_STATE}={F_STATE_PAID}
        AND {F_PERSON} IS NULL AND {F_TABLE} IS NULL
    """)
    deposit_row = cursor.fetchone()
    deposit_count = deposit_row[0] or 0
    deposit_amount = float(deposit_row[1] or 0)
    deposit_pct = round((deposit_amount / revenue * 100), 1) if revenue > 0 else 0.0

    # 非储值营收
    non_deposit = revenue - deposit_amount

    # 人均 = 非储值营收 / 用餐人数（仅记入人数非空的订单）
    cursor.execute(f"""
        SELECT SUM({F_PERSON}) FROM {T_ORDER}
        WHERE {flt} AND {F_STATE}={F_STATE_PAID}
        AND {F_PERSON} IS NOT NULL
    """)
    total_person = float(cursor.fetchone()[0] or 0)
    avg_person = round(non_deposit / total_person, 2) if total_person > 0 else 0.0

    return {
        'order_count': order_count, 'revenue': revenue,
        'avg_price': avg_price, 'avg_person': avg_person,
        'deposit_count': deposit_count, 'deposit_amount': deposit_amount,
        'deposit_percent': deposit_pct
    }


def get_payment_distribution(cursor, date_str):
    """支付方式分布"""
    flt = _date_filter(date_str, field=F_PAY_TIME)
    cursor.execute(f"""
        SELECT {F_PAY_WAY}, COUNT(*), SUM({F_PAY_AMT})
        FROM {T_PAY}
        WHERE {F_PAY_TYPE}={F_PAY_REAL} AND {flt}
        GROUP BY {F_PAY_WAY} ORDER BY SUM({F_PAY_AMT}) DESC
    """)
    distribution = []
    total = 0.0
    for way, cnt, amt in cursor.fetchall():
        if way is None:
            continue
        amt = round(float(amt or 0), 2)
        total += amt
        distribution.append({
            'way': str(way),
            'name': PAY_WAY_MAP.get(str(way), f'未知({way})'),
            'count': cnt, 'amount': amt
        })
    for item in distribution:
        item['percentage'] = round((item['amount'] / total * 100), 1) if total > 0 else 0.0
    return distribution


def get_top_dishes(cursor, date_str, limit=10):
    """热销菜品 TOP N"""
    flt = _date_filter(date_str, field=F_FOOD_TIME)
    cursor.execute(f"""
        SELECT {F_FOOD_NAME}, SUM({F_FOOD_QTY}), SUM({F_FOOD_PRICE})
        FROM {T_FOOD}
        WHERE {flt} AND {F_FOOD_PAID}={F_FOOD_PAID_Y} AND {F_FOOD_PRICE} > 0
        GROUP BY {F_FOOD_NAME} ORDER BY SUM({F_FOOD_QTY}) DESC LIMIT {limit}
    """)
    dishes = []
    for name, sales, amt in cursor.fetchall():
        if name and sales:
            dishes.append({
                'name': name, 'sales': int(sales),
                'amount': float(amt or 0)
            })
    return dishes


def format_currency(num):
    if isinstance(num, (int, float)):
        if num >= 10000:
            return f'¥{round(num/10000, 1)}万'
        elif num >= 1000:
            return f'¥{round(num/1000, 1)}千'
        return f'¥{round(num)}'
    return f'¥{num}'


def generate_markdown_report(data):
    tm = data['today_metrics']
    ym = data['yesterday_metrics']
    report_date = data['date_info']['report_date']
    wd = ['一','二','三','四','五','六','日'][report_date.weekday()]

    def growth(tv, yv):
        if yv and yv != 0:
            g = (tv - yv) / yv * 100
            if g > 0:
                return f'<font color="info">↑{abs(round(g, 1))}%</font>'
            elif g < 0:
                return f'<font color="warning">↓{abs(round(g, 1))}%</font>'
            return '持平'
        return '-'

    def hl(v):
        return f'**{v}**'

    md = f"""## {RESTAURANT_NAME} · 经营日报
> {report_date.strftime('%Y-%m-%d')}（星期{wd}） | 汇总简报

### 核心指标
| 指标 | 数值 | 环比 |
|------|------|------|
| 营业额 | {hl(format_currency(tm['revenue']))} | {growth(tm['revenue'], ym.get('revenue',0))} |
| 订单量 | {hl(f'{tm["order_count"]} 笔')} | {growth(tm['order_count'], ym.get('order_count',0))} |
| 客单价 | {hl(f'¥{tm["avg_price"]:.0f}')} | {growth(tm['avg_price'], ym.get('avg_price',0))} |
| 人均 | {hl(f'¥{tm["avg_person"]:.0f}')} | {growth(tm['avg_person'], ym.get('avg_person',0))} |
| 储值笔数 | {hl(f'{tm["deposit_count"]} 笔')} | {growth(tm['deposit_count'], ym.get('deposit_count',0))} |
| 储值占比 | {hl(f'{tm["deposit_percent"]}%')} | {growth(tm['deposit_percent'], ym.get('deposit_percent',0))} |

### 支付方式
| 方式 | 金额 | 占比 |
|------|------|------|
"""
    pay = data['payment_distribution']
    for p in pay[:5]:
        md += f"| {p['name']} | {format_currency(p['amount'])} | {p['percentage']}% |\n"
    rest = pay[5:]
    if rest:
        rc = len(rest)
        ra = round(sum(i['amount'] for i in rest), 2)
        rp = round(sum(i['percentage'] for i in rest), 1)
        md += f"| 其他{rc}种 | {format_currency(ra)} | {rp}% |\n"

    md += """
### 热销菜品 TOP10
| 排名 | 菜品 | 销量 | 销售额 |
|------|------|------|--------|
"""
    for i, d in enumerate(data['top_dishes'][:10], 1):
        md += f"| {i} | {d['name']} | {d['sales']}份 | {format_currency(d['amount'])} |\n"
    md += f"\n> 生成时间：{datetime.now().strftime('%H:%M')}"
    return md


def send_wechat_message(content):
    headers = {'Content-Type': 'application/json'}
    body = {"msgtype": "markdown", "markdown": {"content": content}}
    try:
        r = requests.post(WECHAT_WEBHOOK, headers=headers,
                          data=json.dumps(body), timeout=30)
        res = r.json()
        return (res.get('errcode') == 0,
                "OK" if res.get('errcode') == 0
                else f"发送失败: {res.get('errmsg', '未知')}")
    except Exception as e:
        return False, f"请求异常: {e}"


def main():
    logger = setup_logger()
    logger.info("开始生成每日经营简报")
    try:
        dinfo = get_date_range()
        logger.info(f"报告日: {dinfo['report_date_str']}  基准日: {dinfo['base_date_str']}")
        conn = connect_db()
        cur = conn.cursor()

        today_m = get_core_metrics(cur, dinfo['report_date_str'])
        yest_m  = get_core_metrics(cur, dinfo['base_date_str'])
        pay_dist = get_payment_distribution(cur, dinfo['report_date_str'])
        dishes   = get_top_dishes(cur, dinfo['report_date_str'])

        cur.close()
        conn.close()

        data = {
            'date_info': dinfo,
            'today_metrics': today_m,
            'yesterday_metrics': yest_m,
            'payment_distribution': pay_dist,
            'top_dishes': dishes
        }

        md = generate_markdown_report(data)

        out_dir = os.path.dirname(os.path.abspath(__file__))
        backup = os.path.join(out_dir,
            f"daily_report_{dinfo['report_date_str'].replace('/','')}.md")
        with open(backup, 'w', encoding='utf-8') as f:
            f.write(md)

        ok, msg = send_wechat_message(md)
        if ok:
            logger.info("简报发送成功")
            print("OK - 简报已推送")
        else:
            logger.error(msg)
            print(f"FAIL - {msg}")
    except Exception as e:
        logger.error(str(e), exc_info=True)
        raise


if __name__ == "__main__":
    main()
