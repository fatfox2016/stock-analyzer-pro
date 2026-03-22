#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
盘中资金热点分析报告 - 完整版
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import akshare as ak
import requests
from datetime import datetime
import json

def get_eastmoney_data():
    """从东方财富获取数据"""
    try:
        # 大盘指数
        url = "http://push2.eastmoney.com/api/qt/ulist.np/get"
        params = {
            "fltt": 2,
            "secids": "1.000001,0.399001,0.399006,1.000300,1.000016,1.000688",
            "fields": "f12,f14,f2,f3,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87"
        }
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        
        indices = []
        if data and "data" in data and "diff" in data["data"]:
            for item in data["data"]["diff"]:
                indices.append({
                    "code": item.get("f12", ""),
                    "name": item.get("f14", ""),
                    "price": item.get("f2", 0),
                    "change_pct": item.get("f3", 0)
                })
        return indices
    except Exception as e:
        print(f"获取东方财富指数数据失败: {e}")
        return []

def get_sector_fund_flow():
    """获取板块资金流向"""
    try:
        url = "http://push2.eastmoney.com/api/qt/clist/get"
        params = {
            "pn": 1,
            "pz": 20,
            "po": 1,
            "np": 1,
            "fltt": 2,
            "invt": 2,
            "fid": "f184",
            "fs": "m:90+t:2",
            "fields": "f12,f14,f2,f3,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87"
        }
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        
        sectors = []
        if data and "data" in data and "diff" in data["data"]:
            for item in data["data"]["diff"]:
                sectors.append({
                    "code": item.get("f12", ""),
                    "name": item.get("f14", ""),
                    "change_pct": item.get("f3", 0),
                    "main_inflow": item.get("f62", 0),  # 主力净流入
                    "main_inflow_pct": item.get("f184", 0)  # 主力净占比
                })
        return sectors
    except Exception as e:
        print(f"获取板块资金流向失败: {e}")
        return []

def get_stock_fund_flow():
    """获取个股资金流向"""
    try:
        url = "http://push2.eastmoney.com/api/qt/clist/get"
        params = {
            "pn": 1,
            "pz": 20,
            "po": 1,
            "np": 1,
            "fltt": 2,
            "invt": 2,
            "fid": "f62",
            "fs": "b:MK0021,b:MK0022,b:MK0023,b:MK0024",
            "fields": "f12,f14,f2,f3,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87"
        }
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        
        stocks = []
        if data and "data" in data and "diff" in data["data"]:
            for item in data["data"]["diff"]:
                stocks.append({
                    "code": item.get("f12", ""),
                    "name": item.get("f14", ""),
                    "price": item.get("f2", 0),
                    "change_pct": item.get("f3", 0),
                    "main_inflow": item.get("f62", 0),
                    "main_inflow_pct": item.get("f184", 0)
                })
        return stocks
    except Exception as e:
        print(f"获取个股资金流向失败: {e}")
        return []

def format_amount(value):
    """格式化金额"""
    if value is None:
        return "0"
    if abs(value) >= 100000000:  # 亿
        return f"{value/100000000:.2f}亿"
    elif abs(value) >= 10000:  # 万
        return f"{value/10000:.2f}万"
    else:
        return f"{value:.2f}"

# 主程序
print('=' * 60)
print('📊 盘中资金热点分析报告')
print('=' * 60)
print(f'⏰ 报告时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
print('=' * 60)

# 1. 市场概况
print('\n## 📈 市场概况')
indices = get_eastmoney_data()
if indices:
    print('\n主要指数表现:')
    for idx in indices:
        change_symbol = '🔴' if idx['change_pct'] < 0 else '🟢'
        print(f'  {change_symbol} {idx["name"]} ({idx["code"]}): {idx["price"]:.2f} ({idx["change_pct"]:+.2f}%)')
else:
    print('  获取指数数据失败')

# 2. 板块资金流向
print('\n## 🔥 热点板块分析')
sectors = get_sector_fund_flow()
if sectors:
    # 按主力净流入排序
    sectors_sorted = sorted(sectors, key=lambda x: x['main_inflow'], reverse=True)
    
    print('\n资金净流入TOP10板块:')
    for i, sec in enumerate(sectors_sorted[:10], 1):
        symbol = '🟢' if sec['main_inflow'] > 0 else '🔴'
        print(f'  {i}. {symbol} {sec["name"]}: 主力净流入 {format_amount(sec["main_inflow"])} ({sec["main_inflow_pct"]:.2f}%) 涨跌 {sec["change_pct"]:+.2f}%')
    
    print('\n资金净流出TOP10板块:')
    for i, sec in enumerate(sectors_sorted[-10:][::-1], 1):
        symbol = '🔴' if sec['main_inflow'] < 0 else '🟢'
        print(f'  {i}. {symbol} {sec["name"]}: 主力净流出 {format_amount(abs(sec["main_inflow"]))} ({sec["main_inflow_pct"]:.2f}%) 涨跌 {sec["change_pct"]:+.2f}%')
else:
    print('  获取板块资金流向失败')

# 3. 个股资金流向
print('\n## 💰 龙头股表现')
stocks = get_stock_fund_flow()
if stocks:
    stocks_sorted = sorted(stocks, key=lambda x: x['main_inflow'], reverse=True)
    
    print('\n资金净流入TOP10个股:')
    for i, stk in enumerate(stocks_sorted[:10], 1):
        symbol = '🟢' if stk['main_inflow'] > 0 else '🔴'
        print(f'  {i}. {symbol} {stk["name"]} ({stk["code"]}): {stk["price"]:.2f}元 ({stk["change_pct"]:+.2f}%) 主力净流入 {format_amount(stk["main_inflow"])}')
    
    print('\n资金净流出TOP10个股:')
    for i, stk in enumerate(stocks_sorted[-10:][::-1], 1):
        symbol = '🔴' if stk['main_inflow'] < 0 else '🟢'
        print(f'  {i}. {symbol} {stk["name"]} ({stk["code"]}): {stk["price"]:.2f}元 ({stk["change_pct"]:+.2f}%) 主力净流出 {format_amount(abs(stk["main_inflow"]))}')
else:
    print('  获取个股资金流向失败')

# 4. 涨停股分析
print('\n## 📊 涨停股分析')
try:
    limit_up = ak.stock_zt_pool_em(date=datetime.now().strftime('%Y%m%d'))
    if not limit_up.empty:
        print(f'\n今日涨停股数量: {len(limit_up)}')
        print('\n涨停股（前10）:')
        for i, row in limit_up.head(10).iterrows():
            print(f'  {i+1}. {row["代码"]} {row["名称"]}: 涨停统计 {row.get("涨停统计", "N/A")}')
    else:
        print('  今日无涨停股数据')
except Exception as e:
    print(f'  获取涨停股失败: {e}')

# 5. 操作建议
print('\n## 💡 操作建议')
print('  1. 关注资金持续流入的热点板块，寻找龙头股机会')
print('  2. 注意资金大幅流出的板块，规避回调风险')
print('  3. 涨停股数量较多时，市场情绪较好，可适当参与')
print('  4. 控制仓位，设置止损，避免追高')

print('\n' + '=' * 60)
print('报告生成完成')
print('=' * 60)
