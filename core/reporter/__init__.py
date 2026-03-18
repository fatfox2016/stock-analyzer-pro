#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告系统模块 - 模板、生成器、通知推送
"""

from .templates import TemplateManager, ReportTemplate, TemplateType
from .generators import ReportGenerator
from .notifier import Notifier, NotificationChannel, NotificationManager

__all__ = [
    'TemplateManager',
    'ReportTemplate', 
    'TemplateType',
    'ReportGenerator',
    'Notifier',
    'NotificationChannel',
    'NotificationManager'
]


class ReportSystemConfig:
    """报告系统配置"""
    
    def __init__(
        self,
        output_dir: str = "reports",
        templates_dir: str = "templates",
        config_dir: str = "config/notifications",
        auto_notify: bool = True,
        default_channels = None
    ):
        self.output_dir = output_dir
        self.templates_dir = templates_dir
        self.config_dir = config_dir
        self.auto_notify = auto_notify
        self.default_channels = default_channels or [NotificationChannel.SYSTEM]


class ReportSystem:
    """报告系统 - 统一入口"""
    
    def __init__(self, config: ReportSystemConfig = None):
        self.config = config or ReportSystemConfig()
        
        self.template_manager = TemplateManager(
            templates_dir=self.config.templates_dir
        )
        
        self.generator = ReportGenerator(
            template_manager=self.template_manager,
            output_dir=self.config.output_dir
        )
        
        self.notifier = Notifier()
        self.notification_manager = NotificationManager(
            notifier=self.notifier,
            config_dir=self.config.config_dir
        )
        
        self._register_default_notifiers()
    
    def _register_default_notifiers(self):
        from .notifier.notifier import SystemNotifier
        self.notifier.register_notifier(
            NotificationChannel.SYSTEM,
            SystemNotifier()
        )
    
    def generate_report(
        self,
        template_id: str,
        data: dict,
        save: bool = True,
        notify: bool = False
    ) -> dict:
        """生成报告"""
        result = {
            "success": False,
            "template_id": template_id,
            "report": None,
            "file_path": None
        }
        
        if save:
            report = self.generator.generate_and_save(template_id, data)
        else:
            report = self.generator.generate(template_id, data)
        
        if report:
            result["success"] = True
            result["report"] = {
                "template_name": report.template_name,
                "generated_at": report.generated_at
            }
            result["file_path"] = report.file_path
        
        return result
    
    def generate_daily_report(self, data: dict) -> dict:
        """生成每日报告"""
        return self.generate_report("market_daily_builtin", data, save=True, notify=True)
    
    def generate_30min_report(self, data: dict) -> dict:
        """生成30分钟快报"""
        return self.generate_report("capital_30min_builtin", data, save=True, notify=True)
    
    def list_templates(self) -> list:
        """列出所有模板"""
        return self.template_manager.list_templates()
    
    def get_system_status(self) -> dict:
        """获取系统状态"""
        return {
            "templates_count": len(self.template_manager.templates),
            "notifiers_registered": list(self.notifier.notifiers.keys()),
            "output_dir": str(self.generator.output_dir)
        }


def create_report_system(
    output_dir: str = "reports",
    templates_dir: str = "templates",
    auto_notify: bool = True
) -> ReportSystem:
    """创建报告系统实例"""
    config = ReportSystemConfig(
        output_dir=output_dir,
        templates_dir=templates_dir,
        auto_notify=auto_notify
    )
    return ReportSystem(config)
