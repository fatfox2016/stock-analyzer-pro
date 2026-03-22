#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试妙想API - 测试不同关键词
"""

import requests
import json

API_ENDPOINT = "https://mkapi2.dfcfs.com/finskillshub/api/claw/stock-screen"
API_KEY = "mkt_9eKJY16kWYHRDr_vsj_6DUgEvgenGjh5mBM8FS0x75E"

headers = {
    "Content-Type": "application/json",
    "apikey": API_KEY
}

keywords = [
    "000001",  # 上证指数代码
    "399001",  # 深证成指代码
    "399006",  # 创业板指代码
    "指数行情",
    "大盘指数",
    "A股三大指数"
]

for keyword in keywords:
    print(f"\n{'='*60}")
    print(f"查询: {keyword}")
    print('='*60)
    
    payload = {
        "keyword": keyword,
        "pageNo": 1,
        "pageSize": 5
    }
    
    try:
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
                for item in data_list[:3]:
                    print(f"  - {item.get('SECURITY_SHORT_NAME')} ({item.get('SECURITY_CODE')}): {item.get('NEWEST_PRICE')}")
            else:
                print("dataList为空")
        else:
            print(f"请求失败: {result.get('message')}")
    except Exception as e:
        print(f"错误: {e}")
