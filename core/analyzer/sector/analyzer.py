#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
板块分析器 - 板块涨跌、热点识别、轮动分析
"""

import logging
from typing import Dict, Any, List
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class SectorAnalyzer:
    """板块分析器"""
    
    LINKED_SECTORS = {
        '新能源汽车': ['锂电池', '光伏', '储能', '有色金属'],
        '锂电池': ['新能源汽车', '储能', '有色金属', '化工'],
        '光伏': ['储能', '电力', '新能源', '半导体'],
        '半导体': ['芯片', '人工智能', '软件', '电子'],
        '人工智能': ['软件', '大数据', '云计算', '机器人'],
        '医药': ['医疗器械', '中药', '生物疫苗', '医疗服务'],
        '白酒': ['食品饮料', '消费', '零售'],
        '银行': ['证券', '保险', '金融', '房地产'],
        '房地产': ['建材', '家居', '银行', '保险'],
        '军工': ['航空航天', '船舶', '电子信息', '新材料'],
    }
    
    def __init__(self, top_n: int = 10):
        self.top_n = top_n
    
    def analyze(self, sector_data: pd.DataFrame) -> Dict[str, Any]:
        if sector_data is None or sector_data.empty:
            logger.warning("板块数据为空")
            return self._empty_result()
        
        result = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "hot_sectors": self.find_hot_sectors(sector_data),
            "cold_sectors": self._find_cold_sectors(sector_data),
            "capital_flow_ranking": self._analyze_capital_flow(sector_data),
            "sector_rotation": self._analyze_rotation(sector_data),
            "summary": ""
        }
        
        result["summary"] = self._generate_summary(result)
        
        return result
    
    def find_hot_sectors(self, data: pd.DataFrame, top_n: int = None) -> List[Dict]:
        """找出热门板块（综合评分）"""
        if data.empty:
            return []
        
        top_n = top_n or self.top_n
        hot_sectors = []
        
        try:
            fund_col = self._find_column(data, ['资金净流入', '主力净流入', '净流入', 'net_inflow'])
            change_col = self._find_column(data, ['涨跌幅', 'change_percent', '涨幅'])
            turnover_col = self._find_column(data, ['换手率', 'turnover_rate'])
            volume_col = self._find_column(data, ['成交额', 'turnover', '成交量'])
            name_col = self._find_column(data, ['板块名称', '名称', 'name', 'sector_name'])
            
            for idx, row in data.iterrows():
                sector_info = {
                    '板块名称': str(row[name_col]) if name_col else f'板块{idx}',
                    '资金净流入': 0,
                    '涨跌幅': 0,
                    '换手率': 0,
                    '成交额': 0,
                    '综合评分': 0,
                    '核心逻辑': '',
                    '联动板块': []
                }
                
                score = 0
                
                if fund_col:
                    fund_value = pd.to_numeric(row[fund_col], errors='coerce')
                    if pd.notna(fund_value):
                        sector_info['资金净流入'] = fund_value
                        score += min(abs(fund_value) / 1e8, 40)
                
                if change_col:
                    change_value = pd.to_numeric(row[change_col], errors='coerce')
                    if pd.notna(change_value):
                        sector_info['涨跌幅'] = change_value
                        score += abs(change_value) * 2
                
                if turnover_col:
                    turnover_value = pd.to_numeric(str(row[turnover_col]).replace('%', ''), errors='coerce')
                    if pd.notna(turnover_value):
                        sector_info['换手率'] = turnover_value
                        score += turnover_value * 0.5
                
                if volume_col:
                    volume_value = pd.to_numeric(str(row[volume_col]).replace(',', ''), errors='coerce')
                    if pd.notna(volume_value):
                        sector_info['成交额'] = volume_value
                        score += min(abs(volume_value) / 1e9, 20)
                
                sector_info['综合评分'] = round(score, 2)
                hot_sectors.append(sector_info)
            
            hot_sectors = sorted(hot_sectors, key=lambda x: x['综合评分'], reverse=True)
            
            for sector in hot_sectors[:top_n]:
                sector['核心逻辑'] = self._generate_sector_logic(sector)
                sector['联动板块'] = self._find_linked_sectors(sector['板块名称'])
            
            return hot_sectors[:top_n]
            
        except Exception as e:
            logger.error(f"热门板块分析失败: {e}")
            return []
    
    def _generate_sector_logic(self, sector: Dict) -> str:
        """生成板块分析核心逻辑"""
        logic_parts = []
        
        change = sector.get('涨跌幅', 0)
        if change > 3:
            logic_parts.append("大幅上涨")
        elif change > 1:
            logic_parts.append("稳健上涨")
        elif change < -3:
            logic_parts.append("明显回调")
        elif change < -1:
            logic_parts.append("小幅下跌")
        
        fund = sector.get('资金净流入', 0)
        if fund > 5e8:
            logic_parts.append("资金大幅流入")
        elif fund > 1e8:
            logic_parts.append("资金净流入")
        elif fund < -5e8:
            logic_parts.append("资金大幅流出")
        
        turnover = sector.get('换手率', 0)
        if turnover > 10:
            logic_parts.append("交易活跃")
        elif turnover > 5:
            logic_parts.append("交投温和")
        
        return "、".join(logic_parts) if logic_parts else "横盘整理"
    
    def _find_linked_sectors(self, sector_name: str) -> List[str]:
        """找出联动板块"""
        return self.LINKED_SECTORS.get(sector_name, [])
    
    def _find_cold_sectors(self, data: pd.DataFrame) -> List[Dict]:
        """识别冷门板块"""
        cold_sectors = []
        
        try:
            change_col = self._find_column(data, ['涨跌幅', 'change_percent', 'pct_chg', '涨跌'])
            name_col = self._find_column(data, ['名称', 'name', '板块名称', 'sector_name'])
            
            if change_col is None or name_col is None:
                return cold_sectors
            
            data_sorted = data.copy()
            data_sorted['_change'] = pd.to_numeric(data_sorted[change_col], errors='coerce')
            data_sorted = data_sorted.dropna(subset=['_change'])
            data_sorted = data_sorted.sort_values('_change', ascending=True)
            
            for _, row in data_sorted.head(5).iterrows():
                cold_sectors.append({
                    "name": str(row[name_col]),
                    "change_percent": round(float(row['_change']), 2),
                    "rank": len(cold_sectors) + 1
                })
                
        except Exception as e:
            logger.error(f"识别冷门板块失败: {e}")
        
        return cold_sectors
    
    def _analyze_capital_flow(self, data: pd.DataFrame) -> List[Dict]:
        """分析板块资金流向"""
        ranking = []
        
        try:
            # 查找资金流向列
            flow_col = self._find_column(data, ['主力净流入', 'net_inflow', '资金净流入', '净流入'])
            name_col = self._find_column(data, ['名称', 'name', '板块名称', 'sector_name'])
            
            if flow_col is None or name_col is None:
                return ranking
            
            data_sorted = data.copy()
            data_sorted['_flow'] = pd.to_numeric(data_sorted[flow_col], errors='coerce')
            data_sorted = data_sorted.dropna(subset=['_flow'])
            data_sorted = data_sorted.sort_values('_flow', ascending=False)
            
            for _, row in data_sorted.head(self.top_n).iterrows():
                flow_value = float(row['_flow'])
                ranking.append({
                    "name": str(row[name_col]),
                    "net_inflow": flow_value,
                    "net_inflow_str": self._format_amount(flow_value),
                    "direction": "流入" if flow_value > 0 else "流出"
                })
                
        except Exception as e:
            logger.error(f"分析板块资金流向失败: {e}")
        
        return ranking
    
    def _analyze_rotation(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析板块轮动"""
        rotation = {
            "leading_sectors": [],
            "lagging_sectors": [],
            "rotation_signal": ""
        }
        
        try:
            hot = self.find_hot_sectors(data)
            cold = self._find_cold_sectors(data)
            
            rotation["leading_sectors"] = [s.get("板块名称", s.get("name", "未知")) for s in hot[:3]]
            rotation["lagging_sectors"] = [s.get("name", "未知") for s in cold[:3]]
            
            if hot:
                rotation["rotation_signal"] = f"领涨板块: {', '.join(rotation['leading_sectors'])}"
            if cold:
                rotation["rotation_signal"] += f"；领跌板块: {', '.join(rotation['lagging_sectors'])}"
                
        except Exception as e:
            logger.error(f"分析板块轮动失败: {e}")
        
        return rotation
    
    def _generate_summary(self, result: Dict) -> str:
        """生成板块摘要"""
        parts = []
        
        hot = result.get("hot_sectors", [])
        if hot:
            top3 = hot[:3]
            hot_names = [f"{s.get('板块名称', s.get('name', '未知'))}({s.get('涨跌幅', s.get('change_percent', 0)):+.2f}%)" for s in top3]
            parts.append(f"热点: {', '.join(hot_names)}")
        
        flow = result.get("capital_flow_ranking", [])
        if flow:
            inflow = [f for f in flow if f["direction"] == "流入"]
            if inflow:
                parts.append(f"资金流入: {inflow[0].get('name', '未知')}({inflow[0].get('net_inflow_str', 'N/A')})")
        
        return "；".join(parts) if parts else "板块数据不足"
    
    def _find_column(self, data: pd.DataFrame, candidates: List[str]) -> str:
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
            "hot_sectors": [],
            "cold_sectors": [],
            "capital_flow_ranking": [],
            "sector_rotation": {"leading_sectors": [], "lagging_sectors": [], "rotation_signal": ""},
            "summary": "无板块数据"
        }
