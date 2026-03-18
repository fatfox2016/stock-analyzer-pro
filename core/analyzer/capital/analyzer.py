#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资金分析器 - 资金流向分析、板块资金分析、个股资金分析、30分钟热点
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class CapitalAnalyzer:
    """资金分析器"""
    
    def __init__(self, top_n: int = 10):
        """
        初始化资金分析器
        
        Args:
            top_n: 返回排名前N的结果
        """
        self.top_n = top_n
    
    def analyze(self, capital_data: pd.DataFrame) -> Dict[str, Any]:
        """
        分析资金数据
        
        Args:
            capital_data: 资金流向数据DataFrame
            
        Returns:
            分析结果字典
        """
        if capital_data is None or capital_data.empty:
            logger.warning("资金数据为空")
            return self._empty_result()
        
        try:
            result = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "flow_summary": self._analyze_flow_summary(capital_data),
                "sector_flow": self._analyze_sector_flow(capital_data),
                "stock_flow_leaders": self._analyze_stock_leaders(capital_data),
                "30min_hotspots": self.analyze_30min_flow(capital_data),
                "alerts": self.detect_anomalies(capital_data),
                "summary": ""
            }
            
            result["summary"] = self._generate_summary(result)
            
            return result
            
        except Exception as e:
            logger.error(f"资金分析失败: {e}")
            return self._empty_result()
    
    def analyze_30min_flow(self, capital_data: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        30分钟资金热点分析
        
        Args:
            capital_data: 资金流向数据
            
        Returns:
            30分钟热点列表
        """
        hotspots = []
        
        if capital_data is None or capital_data.empty:
            return hotspots
        
        try:
            time_col = self._find_column(capital_data, ['时间', 'time', 'timestamp', '时间戳'])
            flow_col = self._find_column(capital_data, ['主力净流入', 'main_net_inflow', 'net_inflow', '净流入'])
            sector_col = self._find_column(capital_data, ['板块', 'sector', '板块名称', 'sector_name'])
            
            if time_col is None or flow_col is None:
                return hotspots
            
            data = capital_data.copy()
            data['_flow'] = pd.to_numeric(data[flow_col], errors='coerce')
            data = data.dropna(subset=['_flow'])
            
            if time_col and sector_col:
                time_groups = data.groupby(time_col)
                
                for time_val, group in time_groups:
                    if len(group) == 0:
                        continue
                    
                    top_flow = group.nlargest(3, '_flow')
                    
                    for _, row in top_flow.iterrows():
                        flow_value = float(row['_flow'])
                        hotspots.append({
                            "time": str(time_val),
                            "sector": str(row.get(sector_col, "未知板块")),
                            "flow": flow_value,
                            "flow_str": self._format_amount(flow_value),
                            "direction": "流入" if flow_value > 0 else "流出"
                        })
            
        except Exception as e:
            logger.error(f"30分钟热点分析失败: {e}")
        
        return hotspots
    
    def detect_anomalies(self, capital_data: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        检测资金异动
        
        Args:
            capital_data: 资金流向数据
            
        Returns:
            异动列表
        """
        alerts = []
        
        if capital_data is None or capital_data.empty:
            return alerts
        
        try:
            main_col = self._find_column(capital_data, ['主力净流入', 'main_net_inflow', 'main_net'])
            sector_col = self._find_column(capital_data, ['板块', 'sector', '板块名称', 'sector_name'])
            
            if main_col is None:
                return alerts
            
            data = capital_data.copy()
            data['_main'] = pd.to_numeric(data[main_col], errors='coerce')
            data = data.dropna(subset=['_main'])
            
            if data.empty:
                return alerts
            
            main_mean = data['_main'].mean()
            main_std = data['_main'].std()
            
            if main_std == 0:
                return alerts
            
            for _, row in data.iterrows():
                flow_value = row['_main']
                z_score = (flow_value - main_mean) / main_std
                
                if abs(z_score) > 2:
                    sector_name = row.get(sector_col, "未知板块") if sector_col else "未知板块"
                    alerts.append({
                        "type": "资金异动",
                        "message": f"{sector_name}板块资金大幅{'流入' if flow_value > 0 else '流出'}{self._format_amount(abs(flow_value))}",
                        "level": "高" if abs(z_score) > 3 else "中",
                        "z_score": round(z_score, 2)
                    })
            
        except Exception as e:
            logger.error(f"资金异动检测失败: {e}")
        
        return alerts
    
    def _analyze_flow_summary(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析资金流向汇总"""
        summary = {
            "total_net": 0,
            "main_net": 0,
            "super_net": 0,
            "large_net": 0,
            "medium_net": 0,
            "small_net": 0,
            "direction": "平衡",
            "strength": "弱"
        }
        
        try:
            total_col = self._find_column(data, ['总净流入', 'total_net_inflow', 'total_net'])
            main_col = self._find_column(data, ['主力净流入', 'main_net_inflow', 'main_net'])
            super_col = self._find_column(data, ['超大单净流入', 'super_net_inflow', 'super_net', '超大单'])
            large_col = self._find_column(data, ['大单净流入', 'large_net_inflow', 'large_net', '大单'])
            medium_col = self._find_column(data, ['中单净流入', 'medium_net_inflow', 'medium_net', '中单'])
            small_col = self._find_column(data, ['小单净流入', 'small_net_inflow', 'small_net', '小单'])
            
            if total_col:
                summary["total_net"] = float(pd.to_numeric(data[total_col], errors='coerce').sum())
            if main_col:
                summary["main_net"] = float(pd.to_numeric(data[main_col], errors='coerce').sum())
            if super_col:
                summary["super_net"] = float(pd.to_numeric(data[super_col], errors='coerce').sum())
            if large_col:
                summary["large_net"] = float(pd.to_numeric(data[large_col], errors='coerce').sum())
            if medium_col:
                summary["medium_net"] = float(pd.to_numeric(data[medium_col], errors='coerce').sum())
            if small_col:
                summary["small_net"] = float(pd.to_numeric(data[small_col], errors='coerce').sum())
            
            main_net = summary["main_net"]
            if main_net > 1e9:
                summary["direction"] = "流入"
                summary["strength"] = "强"
            elif main_net > 5e8:
                summary["direction"] = "流入"
                summary["strength"] = "中"
            elif main_net > 0:
                summary["direction"] = "流入"
                summary["strength"] = "弱"
            elif main_net < -1e9:
                summary["direction"] = "流出"
                summary["strength"] = "强"
            elif main_net < -5e8:
                summary["direction"] = "流出"
                summary["strength"] = "中"
            elif main_net < 0:
                summary["direction"] = "流出"
                summary["strength"] = "弱"
                
        except Exception as e:
            logger.error(f"资金流向汇总分析失败: {e}")
        
        return summary
    
    def _analyze_sector_flow(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """分析板块资金流向"""
        sector_flow = []
        
        try:
            flow_col = self._find_column(data, ['主力净流入', 'main_net_inflow', 'net_inflow', '净流入'])
            name_col = self._find_column(data, ['板块', 'sector', '板块名称', 'sector_name', '名称', 'name'])
            
            if flow_col is None or name_col is None:
                return sector_flow
            
            data_copy = data.copy()
            data_copy['_flow'] = pd.to_numeric(data_copy[flow_col], errors='coerce')
            data_copy = data_copy.dropna(subset=['_flow'])
            data_copy = data_copy.sort_values('_flow', ascending=False)
            
            total_flow = data_copy['_flow'].abs().sum()
            
            for _, row in data_copy.head(self.top_n).iterrows():
                flow_value = float(row['_flow'])
                ratio = abs(flow_value) / total_flow if total_flow > 0 else 0
                sector_flow.append({
                    "name": str(row[name_col]),
                    "net_inflow": flow_value,
                    "net_inflow_str": self._format_amount(flow_value),
                    "ratio": round(ratio, 4),
                    "direction": "流入" if flow_value > 0 else "流出"
                })
                
        except Exception as e:
            logger.error(f"板块资金流向分析失败: {e}")
        
        return sector_flow
    
    def _analyze_stock_leaders(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """分析个股资金龙头"""
        leaders = []
        
        try:
            flow_col = self._find_column(data, ['主力净流入', 'main_net_inflow', 'net_inflow', '净流入'])
            code_col = self._find_column(data, ['代码', 'code', '股票代码', 'symbol'])
            name_col = self._find_column(data, ['名称', 'name', '股票名称', 'stock_name'])
            sector_col = self._find_column(data, ['板块', 'sector', '板块名称', 'sector_name'])
            
            if flow_col is None:
                return leaders
            
            data_copy = data.copy()
            data_copy['_flow'] = pd.to_numeric(data_copy[flow_col], errors='coerce')
            data_copy = data_copy.dropna(subset=['_flow'])
            data_copy = data_copy.sort_values('_flow', ascending=False)
            
            for _, row in data_copy.head(self.top_n).iterrows():
                flow_value = float(row['_flow'])
                leader = {
                    "code": str(row.get(code_col, "")) if code_col else "",
                    "name": str(row.get(name_col, "")) if name_col else "",
                    "net_inflow": flow_value,
                    "net_inflow_str": self._format_amount(flow_value),
                    "direction": "流入" if flow_value > 0 else "流出"
                }
                if sector_col:
                    leader["sector"] = str(row.get(sector_col, ""))
                leaders.append(leader)
                
        except Exception as e:
            logger.error(f"个股资金龙头分析失败: {e}")
        
        return leaders
    
    def _generate_summary(self, result: Dict) -> str:
        """生成资金分析摘要"""
        parts = []
        
        flow_summary = result.get("flow_summary", {})
        if flow_summary:
            main_net = flow_summary.get("main_net", 0)
            direction = flow_summary.get("direction", "平衡")
            strength = flow_summary.get("strength", "弱")
            
            if main_net != 0:
                parts.append(f"主力资金净{direction}{self._format_amount(abs(main_net))}，强度{strength}")
        
        sector_flow = result.get("sector_flow", [])
        if sector_flow:
            top_sector = sector_flow[0]
            parts.append(f"{top_sector['name']}板块资金{top_sector['direction']}居首")
        
        alerts = result.get("alerts", [])
        if alerts:
            high_alerts = [a for a in alerts if a.get("level") == "高"]
            if high_alerts:
                parts.append(f"发现{len(high_alerts)}个高风险异动")
        
        return "，".join(parts) if parts else "资金数据不足"
    
    def _find_column(self, data: pd.DataFrame, candidates: List[str]) -> Optional[str]:
        """查找匹配的列名"""
        for col in candidates:
            if col in data.columns:
                return col
        return None
    
    def _format_amount(self, amount: float) -> str:
        """格式化金额"""
        if abs(amount) >= 1e8:
            return f"{amount/1e8:.2f}亿"
        elif abs(amount) >= 1e4:
            return f"{amount/1e4:.2f}万"
        return f"{amount:.2f}"
    
    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "flow_summary": {
                "total_net": 0,
                "main_net": 0,
                "super_net": 0,
                "large_net": 0,
                "medium_net": 0,
                "small_net": 0,
                "direction": "平衡",
                "strength": "弱"
            },
            "sector_flow": [],
            "stock_flow_leaders": [],
            "30min_hotspots": [],
            "alerts": [],
            "summary": "无资金数据"
        }
