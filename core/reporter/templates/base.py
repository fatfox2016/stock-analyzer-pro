#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告模板基础类 - 定义模板类型和基础结构
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime
import json


class TemplateType(Enum):
    """模板类型"""
    MARKET_DAILY = "每日市场报告"
    MARKET_MIDDAY = "盘中报告"
    CAPITAL_30MIN = "30分钟资金快报"
    SECTOR_ANALYSIS = "板块分析报告"
    STOCK_ANALYSIS = "个股分析报告"
    RISK_ASSESSMENT = "风险评估报告"
    PORTFOLIO_SUMMARY = "投资组合报告"
    CUSTOM = "自定义报告"


class OutputFormat(Enum):
    """输出格式"""
    TEXT = "text"
    MARKDOWN = "markdown"
    HTML = "html"
    JSON = "json"
    PDF = "pdf"


@dataclass
class TemplateSection:
    """模板章节"""
    name: str
    title: str
    content_template: str
    data_keys: List[str] = field(default_factory=list)
    required: bool = True
    order: int = 0
    
    def render(self, data: Dict[str, Any]) -> str:
        """渲染章节内容"""
        try:
            return self.content_template.format(**data)
        except KeyError as e:
            if self.required:
                raise ValueError(f"缺少必要数据键: {e}")
            return ""


@dataclass
class ReportTemplate:
    """报告模板"""
    id: str
    name: str
    template_type: TemplateType
    description: str = ""
    sections: List[TemplateSection] = field(default_factory=list)
    output_format: OutputFormat = OutputFormat.MARKDOWN
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    updated_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_section(self, section: TemplateSection):
        """添加章节"""
        section.order = len(self.sections)
        self.sections.append(section)
        self.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def remove_section(self, section_name: str) -> bool:
        """移除章节"""
        for i, section in enumerate(self.sections):
            if section.name == section_name:
                self.sections.pop(i)
                self.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                return True
        return False
    
    def get_section(self, section_name: str) -> Optional[TemplateSection]:
        """获取章节"""
        for section in self.sections:
            if section.name == section_name:
                return section
        return None
    
    def get_required_data_keys(self) -> List[str]:
        """获取所有必需的数据键"""
        keys = set()
        for section in self.sections:
            if section.required:
                keys.update(section.data_keys)
        return list(keys)
    
    def render(self, data: Dict[str, Any]) -> str:
        """渲染完整报告"""
        sorted_sections = sorted(self.sections, key=lambda s: s.order)
        rendered_sections = []
        
        for section in sorted_sections:
            try:
                content = section.render(data)
                if content:
                    rendered_sections.append(f"## {section.title}\n\n{content}")
            except ValueError as e:
                raise e
        
        header = self._render_header(data)
        footer = self._render_footer(data)
        
        return f"{header}\n\n" + "\n\n".join(rendered_sections) + f"\n\n{footer}"
    
    def _render_header(self, data: Dict[str, Any]) -> str:
        """渲染报告头部"""
        return f"# {self.name}\n\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    
    def _render_footer(self, data: Dict[str, Any]) -> str:
        """渲染报告尾部"""
        return "---\n\n*本报告由股票分析专业版自动生成，仅供参考，不构成投资建议。*"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "template_type": self.template_type.value,
            "description": self.description,
            "sections": [
                {
                    "name": s.name,
                    "title": s.title,
                    "content_template": s.content_template,
                    "data_keys": s.data_keys,
                    "required": s.required,
                    "order": s.order
                }
                for s in self.sections
            ],
            "output_format": self.output_format.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ReportTemplate':
        """从字典创建模板"""
        template = cls(
            id=data["id"],
            name=data["name"],
            template_type=TemplateType(data["template_type"]),
            description=data.get("description", ""),
            output_format=OutputFormat(data.get("output_format", "markdown")),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
            metadata=data.get("metadata", {})
        )
        
        for section_data in data.get("sections", []):
            section = TemplateSection(
                name=section_data["name"],
                title=section_data["title"],
                content_template=section_data["content_template"],
                data_keys=section_data.get("data_keys", []),
                required=section_data.get("required", True),
                order=section_data.get("order", 0)
            )
            template.sections.append(section)
        
        return template
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'ReportTemplate':
        """从JSON字符串创建模板"""
        return cls.from_dict(json.loads(json_str))
