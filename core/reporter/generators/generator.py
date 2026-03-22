#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告生成器 - 数据采集、处理、报告自动生成
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass
import json

from ..templates.base import ReportTemplate, OutputFormat
from ..templates.manager import TemplateManager
from .formatters import TextFormatter, MarkdownFormatter, JsonFormatter

logger = logging.getLogger(__name__)


@dataclass
class GeneratedReport:
    """生成的报告"""
    template_id: str
    template_name: str
    content: str
    output_format: OutputFormat
    generated_at: str
    data_source: Dict[str, Any]
    file_path: Optional[str] = None
    
    def save(self, file_path: str) -> bool:
        """保存报告到文件"""
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self.content)
            
            self.file_path = str(path)
            logger.info(f"报告已保存: {file_path}")
            return True
        except Exception as e:
            logger.error(f"保存报告失败: {e}")
            return False


class ReportGenerator:
    """报告生成器"""
    
    def __init__(
        self,
        template_manager: Optional[TemplateManager] = None,
        output_dir: str = "reports"
    ):
        """
        初始化报告生成器
        
        Args:
            template_manager: 模板管理器
            output_dir: 输出目录
        """
        self.template_manager = template_manager or TemplateManager()
        self.output_dir = Path(output_dir)
        self.formatters = {
            OutputFormat.TEXT: TextFormatter(),
            OutputFormat.MARKDOWN: MarkdownFormatter(),
            OutputFormat.JSON: JsonFormatter()
        }
        
        self._ensure_output_dir()
    
    def _ensure_output_dir(self):
        """确保输出目录存在"""
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(
        self,
        template_id: str,
        data: Dict[str, Any],
        output_format: Optional[OutputFormat] = None
    ) -> Optional[GeneratedReport]:
        """
        生成报告
        
        Args:
            template_id: 模板ID
            data: 报告数据
            output_format: 输出格式（可选，默认使用模板格式）
            
        Returns:
            生成的报告对象
        """
        template = self.template_manager.get_template(template_id)
        if not template:
            logger.error(f"模板不存在: {template_id}")
            return None
        
        processed_data = self._process_data(data, template)
        
        missing_keys = self._validate_data(processed_data, template)
        if missing_keys:
            logger.warning(f"缺少必要数据键: {missing_keys}")
        
        format_to_use = output_format or template.output_format
        
        try:
            raw_content = template.render(processed_data)
            
            formatter = self.formatters.get(format_to_use)
            if formatter:
                content = formatter.format(raw_content, processed_data)
            else:
                content = raw_content
            
            report = GeneratedReport(
                template_id=template_id,
                template_name=template.name,
                content=content,
                output_format=format_to_use,
                generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                data_source=processed_data
            )
            
            logger.info(f"生成报告: {template.name}")
            return report
            
        except Exception as e:
            logger.error(f"生成报告失败: {e}")
            return None
    
    def generate_and_save(
        self,
        template_id: str,
        data: Dict[str, Any],
        filename: Optional[str] = None,
        output_format: Optional[OutputFormat] = None
    ) -> Optional[GeneratedReport]:
        """
        生成并保存报告
        
        Args:
            template_id: 模板ID
            data: 报告数据
            filename: 文件名（可选）
            output_format: 输出格式
            
        Returns:
            生成的报告对象
        """
        report = self.generate(template_id, data, output_format)
        if not report:
            return None
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            ext = self._get_extension(report.output_format)
            filename = f"{template_id}_{timestamp}.{ext}"
        
        file_path = self.output_dir / filename
        report.save(str(file_path))
        
        return report
    
    def generate_batch(
        self,
        template_ids: List[str],
        data: Dict[str, Any]
    ) -> List[GeneratedReport]:
        """
        批量生成报告
        
        Args:
            template_ids: 模板ID列表
            data: 报告数据
            
        Returns:
            生成的报告列表
        """
        reports = []
        for template_id in template_ids:
            report = self.generate(template_id, data)
            if report:
                reports.append(report)
        return reports
    
    def _process_data(self, data: Dict[str, Any], template: ReportTemplate) -> Dict[str, Any]:
        """处理数据"""
        processed = data.copy()
        
        if "main_net_inflow" in data:
            processed["main_net_inflow_str"] = self._format_amount(data["main_net_inflow"])
        if "super_net_inflow" in data:
            processed["super_net_inflow_str"] = self._format_amount(data["super_net_inflow"])
        if "large_net_inflow" in data:
            processed["large_net_inflow_str"] = self._format_amount(data["large_net_inflow"])
        
        if "hot_sectors" in data:
            processed["hot_sectors_text"] = self._format_hot_sectors(data["hot_sectors"])
        
        if "hotspots" in data:
            processed["hotspots_text"] = self._format_hotspots(data["hotspots"])
        
        if "sector_ranking" in data:
            processed["sector_ranking_text"] = self._format_sector_ranking(data["sector_ranking"])
        
        if "risk_factors" in data:
            processed["risk_factors_text"] = self._format_risk_factors(data["risk_factors"])
        
        if "recommendations" in data:
            processed["recommendations_text"] = self._format_recommendations(data["recommendations"])
        
        return processed
    
    def _validate_data(self, data: Dict[str, Any], template: ReportTemplate) -> List[str]:
        """验证数据完整性"""
        required_keys = template.get_required_data_keys()
        missing = []
        
        for key in required_keys:
            if key not in data or data[key] is None:
                missing.append(key)
        
        return missing
    
    def _format_amount(self, amount: float) -> str:
        """格式化金额"""
        if abs(amount) >= 1e8:
            return f"{amount/1e8:.2f}亿"
        elif abs(amount) >= 1e4:
            return f"{amount/1e4:.2f}万"
        return f"{amount:.2f}"
    
    def _format_hot_sectors(self, sectors: List[Dict]) -> str:
        """格式化热点板块"""
        lines = []
        for i, sector in enumerate(sectors[:5], 1):
            name = sector.get("name", "未知")
            change = sector.get("change_percent", 0)
            flow = sector.get("net_inflow_str", "")
            lines.append(f"{i}. 【{name}】 {change:+.2f}% | {flow}")
        return "\n".join(lines) if lines else "暂无热点板块"
    
    def _format_hotspots(self, hotspots: List[Dict]) -> str:
        """格式化热点追踪"""
        lines = []
        for spot in hotspots[:10]:
            time_val = spot.get("time", "")
            sector = spot.get("sector", "")
            flow = spot.get("flow_str", "")
            direction = spot.get("direction", "")
            lines.append(f"- [{time_val}] {sector}: {direction}{flow}")
        return "\n".join(lines) if lines else "暂无热点数据"
    
    def _format_sector_ranking(self, ranking: List[Dict]) -> str:
        """格式化板块排名"""
        lines = []
        for i, item in enumerate(ranking[:10], 1):
            name = item.get("name", "")
            change = item.get("change_percent", 0)
            flow = item.get("net_inflow_str", "")
            lines.append(f"{i}. {name}: {change:+.2f}% | {flow}")
        return "\n".join(lines) if lines else "暂无板块数据"
    
    def _format_risk_factors(self, factors: List[Dict]) -> str:
        """格式化风险因子"""
        lines = []
        for factor in factors:
            name = factor.get("name", "")
            score = factor.get("score", 0)
            level = factor.get("level", "")
            desc = factor.get("description", "")
            lines.append(f"- **{name}**: {score:.2f} ({level}) - {desc}")
        return "\n".join(lines) if lines else "暂无风险因子"
    
    def _format_recommendations(self, recommendations: List[str]) -> str:
        """格式化建议"""
        if not recommendations:
            return "暂无建议"
        return "\n".join([f"- {r}" for r in recommendations])
    
    def _get_extension(self, output_format: OutputFormat) -> str:
        """获取文件扩展名"""
        extensions = {
            OutputFormat.TEXT: "txt",
            OutputFormat.MARKDOWN: "md",
            OutputFormat.HTML: "html",
            OutputFormat.JSON: "json",
            OutputFormat.PDF: "pdf"
        }
        return extensions.get(output_format, "txt")
    
    def generate_summary_report(self, analysis_data: Dict[str, Any], date: str = None) -> str:
        """生成摘要报告（简化版每日报告）
        
        Args:
            analysis_data: 分析数据字典
            date: 可选日期
            
        Returns:
            Markdown格式的摘要报告
        """
        return self.generate_daily_report(analysis_data, date)
    
    def generate_daily_report(self, analysis_data: Dict[str, Any], date: str = None) -> str:
        """生成每日行情分析报告（Markdown格式）
        
        Args:
            analysis_data: 分析数据字典
            date: 可选日期，默认从 analysis_data 或当前时间获取
        """
        report_date = date or analysis_data.get('date') or datetime.now().strftime('%Y-%m-%d')
        
        lines = []
        
        lines.append("# 📊 A股每日行情分析报告\n")
        lines.append(f"**日期**: {report_date}\n")
        lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        lines.append("\n---\n")
        
        lines.append("## 一、市场概况\n")
        # 优先使用扁平化数据，其次使用原始market数据
        market_data = analysis_data.get('market_flat', analysis_data.get('market', {}))
        lines.append(self._generate_market_summary(market_data))
        
        lines.append("## 二、热门板块\n")
        hot_sectors = analysis_data.get('hot_sectors', analysis_data.get('sector', {}).get('hot_sectors', []))
        lines.append(self._generate_hot_sectors_section(hot_sectors))
        
        lines.append("## 三、涨停分析\n")
        limit_up = analysis_data.get('limit_up', [])
        lines.append(self._generate_limit_up_section(limit_up))
        
        lines.append("## 四、资金流向\n")
        capital_flow = analysis_data.get('capital_flow', analysis_data.get('capital', {}))
        lines.append(self._generate_capital_flow_section(capital_flow))
        
        lines.append("## 五、操作建议\n")
        lines.append(self._generate_investment_advice(analysis_data))
        
        lines.append("\n---\n")
        lines.append("*本报告由股票分析专业版自动生成，仅供参考，不构成投资建议。*\n")
        
        return "".join(lines)
    
    def _generate_market_summary(self, market_data: Dict) -> str:
        """生成市场概况部分"""
        lines = []
        
        lines.append("\n### 1.1 指数表现\n")
        lines.append("| 指数 | 收盘价 | 涨跌幅 | 涨跌额 |\n")
        lines.append("|------|--------|--------|--------|\n")
        
        indices = [
            ('上证指数', 'sh', '000001'),
            ('深证成指', 'sz', '399001'),
            ('创业板指', 'cyb', '399006')
        ]
        
        # 支持扁平化数据格式
        for name, prefix, code in indices:
            close = market_data.get(f'{prefix}_close', 0)
            change_pct = market_data.get(f'{prefix}_change_percent', 0)
            change = market_data.get(f'{prefix}_change', 0)
            
            # 如果扁平化数据为空，尝试从index_analysis中获取
            if not close and 'index_analysis' in market_data:
                index_info = market_data['index_analysis'].get(name, {})
                close = index_info.get('price', 0)
                change_pct = index_info.get('change_percent', 0)
                change = close * change_pct / 100 if close and change_pct else 0
            
            if close:
                lines.append(f"| {name} | {close:.2f} | {change_pct:+.2f}% | {change:+.2f} |\n")
        
        lines.append("\n### 1.2 市场统计\n")
        
        # 支持多种数据格式
        stats = market_data.get('statistics', {})
        if not stats and 'market_breadth' in market_data:
            stats = market_data['market_breadth']
        
        if stats:
            up_count = stats.get('up_count', stats.get('up', 0))
            down_count = stats.get('down_count', stats.get('down', 0))
            limit_up_count = stats.get('limit_up_count', 0)
            limit_down_count = stats.get('limit_down_count', 0)
            
            lines.append(f"- 上涨家数: {up_count}\n")
            lines.append(f"- 下跌家数: {down_count}\n")
            lines.append(f"- 涨停家数: {limit_up_count}\n")
            lines.append(f"- 跌停家数: {limit_down_count}\n")
        
        return "".join(lines)
    
    def _generate_hot_sectors_section(self, hot_sectors: List[Dict]) -> str:
        """生成热门板块部分"""
        lines = []
        
        if not hot_sectors:
            lines.append("\n暂无热门板块数据\n")
            return "".join(lines)
        
        lines.append("\n| 排名 | 板块名称 | 涨跌幅 | 资金净流入 | 综合评分 | 核心逻辑 |\n")
        lines.append("|------|----------|--------|------------|----------|----------|\n")
        
        for i, sector in enumerate(hot_sectors[:10], 1):
            name = sector.get('板块名称', sector.get('name', ''))
            change = sector.get('涨跌幅', sector.get('change_percent', 0))
            flow = sector.get('资金净流入', sector.get('net_inflow', 0))
            score = sector.get('综合评分', 0)
            logic = sector.get('核心逻辑', '')
            
            flow_str = self._format_amount(flow) if flow else '-'
            lines.append(f"| {i} | {name} | {change:+.2f}% | {flow_str} | {score:.1f} | {logic} |\n")
        
        lines.append("\n### 板块联动分析\n")
        for sector in hot_sectors[:3]:
            linked = sector.get('联动板块', [])
            if linked:
                lines.append(f"- **{sector.get('板块名称', '')}**: 联动板块 {', '.join(linked[:3])}\n")
        
        return "".join(lines)
    
    def _generate_limit_up_section(self, limit_up_data: List[Dict]) -> str:
        """生成涨停分析部分"""
        lines = []
        
        if not limit_up_data:
            lines.append("\n今日无涨停个股\n")
            return "".join(lines)
        
        lines.append(f"\n今日涨停个股共 **{len(limit_up_data)}** 只\n")
        
        lines.append("\n| 代码 | 名称 | 涨停时间 | 封单额 | 换手率 | 风险等级 |\n")
        lines.append("|------|------|----------|--------|--------|----------|\n")
        
        for stock in limit_up_data[:20]:
            code = stock.get('代码', '')
            name = stock.get('名称', '')
            time_val = stock.get('涨停时间', '-')
            seal = stock.get('封单额', 0)
            turnover = stock.get('换手率', 0)
            risk = stock.get('风险等级', '-')
            
            seal_str = self._format_amount(seal) if seal else '-'
            turnover_str = f"{turnover:.2f}%" if turnover else '-'
            lines.append(f"| {code} | {name} | {time_val} | {seal_str} | {turnover_str} | {risk} |\n")
        
        lines.append("\n### 涨停原因分类\n")
        reason_stats = {}
        for stock in limit_up_data:
            reason = stock.get('涨停原因', '其他')
            reason_stats[reason] = reason_stats.get(reason, 0) + 1
        
        for reason, count in sorted(reason_stats.items(), key=lambda x: x[1], reverse=True)[:5]:
            lines.append(f"- {reason}: {count}只\n")
        
        return "".join(lines)
    
    def _generate_capital_flow_section(self, capital_data: Dict) -> str:
        """生成资金流向部分"""
        lines = []
        
        lines.append("\n### 4.1 大盘资金流向\n")
        
        flow_items = [
            ('主力净流入', 'main_net_inflow'),
            ('超大单净流入', 'super_net_inflow'),
            ('大单净流入', 'large_net_inflow'),
            ('中单净流入', 'medium_net_inflow'),
            ('小单净流入', 'small_net_inflow')
        ]
        
        for name, key in flow_items:
            value = capital_data.get(key, 0)
            if value:
                lines.append(f"- {name}: {self._format_amount(value)}\n")
        
        lines.append("\n### 4.2 资金流入TOP5\n")
        leaders = capital_data.get('capital_leaders', [])
        if leaders:
            lines.append("| 股票 | 净流入金额 |\n")
            lines.append("|------|------------|\n")
            for stock in leaders[:5]:
                lines.append(f"| {stock.get('名称', '')} | {stock.get('net_inflow_str', '')} |\n")
        
        return "".join(lines)
    
    def _generate_investment_advice(self, analysis_data: Dict) -> str:
        """生成投资建议"""
        lines = []
        
        lines.append("\n### 5.1 市场研判\n")
        hot_sectors = analysis_data.get('hot_sectors', [])
        limit_up = analysis_data.get('limit_up', [])
        
        if hot_sectors:
            top_sector = hot_sectors[0]
            change = top_sector.get('涨跌幅', top_sector.get('change_percent', 0))
            if change > 2:
                lines.append("- 市场情绪偏暖，热点板块活跃，可适度参与\n")
            elif change < -2:
                lines.append("- 市场情绪谨慎，注意风险控制，建议观望\n")
            else:
                lines.append("- 市场震荡整理，精选个股操作\n")
        
        lines.append("\n### 5.2 关注方向\n")
        if hot_sectors:
            for sector in hot_sectors[:3]:
                name = sector.get('板块名称', sector.get('name', ''))
                logic = sector.get('核心逻辑', '')
                lines.append(f"- **{name}**: {logic}\n")
        
        lines.append("\n### 5.3 风险提示\n")
        lines.append("- 本报告仅供参考，不构成投资建议\n")
        lines.append("- 股市有风险，投资需谨慎\n")
        lines.append("- 请根据自身风险承受能力理性投资\n")
        
        return "".join(lines)
    
    def generate_30min_report(self, analysis_data: Dict[str, Any], date: str = None) -> str:
        """生成30分钟资金热点快报
        
        Args:
            analysis_data: 分析数据字典，包含市场数据、板块数据、资金流向等
            date: 可选日期字符串
            
        Returns:
            Markdown格式的30分钟快报
        """
        now = datetime.now()
        report_time = now.strftime('%Y-%m-%d %H:%M:%S')
        report_date = date or now.strftime('%Y-%m-%d')
        
        lines = []
        lines.append("# ⚡ 30分钟资金热点快报\n\n")
        lines.append(f"**生成时间**: {report_time}\n\n")
        lines.append("---\n\n")
        
        lines.append("## 📊 市场概况\n\n")
        market = analysis_data.get('market', {})
        if market:
            sh_close = market.get('sh_close', market.get('close', 0))
            sh_change = market.get('sh_change_percent', market.get('change_percent', 0))
            lines.append(f"- **上证指数**: {sh_close:.2f} ({sh_change:+.2f}%)\n")
            
            sz_close = market.get('sz_close', 0)
            sz_change = market.get('sz_change_percent', 0)
            if sz_close:
                lines.append(f"- **深证成指**: {sz_close:.2f} ({sz_change:+.2f}%)\n")
            
            cyb_close = market.get('cyb_close', 0)
            cyb_change = market.get('cyb_change_percent', 0)
            if cyb_close:
                lines.append(f"- **创业板指**: {cyb_close:.2f} ({cyb_change:+.2f}%)\n")
        else:
            lines.append("- 暂无市场数据\n")
        
        lines.append("\n## 🔥 资金热点\n\n")
        hot_sectors = analysis_data.get('hot_sectors', [])
        if hot_sectors:
            lines.append("| 排名 | 板块 | 涨跌幅 | 资金净流入 | 状态 |\n")
            lines.append("|------|------|--------|------------|------|\n")
            for i, sector in enumerate(hot_sectors[:5], 1):
                name = sector.get('板块名称', sector.get('name', ''))
                change = sector.get('涨跌幅', sector.get('change_percent', 0))
                flow = sector.get('资金净流入', sector.get('net_inflow', 0))
                flow_str = self._format_amount(flow) if flow else '-'
                status = "🔥" if change > 2 else ("❄️" if change < -2 else "➡️")
                lines.append(f"| {i} | {name} | {change:+.2f}% | {flow_str} | {status} |\n")
        else:
            lines.append("暂无热点板块数据\n")
        
        lines.append("\n## 💰 资金流向\n\n")
        capital_flow = analysis_data.get('capital_flow', {})
        if capital_flow:
            main_flow = capital_flow.get('main_net_inflow', 0)
            super_flow = capital_flow.get('super_net_inflow', 0)
            large_flow = capital_flow.get('large_net_inflow', 0)
            
            lines.append(f"- **主力净流入**: {self._format_amount(main_flow)}\n")
            lines.append(f"- **超大单净流入**: {self._format_amount(super_flow)}\n")
            lines.append(f"- **大单净流入**: {self._format_amount(large_flow)}\n")
        else:
            lines.append("暂无资金流向数据\n")
        
        lines.append("\n## 📈 异动个股\n\n")
        limit_up = analysis_data.get('limit_up', [])
        if limit_up:
            lines.append(f"涨停个股: **{len(limit_up)}** 只\n\n")
            lines.append("| 代码 | 名称 | 涨幅 | 涨停时间 |\n")
            lines.append("|------|------|------|----------|\n")
            for stock in limit_up[:5]:
                code = stock.get('代码', stock.get('code', ''))
                name = stock.get('名称', stock.get('name', ''))
                change = stock.get('涨跌幅', stock.get('change_percent', 0))
                time_val = stock.get('涨停时间', stock.get('limit_up_time', '-'))
                lines.append(f"| {code} | {name} | {change:+.2f}% | {time_val} |\n")
        else:
            lines.append("暂无涨停个股\n")
        
        lines.append("\n---\n\n")
        lines.append("*本快报由股票分析专业版自动生成，仅供参考。*\n")
        
        return "".join(lines)
    
    def generate_midday_report(self, analysis_data: Dict[str, Any], date: str = None) -> str:
        """生成盘中资金热点分析报告
        
        Args:
            analysis_data: 分析数据字典，包含市场数据、板块数据、资金流向等
            date: 可选日期字符串
            
        Returns:
            Markdown格式的盘中报告
        """
        now = datetime.now()
        report_date = date or now.strftime('%Y-%m-%d')
        report_time = now.strftime('%H:%M:%S')
        
        lines = []
        lines.append("# 📊 盘中资金热点分析报告\n\n")
        lines.append(f"**日期**: {report_date}\n")
        lines.append(f"**时间**: {report_time}\n\n")
        lines.append("---\n\n")
        
        lines.append("## 一、市场概况\n\n")
        market = analysis_data.get('market', {})
        if market:
            lines.append("### 1.1 指数表现\n\n")
            lines.append("| 指数 | 最新价 | 涨跌幅 | 涨跌额 |\n")
            lines.append("|------|--------|--------|--------|\n")
            
            indices_data = [
                ('上证指数', 'sh', market.get('sh_close', market.get('close', 0)), 
                 market.get('sh_change_percent', market.get('change_percent', 0)),
                 market.get('sh_change', market.get('change', 0))),
                ('深证成指', 'sz', market.get('sz_close', 0),
                 market.get('sz_change_percent', 0), market.get('sz_change', 0)),
                ('创业板指', 'cyb', market.get('cyb_close', 0),
                 market.get('cyb_change_percent', 0), market.get('cyb_change', 0))
            ]
            
            for name, prefix, close, change_pct, change in indices_data:
                if close:
                    lines.append(f"| {name} | {close:.2f} | {change_pct:+.2f}% | {change:+.2f} |\n")
            
            lines.append("\n### 1.2 市场统计\n\n")
            stats = market.get('statistics', {})
            up_count = stats.get('up_count', market.get('up_count', 0))
            down_count = stats.get('down_count', market.get('down_count', 0))
            lines.append(f"- 上涨家数: {up_count}\n")
            lines.append(f"- 下跌家数: {down_count}\n")
        else:
            lines.append("暂无市场数据\n")
        
        lines.append("\n## 二、板块资金动向\n\n")
        hot_sectors = analysis_data.get('hot_sectors', [])
        if hot_sectors:
            lines.append("### 2.1 热门板块TOP10\n\n")
            lines.append("| 排名 | 板块名称 | 涨跌幅 | 资金净流入 | 换手率 |\n")
            lines.append("|------|----------|--------|------------|--------|\n")
            
            for i, sector in enumerate(hot_sectors[:10], 1):
                name = sector.get('板块名称', sector.get('name', ''))
                change = sector.get('涨跌幅', sector.get('change_percent', 0))
                flow = sector.get('资金净流入', sector.get('net_inflow', 0))
                turnover = sector.get('换手率', 0)
                flow_str = self._format_amount(flow) if flow else '-'
                lines.append(f"| {i} | {name} | {change:+.2f}% | {flow_str} | {turnover:.2f}% |\n")
            
            lines.append("\n### 2.2 板块轮动分析\n\n")
            if hot_sectors:
                top_3 = hot_sectors[:3]
                for sector in top_3:
                    name = sector.get('板块名称', sector.get('name', ''))
                    change = sector.get('涨跌幅', sector.get('change_percent', 0))
                    flow = sector.get('资金净流入', sector.get('net_inflow', 0))
                    flow_str = self._format_amount(flow) if flow else '持平'
                    direction = "流入" if flow > 0 else ("流出" if flow < 0 else "持平")
                    lines.append(f"- **{name}**: 涨幅{change:+.2f}%, 资金{direction}{flow_str}\n")
        else:
            lines.append("暂无板块数据\n")
        
        lines.append("\n## 三、资金流向分析\n\n")
        capital_flow = analysis_data.get('capital_flow', {})
        if capital_flow:
            lines.append("### 3.1 大盘资金\n\n")
            
            flow_items = [
                ('主力净流入', 'main_net_inflow'),
                ('超大单净流入', 'super_net_inflow'),
                ('大单净流入', 'large_net_inflow'),
                ('中单净流入', 'medium_net_inflow'),
                ('小单净流入', 'small_net_inflow')
            ]
            
            for name, key in flow_items:
                value = capital_flow.get(key, 0)
                if value:
                    direction = "📈" if value > 0 else "📉"
                    lines.append(f"- {direction} **{name}**: {self._format_amount(value)}\n")
            
            lines.append("\n### 3.2 资金异动个股\n\n")
            capital_leaders = capital_flow.get('capital_leaders', [])
            if capital_leaders:
                lines.append("| 股票 | 净流入 | 涨跌幅 |\n")
                lines.append("|------|--------|--------|\n")
                for stock in capital_leaders[:5]:
                    name = stock.get('名称', stock.get('name', ''))
                    flow_str = stock.get('net_inflow_str', '-')
                    change = stock.get('涨跌幅', stock.get('change_percent', 0))
                    lines.append(f"| {name} | {flow_str} | {change:+.2f}% |\n")
            else:
                lines.append("暂无资金异动个股数据\n")
        else:
            lines.append("暂无资金流向数据\n")
        
        lines.append("\n## 四、涨停股分析\n\n")
        limit_up = analysis_data.get('limit_up', [])
        if limit_up:
            lines.append(f"今日涨停: **{len(limit_up)}** 只\n\n")
            lines.append("| 代码 | 名称 | 涨停时间 | 封单额 | 换手率 |\n")
            lines.append("|------|------|----------|--------|--------|\n")
            for stock in limit_up[:10]:
                code = stock.get('代码', stock.get('code', ''))
                name = stock.get('名称', stock.get('name', ''))
                time_val = stock.get('涨停时间', stock.get('limit_up_time', '-'))
                seal = stock.get('封单额', 0)
                turnover = stock.get('换手率', 0)
                seal_str = self._format_amount(seal) if seal else '-'
                lines.append(f"| {code} | {name} | {time_val} | {seal_str} | {turnover:.2f}% |\n")
        else:
            lines.append("暂无涨停个股\n")
        
        lines.append("\n## 五、盘中建议\n\n")
        if hot_sectors and capital_flow:
            top_sector = hot_sectors[0] if hot_sectors else {}
            main_flow = capital_flow.get('main_net_inflow', 0)
            
            lines.append("### 5.1 市场研判\n\n")
            if main_flow > 0:
                lines.append("- 💰 主力资金净流入，市场情绪偏暖\n")
            else:
                lines.append("- ⚠️ 主力资金净流出，注意风险控制\n")
            
            if top_sector:
                name = top_sector.get('板块名称', top_sector.get('name', ''))
                change = top_sector.get('涨跌幅', top_sector.get('change_percent', 0))
                lines.append(f"- 🔥 领涨板块: {name} ({change:+.2f}%)\n")
            
            lines.append("\n### 5.2 关注方向\n\n")
            for sector in hot_sectors[:3]:
                name = sector.get('板块名称', sector.get('name', ''))
                flow = sector.get('资金净流入', sector.get('net_inflow', 0))
                if flow > 0:
                    lines.append(f"- ✅ {name}: 资金持续流入\n")
        else:
            lines.append("数据不完整，暂无建议\n")
        
        lines.append("\n---\n\n")
        lines.append("*本报告由股票分析专业版自动生成，仅供参考，不构成投资建议。*\n")
        
        return "".join(lines)
