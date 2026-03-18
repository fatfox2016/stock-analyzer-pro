#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告格式化器 - 支持多种输出格式
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
import json


class BaseFormatter(ABC):
    """格式化器基类"""
    
    @abstractmethod
    def format(self, content: str, data: Dict[str, Any]) -> str:
        """
        格式化内容
        
        Args:
            content: 原始内容
            data: 数据字典
            
        Returns:
            格式化后的内容
        """
        pass


class TextFormatter(BaseFormatter):
    """文本格式化器"""
    
    def format(self, content: str, data: Dict[str, Any]) -> str:
        """格式化为纯文本"""
        text = content.replace("# ", "").replace("## ", "")
        text = text.replace("**", "").replace("*", "")
        text = text.replace("\n\n", "\n")
        return text


class MarkdownFormatter(BaseFormatter):
    """Markdown格式化器"""
    
    def format(self, content: str, data: Dict[str, Any]) -> str:
        """格式化为Markdown"""
        return content


class JsonFormatter(BaseFormatter):
    """JSON格式化器"""
    
    def format(self, content: str, data: Dict[str, Any]) -> str:
        """格式化为JSON"""
        result = {
            "content": content,
            "data": data
        }
        return json.dumps(result, ensure_ascii=False, indent=2)


class HtmlFormatter(BaseFormatter):
    """HTML格式化器"""
    
    def format(self, content: str, data: Dict[str, Any]) -> str:
        """格式化为HTML"""
        html_content = content.replace("\n", "<br>\n")
        html_content = html_content.replace("# ", "<h1>").replace("\n", "</h1>\n", 1)
        html_content = html_content.replace("## ", "<h2>").replace("\n", "</h2>\n")
        html_content = html_content.replace("**", "<strong>", 1).replace("**", "</strong>")
        
        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>股票分析报告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; }}
        h2 {{ color: #666; }}
    </style>
</head>
<body>
{html_content}
</body>
</html>"""
