#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告生成器模块 - 数据采集、处理、报告自动生成
"""

from .generator import ReportGenerator
from .formatters import TextFormatter, MarkdownFormatter, JsonFormatter

__all__ = ['ReportGenerator', 'TextFormatter', 'MarkdownFormatter', 'JsonFormatter']
