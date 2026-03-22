#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T+1策略报告生成器 - v2.0新增

功能描述：
    生成环境评估报告、板块信号报告、个股信号报告
    生成买入/卖出信号报告
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class T1ReportGenerator:
    """
    T+1策略报告生成器 - v2.0新增
    
    报告类型：
        1. 环境评估报告
        2. 板块信号报告
        3. 个股候选报告
        4. 买入信号报告
        5. 卖出信号报告
    """
    
    def __init__(self):
        from config.settings import REPORTS_DIR
        self.output_dir = REPORTS_DIR / "t1_signals"
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_environment_report(self, env_result: Dict[str, Any]) -> str:
        """
        生成大盘环境评估报告
        
        Args:
            env_result: 环境分析结果
        
        Returns:
            str: 报告内容
        """
        timestamp = env_result.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        score = env_result.get("score", 0)
        level = env_result.get("level_text", env_result.get("level", ""))
        tradable = env_result.get("tradable", False)
        
        lines = []
        lines.append("# 大盘环境评估报告")
        lines.append(f"\n**时间**: {timestamp}")
        lines.append(f"\n## 环境评分: {score}/100 ({level})")
        lines.append(f"\n## 操作建议: {'可操作' if tradable else '暂停操作'}")
        
        data = env_result.get("data", {})
        
        if "indices" in data:
            lines.append("\n### 指数表现")
            for key, idx in data["indices"].items():
                name = idx.get("name", key)
                change = idx.get("change_pct", 0)
                lines.append(f"- {name}: {change:+.2f}%")
        
        if "breadth" in data:
            lines.append("\n### 市场宽度")
            breadth = data["breadth"]
            lines.append(f"- 上涨家数: {breadth.get('up_count', 0)}")
            lines.append(f"- 下跌家数: {breadth.get('down_count', 0)}")
            lines.append(f"- 跌停家数: {breadth.get('limit_down_non_st', 0)}")
        
        if "north_flow" in data:
            lines.append("\n### 北向资金")
            flow = data["north_flow"]
            total = flow.get("total_flow", 0)
            lines.append(f"- 净流入: {total:.2f}亿元")
        
        signals = env_result.get("signals", [])
        if signals:
            lines.append("\n### 信号列表")
            for s in signals:
                lines.append(f"- {s}")
        
        warnings = env_result.get("warnings", [])
        if warnings:
            lines.append("\n### 风险警告")
            for w in warnings:
                lines.append(f"- {w}")
        
        return "\n".join(lines)
    
    def generate_sector_report(self, sectors: List[Dict[str, Any]]) -> str:
        """
        生成热点板块筛选报告
        
        Args:
            sectors: 板块列表
        
        Returns:
            str: 报告内容
        """
        lines = []
        lines.append("# 热点板块筛选报告")
        lines.append(f"\n**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"\n**筛选结果**: 共{len(sectors)}个板块符合条件")
        
        for i, s in enumerate(sectors, 1):
            lines.append(f"\n### {i}. {s.get('name', '')}")
            lines.append(f"- 涨幅: {s.get('change', 0):.2f}% | 排名: #{s.get('rank', 0)}")
            lines.append(f"- 主力净流入: {s.get('capital_inflow', 0):.2f}亿")
            lines.append(f"- 板块内上涨比: {s.get('up_ratio', 0)*100:.0f}%")
            lines.append(f"- 涨停家数: {s.get('limit_up_count', 0)}")
            lines.append(f"- 综合得分: {s.get('score', 0)}")
            
            matches = s.get("matches", [])
            if matches:
                lines.append("- 匹配条件:")
                for m in matches:
                    lines.append(f"  - {m}")
        
        return "\n".join(lines)
    
    def generate_stock_report(self, stocks: List[Dict[str, Any]]) -> str:
        """
        生成个股候选池报告
        
        Args:
            stocks: 个股列表
        
        Returns:
            str: 报告内容
        """
        lines = []
        lines.append("# 个股候选池报告")
        lines.append(f"\n**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"\n**筛选结果**: 共{len(stocks)}只个股符合条件")
        
        for i, s in enumerate(stocks, 1):
            lines.append(f"\n### {i}. {s.get('code', '')} {s.get('name', '')}")
            lines.append(f"- 所属板块: {s.get('sector', '')}")
            lines.append(f"- 当前价格: {s.get('price', 0):.2f} (涨幅{s.get('change', 0):.2f}%)")
            lines.append(f"- 主力净流入: {s.get('capital_inflow', 0):.0f}万 (占比{s.get('inflow_ratio', 0)*100:.1f}%)")
            lines.append(f"- 综合得分: {s.get('score', 0)}")
            
            buy_range = s.get("buy_range", {})
            if buy_range:
                lines.append(f"- 买入区间: {buy_range.get('min', 0):.2f} - {buy_range.get('max', 0):.2f}")
            
            signals = s.get("signals", [])
            if signals:
                lines.append("- 信号列表:")
                for sig in signals:
                    lines.append(f"  - {sig}")
        
        lines.append("\n### 仓位提醒")
        lines.append("- 单只个股仓位<=20%")
        lines.append("- 单日总仓位<=40%")
        
        return "\n".join(lines)
    
    def generate_buy_signal_report(self, signals: List[Dict[str, Any]]) -> str:
        """
        生成尾盘买入信号报告
        
        Args:
            signals: 买入信号列表
        
        Returns:
            str: 报告内容
        """
        lines = []
        lines.append("# 尾盘买入信号")
        lines.append(f"\n**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if not signals:
            lines.append("\n当前无买入信号")
            return "\n".join(lines)
        
        for s in signals:
            lines.append(f"\n## 买入 {s.get('code', '')} {s.get('name', '')}")
            lines.append(f"- 所属板块: {s.get('sector', '')}")
            lines.append(f"- 当前价格: {s.get('current_price', 0):.2f}")
            lines.append(f"- 分时均价: {s.get('avg_price', 0):.2f}")
            lines.append(f"- 最高买入价: {s.get('buy_price_max', 0):.2f}")
            lines.append(f"- 置信度: {s.get('confidence', 0)}")
            lines.append(f"- 信号时间: {s.get('time', '')}")
        
        lines.append("\n### 执行提醒")
        lines.append("- 仅在14:50-14:57执行")
        lines.append("- 价格不超过均线上方1%")
        lines.append("- 跌破均线30秒未恢复则放弃")
        
        return "\n".join(lines)
    
    def generate_sell_signal_report(self, signals: List[Dict[str, Any]]) -> str:
        """
        生成次日卖出提醒报告
        
        Args:
            signals: 卖出信号列表
        
        Returns:
            str: 报告内容
        """
        lines = []
        lines.append("# 次日卖出提醒")
        lines.append(f"\n**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if not signals:
            lines.append("\n当前无持仓或无需操作")
            return "\n".join(lines)
        
        for s in signals:
            action = s.get("action", "")
            action_text = "全部卖出" if action == "SELL_ALL" else "卖出"
            
            lines.append(f"\n## {action_text} {s.get('code', '')} {s.get('name', '')}")
            lines.append(f"- 当前价格: {s.get('current_price', 0):.2f}")
            lines.append(f"- 买入价格: {s.get('buy_price', 0):.2f}")
            
            profit_pct = s.get("profit_pct", s.get("loss_pct", 0))
            lines.append(f"- 盈亏比例: {profit_pct:.2f}%")
            lines.append(f"- 卖出原因: {s.get('reason', '')}")
            lines.append(f"- 紧急程度: {s.get('urgency', '')}")
            
            sell_ratio = s.get("sell_ratio")
            if sell_ratio:
                lines.append(f"- 卖出比例: {sell_ratio*100:.0f}%")
        
        lines.append("\n### 执行提醒")
        lines.append("- 所有卖出必须在10:30前完成")
        lines.append("- 止损信号立即执行")
        lines.append("- 止盈信号按规则分批执行")
        
        return "\n".join(lines)
    
    def generate_t1_full_report(self, result: Dict[str, Any]) -> str:
        """
        生成T+1完整分析报告
        
        Args:
            result: 完整分析结果
        
        Returns:
            str: 报告内容
        """
        lines = []
        lines.append("# T+1策略完整分析报告")
        lines.append(f"\n**时间**: {result.get('timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))}")
        lines.append(f"\n**状态**: {result.get('status', '')}")
        
        env = result.get("environment", {})
        if env:
            lines.append("\n---\n")
            lines.append(self.generate_environment_report(env))
        
        sectors = result.get("hot_sectors", [])
        if sectors:
            lines.append("\n---\n")
            lines.append(self.generate_sector_report(sectors))
        
        stocks = result.get("stock_candidates", [])
        if stocks:
            lines.append("\n---\n")
            lines.append(self.generate_stock_report(stocks))
        
        signals = result.get("buy_signals", [])
        if signals:
            lines.append("\n---\n")
            lines.append(self.generate_buy_signal_report(signals))
        
        return "\n".join(lines)
    
    def save_report(self, report: str, report_type: str) -> str:
        """
        保存报告到文件
        
        Args:
            report: 报告内容
            report_type: 报告类型
        
        Returns:
            str: 文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{report_type}_{timestamp}.md"
        filepath = self.output_dir / filename
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)
        
        logger.info(f"报告已保存: {filepath}")
        return str(filepath)


t1_report_generator = T1ReportGenerator()
