#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试妙想API返回结构
"""

import requests
import json

API_ENDPOINT = "https://mkapi2.dfcfs.com/finskillshub/api/claw/stock-screen"
API_KEY = "mkt_9eKJY16kWYHRDr_vsj_6DUgEvgenGjh5mBM8FS0x75E"

headers = {
    "Content-Type": "application/json",
    "apikey": API_KEY
}

keywords = ["上证指数", "深证成指", "创业板指"]

for keyword in keywords:
    print(f"\n{'='*60}")
    print(f"查询: {keyword}")
    print('='*60)
    
    payload = {
        "keyword": keyword,
        "pageNo": 1,
        "pageSize": 1
    }
    
    response = requests.post(API_ENDPOINT, headers=headers, json=payload, timeout=30)
    result = response.json()
    
    if result.get("status") == 0:
        data = result.get("data", {})
        data_container = data.get("data", {})
        all_results = data_container.get("allResults", {})
        result_obj = all_results.get("result", {})
        data_list = result_obj.get("dataList", [])
        
        if data_list:
            print(f"找到 {len(data_list)} 条数据")
            item = data_list[0]
            print(f"名称: {item.get('SECURITY_SHORT_NAME')}")
            print(f"代码: {item.get('SECURITY_CODE')}")
            print(f"最新价: {item.get('NEWEST_PRICE')}")
            print(f"涨跌幅: {item.get('CHG')}")
        else:
            print("dataList为空")
            print(f"data keys: {list(data.keys())}")
            print(f"dataContainer keys: {list(data_container.keys())}")
    else:
        print(f"请求失败: {result.get('message')}")
