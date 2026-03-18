#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模板管理器 - 模板的创建、编辑、保存和管理
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

from .base import ReportTemplate, TemplateType, TemplateSection, OutputFormat

logger = logging.getLogger(__name__)


class TemplateManager:
    """模板管理器"""
    
    DEFAULT_TEMPLATES_DIR = "templates"
    
    def __init__(self, templates_dir: Optional[str] = None):
        """
        初始化模板管理器
        
        Args:
            templates_dir: 模板存储目录
        """
        self.templates_dir = Path(templates_dir or self.DEFAULT_TEMPLATES_DIR)
        self.templates: Dict[str, ReportTemplate] = {}
        self._ensure_dir()
        self._load_builtin_templates()
        self._load_custom_templates()
    
    def _ensure_dir(self):
        """确保模板目录存在"""
        self.templates_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_builtin_templates(self):
        """加载内置模板"""
        builtin_templates = [
            self._create_market_daily_template(),
            self._create_capital_30min_template(),
            self._create_sector_analysis_template(),
            self._create_risk_assessment_template()
        ]
        
        for template in builtin_templates:
            self.templates[template.id] = template
    
    def _load_custom_templates(self):
        """加载自定义模板"""
        for template_file in self.templates_dir.glob("*.json"):
            try:
                with open(template_file, 'r', encoding='utf-8') as f:
                    template_data = json.load(f)
                    template = ReportTemplate.from_dict(template_data)
                    self.templates[template.id] = template
                    logger.info(f"加载自定义模板: {template.name}")
            except Exception as e:
                logger.error(f"加载模板文件 {template_file} 失败: {e}")
    
    def create_template(
        self,
        name: str,
        template_type: TemplateType,
        description: str = "",
        sections: Optional[List[TemplateSection]] = None,
        output_format: OutputFormat = OutputFormat.MARKDOWN
    ) -> ReportTemplate:
        """
        创建新模板
        
        Args:
            name: 模板名称
            template_type: 模板类型
            description: 模板描述
            sections: 章节列表
            output_format: 输出格式
            
        Returns:
            创建的模板
        """
        template_id = f"{template_type.name.lower()}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        template = ReportTemplate(
            id=template_id,
            name=name,
            template_type=template_type,
            description=description,
            sections=sections or [],
            output_format=output_format
        )
        
        self.templates[template_id] = template
        logger.info(f"创建模板: {name} ({template_id})")
        
        return template
    
    def get_template(self, template_id: str) -> Optional[ReportTemplate]:
        """
        获取模板
        
        Args:
            template_id: 模板ID
            
        Returns:
            模板对象，不存在则返回None
        """
        return self.templates.get(template_id)
    
    def get_templates_by_type(self, template_type: TemplateType) -> List[ReportTemplate]:
        """
        按类型获取模板
        
        Args:
            template_type: 模板类型
            
        Returns:
            模板列表
        """
        return [t for t in self.templates.values() if t.template_type == template_type]
    
    def list_templates(self) -> List[Dict[str, Any]]:
        """
        列出所有模板
        
        Returns:
            模板信息列表
        """
        return [
            {
                "id": t.id,
                "name": t.name,
                "type": t.template_type.value,
                "description": t.description,
                "sections_count": len(t.sections),
                "updated_at": t.updated_at
            }
            for t in self.templates.values()
        ]
    
    def update_template(self, template_id: str, updates: Dict[str, Any]) -> Optional[ReportTemplate]:
        """
        更新模板
        
        Args:
            template_id: 模板ID
            updates: 更新内容
            
        Returns:
            更新后的模板
        """
        template = self.templates.get(template_id)
        if not template:
            return None
        
        if "name" in updates:
            template.name = updates["name"]
        if "description" in updates:
            template.description = updates["description"]
        if "output_format" in updates:
            template.output_format = OutputFormat(updates["output_format"])
        if "metadata" in updates:
            template.metadata.update(updates["metadata"])
        
        template.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        logger.info(f"更新模板: {template.name} ({template_id})")
        return template
    
    def delete_template(self, template_id: str) -> bool:
        """
        删除模板
        
        Args:
            template_id: 模板ID
            
        Returns:
            是否删除成功
        """
        template = self.templates.get(template_id)
        if not template:
            return False
        
        del self.templates[template_id]
        
        template_file = self.templates_dir / f"{template_id}.json"
        if template_file.exists():
            template_file.unlink()
        
        logger.info(f"删除模板: {template.name} ({template_id})")
        return True
    
    def save_template(self, template_id: str) -> bool:
        """
        保存模板到文件
        
        Args:
            template_id: 模板ID
            
        Returns:
            是否保存成功
        """
        template = self.templates.get(template_id)
        if not template:
            return False
        
        try:
            template_file = self.templates_dir / f"{template_id}.json"
            with open(template_file, 'w', encoding='utf-8') as f:
                json.dump(template.to_dict(), f, ensure_ascii=False, indent=2)
            
            logger.info(f"保存模板: {template.name} -> {template_file}")
            return True
        except Exception as e:
            logger.error(f"保存模板失败: {e}")
            return False
    
    def save_all_templates(self):
        """保存所有模板"""
        for template_id in self.templates:
            self.save_template(template_id)
    
    def _create_market_daily_template(self) -> ReportTemplate:
        """创建每日市场报告模板"""
        template = ReportTemplate(
            id="market_daily_builtin",
            name="每日市场报告",
            template_type=TemplateType.MARKET_DAILY,
            description="每日市场行情总结报告"
        )
        
        template.add_section(TemplateSection(
            name="market_overview",
            title="市场概况",
            content_template="上证指数: {index_sh_close:.2f} ({index_sh_change:+.2f}%)\n深证成指: {index_sz_close:.2f} ({index_sz_change:+.2f}%)\n创业板指: {index_cy_close:.2f} ({index_cy_change:+.2f}%)",
            data_keys=["index_sh_close", "index_sh_change", "index_sz_close", "index_sz_change", "index_cy_close", "index_cy_change"],
            required=True
        ))
        
        template.add_section(TemplateSection(
            name="capital_flow",
            title="资金流向",
            content_template="主力净流入: {main_net_inflow_str}\n超大单净流入: {super_net_inflow_str}\n大单净流入: {large_net_inflow_str}",
            data_keys=["main_net_inflow_str", "super_net_inflow_str", "large_net_inflow_str"],
            required=True
        ))
        
        template.add_section(TemplateSection(
            name="hot_sectors",
            title="热点板块",
            content_template="{hot_sectors_text}",
            data_keys=["hot_sectors_text"],
            required=False
        ))
        
        return template
    
    def _create_capital_30min_template(self) -> ReportTemplate:
        """创建30分钟资金快报模板"""
        template = ReportTemplate(
            id="capital_30min_builtin",
            name="30分钟资金快报",
            template_type=TemplateType.CAPITAL_30MIN,
            description="30分钟资金热点监控快报"
        )
        
        template.add_section(TemplateSection(
            name="summary",
            title="资金摘要",
            content_template="时间段: {time_range}\n主力资金: {main_flow_str}\n市场状态: {market_status}",
            data_keys=["time_range", "main_flow_str", "market_status"],
            required=True
        ))
        
        template.add_section(TemplateSection(
            name="hotspots",
            title="热点追踪",
            content_template="{hotspots_text}",
            data_keys=["hotspots_text"],
            required=True
        ))
        
        return template
    
    def _create_sector_analysis_template(self) -> ReportTemplate:
        """创建板块分析报告模板"""
        template = ReportTemplate(
            id="sector_analysis_builtin",
            name="板块分析报告",
            template_type=TemplateType.SECTOR_ANALYSIS,
            description="板块轮动和资金流向分析报告"
        )
        
        template.add_section(TemplateSection(
            name="sector_ranking",
            title="板块排名",
            content_template="{sector_ranking_text}",
            data_keys=["sector_ranking_text"],
            required=True
        ))
        
        template.add_section(TemplateSection(
            name="capital_analysis",
            title="资金分析",
            content_template="{capital_analysis_text}",
            data_keys=["capital_analysis_text"],
            required=True
        ))
        
        template.add_section(TemplateSection(
            name="rotation_analysis",
            title="轮动分析",
            content_template="{rotation_text}",
            data_keys=["rotation_text"],
            required=False
        ))
        
        return template
    
    def _create_risk_assessment_template(self) -> ReportTemplate:
        """创建风险评估报告模板"""
        template = ReportTemplate(
            id="risk_assessment_builtin",
            name="风险评估报告",
            template_type=TemplateType.RISK_ASSESSMENT,
            description="8维风险评估报告"
        )
        
        template.add_section(TemplateSection(
            name="risk_summary",
            title="风险摘要",
            content_template="综合风险评分: {overall_score:.2f}\n风险等级: {overall_level}\n评估时间: {timestamp}",
            data_keys=["overall_score", "overall_level", "timestamp"],
            required=True
        ))
        
        template.add_section(TemplateSection(
            name="risk_factors",
            title="风险因子",
            content_template="{risk_factors_text}",
            data_keys=["risk_factors_text"],
            required=True
        ))
        
        template.add_section(TemplateSection(
            name="recommendations",
            title="风险建议",
            content_template="{recommendations_text}",
            data_keys=["recommendations_text"],
            required=False
        ))
        
        return template
