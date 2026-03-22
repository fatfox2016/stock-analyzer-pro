#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
盘中资金热点分析报告 - 临时脚本
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import akshare as ak
from datetime import datetime

print('=' * 60)
print('盘中资金热点分析报告')
print('=' * 60)
print(f'报告时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
print('=' * 60)

# 1. 获取大盘指数
print('\n## 📈 市场概况')
try:
    index_df = ak.stock_zh_index_spot()
    main_indices = index_df[index_df['代码'].isin(['000001', '399001', '399006', '000016', '000300', '000688'])]
    print('\n主要指数表现:')
    for _, row in main_indices.iterrows():
        print(f'  • {row["名称"]} ({row["代码"]}): {row["最新价"]} ({row["涨跌幅"]}%)')
except Exception as e:
    print(f'获取指数数据失败: {e}')

# 2. 获取板块资金流向
print('\n## 🔥 热点板块分析')
try:
    # 获取行业板块资金流
    sector_flow = ak.stock_sector_fund_flow_rank(indicator='今日')
    print('\n行业板块资金流向（前10）:')
    for i, row in sector_flow.head(10).iterrows():
        print(f'  {i+1}. {row["名称"]}: 主力净流入 {row.get("主力净流入-净额", "N/A")}亿')
except Exception as e:
    print(f'获取板块资金流向失败: {e}')

# 3. 获取个股资金流向
print('\n## 💰 龙头股表现')
try:
    # 获取个股资金流
    stock_flow = ak.stock_individual_fund_flow_rank(indicator='今日')
    print('\n个股资金流向（前10）:')
    for i, row in stock_flow.head(10).iterrows():
        print(f'  {i+1}. {row["名称"]} ({row["代码"]}): 主力净流入 {row.get("主力净流入-净额", "N/A")}')
except Exception as e:
    print(f'获取个股资金流向失败: {e}')

# 4. 获取涨停股
print('\n## 📊 涨停股分析')
try:
    limit_up = ak.stock_zt_pool_em(date=datetime.now().strftime('%Y%m%d'))
    if not limit_up.empty:
        print(f'\n今日涨停股数量: {len(limit_up)}')
        print('\n涨停股（前10）:')
        for i, row in limit_up.head(10).iterrows():
            print(f'  {i+1}. {row["代码"]} {row["名称"]}: {row.get("涨停统计", "N/A")}')
    else:
        print('今日无涨停股数据')
except Exception as e:
    print(f'获取涨停股失败: {e}')

print('\n' + '=' * 60)
print('报告生成完成')
print('=' * 60)
