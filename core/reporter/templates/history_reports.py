#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
历史回溯报告生成模块 - v2.1新增

功能描述：
    生成资金流向回溯报告
    生成龙虎榜分析报告
    生成机构持仓分析报告
    生成T+1策略回测报告
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class HistoryReportGenerator:
    """
    历史回溯报告生成器 - v2.1新增
    
    功能：
        1. 资金流向回溯报告
        2. 龙虎榜分析报告
        3. 机构持仓分析报告
        4. T+1策略回测报告
    """
    
    def __init__(self):
        from config.settings import DATA_DIR
        self.output_dir = DATA_DIR / "reports" / "history"
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_fund_flow_report(self, data: Dict[str, Any], output_format: str = "md") -> str:
        """
        生成资金流向回溯报告
        
        Args:
            data: 分析数据
            output_format: 输出格式 (md/excel/pdf)
        
        Returns:
            str: 报告内容
        """
        lines = []
        lines.append("# 资金流向历史回溯报告")
        lines.append(f"\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        code = data.get("code", "")
        start_date = data.get("start_date", "")
        end_date = data.get("end_date", "")
        
        lines.append(f"\n**股票代码**: {code}")
        lines.append(f"**分析区间**: {start_date} ~ {end_date}")
        
        lines.append("\n## 资金流向统计")
        lines.append(f"\n| 指标 | 数值 |")
        lines.append(f"|------|------|")
        lines.append(f"| 主力净流入总额 | {data.get('total_main_inflow', 0):.2f}万元 |")
        lines.append(f"| 日均主力净流入 | {data.get('avg_main_inflow', 0):.2f}万元 |")
        lines.append(f"| 净流入天数 | {data.get('inflow_days', 0)}天 |")
        lines.append(f"| 净流出天数 | {data.get('outflow_days', 0)}天 |")
        lines.append(f"| 最长连续流入 | {data.get('continuous_inflow_max', 0)}天 |")
        lines.append(f"| 最长连续流出 | {data.get('continuous_outflow_max', 0)}天 |")
        
        trend = data.get("trend", "neutral")
        trend_text = {"inflow": "净流入", "outflow": "净流出", "neutral": "平衡"}.get(trend, "未知")
        lines.append(f"\n**整体趋势**: {trend_text}")
        
        key_dates = data.get("key_dates", [])
        if key_dates:
            lines.append("\n## 关键日期")
            lines.append(f"\n| 日期 | 主力净流入(万元) |")
            lines.append(f"|------|------------------|")
            for kd in key_dates:
                lines.append(f"| {kd.get('date', '')} | {kd.get('main_inflow', 0):.2f} |")
        
        lines.append("\n## 分析结论")
        if trend == "inflow":
            lines.append("\n资金整体呈净流入态势，显示主力资金持续看好。")
        elif trend == "outflow":
            lines.append("\n资金整体呈净流出态势，需警惕主力资金撤离风险。")
        else:
            lines.append("\n资金流向相对平衡，多空双方力量均衡。")
        
        return "\n".join(lines)
    
    def generate_dragon_list_report(self, data: Dict[str, Any], output_format: str = "md") -> str:
        """
        生成龙虎榜分析报告
        
        Args:
            data: 分析数据
            output_format: 输出格式
        
        Returns:
            str: 报告内容
        """
        lines = []
        lines.append("# 龙虎榜历史分析报告")
        lines.append(f"\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        code = data.get("code", "")
        name = data.get("name", "")
        
        lines.append(f"\n**股票**: {code} {name}")
        lines.append(f"**上榜次数**: {data.get('total_appearances', 0)}次")
        
        lines.append("\n## 后续走势统计")
        lines.append(f"\n| 周期 | 平均涨跌幅 | 上涨概率 |")
        lines.append(f"|------|-----------|----------|")
        lines.append(f"| 1天 | {data.get('avg_change_after_1d', 0):.2f}% | {data.get('win_rate_1d', 0):.1f}% |")
        lines.append(f"| 3天 | {data.get('avg_change_after_3d', 0):.2f}% | {data.get('win_rate_3d', 0):.1f}% |")
        lines.append(f"| 5天 | {data.get('avg_change_after_5d', 0):.2f}% | {data.get('win_rate_5d', 0):.1f}% |")
        
        top_buy_seats = data.get("top_buy_seats", [])
        if top_buy_seats:
            lines.append("\n## 活跃买入席位")
            lines.append(f"\n| 席位名称 | 上榜次数 |")
            lines.append(f"|----------|----------|")
            for seat in top_buy_seats:
                lines.append(f"| {seat.get('name', '')} | {seat.get('count', 0)} |")
        
        institution_activity = data.get("institution_activity", {})
        if institution_activity:
            lines.append("\n## 机构活动")
            lines.append(f"\n- 机构买入: {institution_activity.get('buy', 0)}次")
            lines.append(f"- 机构卖出: {institution_activity.get('sell', 0)}次")
        
        return "\n".join(lines)
    
    def generate_institution_report(self, data: Dict[str, Any], output_format: str = "md") -> str:
        """
        生成机构持仓分析报告
        
        Args:
            data: 分析数据
            output_format: 输出格式
        
        Returns:
            str: 报告内容
        """
        lines = []
        lines.append("# 机构持仓分析报告")
        lines.append(f"\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        code = data.get("code", "")
        name = data.get("name", "")
        
        lines.append(f"\n**股票**: {code} {name}")
        lines.append(f"**机构数量**: {data.get('total_institutions', 0)}家")
        lines.append(f"**持仓比例**: {data.get('total_holding_ratio', 0):.2f}%")
        
        change = data.get("recent_change", "unknown")
        change_text = {
            "significant_increase": "大幅增仓",
            "increase": "小幅增仓",
            "decrease": "小幅减仓",
            "significant_decrease": "大幅减仓",
            "unknown": "未知"
        }.get(change, "未知")
        lines.append(f"**近期变化**: {change_text} ({data.get('change_ratio', 0):.2f}%)")
        
        institution_types = data.get("institution_types", {})
        if institution_types:
            lines.append("\n## 机构类型分布")
            lines.append(f"\n| 类型 | 数量 | 持仓比例 |")
            lines.append(f"|------|------|----------|")
            for inst_type, info in institution_types.items():
                lines.append(f"| {inst_type} | {info.get('count', 0)} | {info.get('ratio', 0):.2f}% |")
        
        holding_history = data.get("holding_history", [])
        if holding_history:
            lines.append("\n## 持仓历史")
            lines.append(f"\n| 报告期 | 持仓比例 | 变化类型 |")
            lines.append(f"|--------|----------|----------|")
            for h in holding_history:
                lines.append(f"| {h.get('report_date', '')} | {h.get('holding_ratio', 0):.2f}% | {h.get('change_type', '')} |")
        
        return "\n".join(lines)
    
    def generate_backtest_report(self, result: Any, output_format: str = "md") -> str:
        """
        生成T+1策略回测报告
        
        Args:
            result: 回测结果
            output_format: 输出格式
        
        Returns:
            str: 报告内容
        """
        lines = []
        lines.append("# T+1策略回测报告")
        lines.append(f"\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        lines.append(f"\n**策略名称**: {result.strategy_name}")
        lines.append(f"**回测区间**: {result.start_date} ~ {result.end_date}")
        
        lines.append("\n## 回测结果概览")
        lines.append(f"\n| 指标 | 数值 |")
        lines.append(f"|------|------|")
        lines.append(f"| 总收益率 | {result.total_return_pct:.2f}% |")
        lines.append(f"| 胜率 | {result.win_rate * 100:.1f}% |")
        lines.append(f"| 平均收益 | {result.avg_profit_pct:.2f}% |")
        lines.append(f"| 最大回撤 | {result.max_drawdown:.2f}% |")
        lines.append(f"| 夏普比率 | {result.sharpe_ratio:.2f} |")
        lines.append(f"| 交易次数 | {result.trade_count} |")
        lines.append(f"| 盈利次数 | {result.profit_trades} |")
        lines.append(f"| 亏损次数 | {result.loss_trades} |")
        lines.append(f"| 平均持仓天数 | {result.avg_hold_days:.1f} |")
        
        trades = result.trades[:20] if hasattr(result, 'trades') else []
        if trades:
            lines.append("\n## 近期交易记录")
            lines.append(f"\n| 日期 | 代码 | 名称 | 买入价 | 卖出价 | 收益率 |")
            lines.append(f"|------|------|------|--------|--------|--------|")
            for t in trades:
                lines.append(f"| {t.get('trade_date', '')} | {t.get('code', '')} | {t.get('name', '')} | {t.get('buy_price', 0):.2f} | {t.get('sell_price', 0):.2f} | {t.get('profit_pct', 0):.2f}% |")
        
        lines.append("\n## 策略评估")
        
        if result.win_rate >= 0.6:
            lines.append("\n**胜率评估**: 优秀 (≥60%)")
        elif result.win_rate >= 0.5:
            lines.append("\n**胜率评估**: 良好 (50%-60%)")
        else:
            lines.append("\n**胜率评估**: 需改进 (<50%)")
        
        if result.max_drawdown <= 8:
            lines.append("\n**风险控制**: 优秀 (最大回撤≤8%)")
        elif result.max_drawdown <= 15:
            lines.append("\n**风险控制**: 良好 (最大回撤8%-15%)")
        else:
            lines.append("\n**风险控制**: 需改进 (最大回撤>15%)")
        
        return "\n".join(lines)
    
    def save_report(self, report: str, report_type: str, filename: str = None) -> str:
        """
        保存报告到文件
        
        Args:
            report: 报告内容
            report_type: 报告类型
            filename: 文件名
        
        Returns:
            str: 文件路径
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{report_type}_{timestamp}.md"
        
        filepath = self.output_dir / filename
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)
        
        logger.info(f"报告已保存: {filepath}")
        return str(filepath)


history_report_generator = HistoryReportGenerator()
