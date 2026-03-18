#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通知管理器 - 通知模板配置、推送触发条件设置和推送记录管理
"""

import logging
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path

from .notifier import Notifier, NotificationChannel, NotificationPriority, NotificationMessage

logger = logging.getLogger(__name__)


@dataclass
class NotificationTemplate:
    """通知模板"""
    id: str
    name: str
    title_template: str
    content_template: str
    channel: NotificationChannel
    priority: NotificationPriority = NotificationPriority.NORMAL
    enabled: bool = True
    triggers: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def render(self, data: Dict[str, Any]) -> tuple:
        """渲染模板"""
        try:
            title = self.title_template.format(**data)
            content = self.content_template.format(**data)
            return title, content
        except KeyError as e:
            logger.error(f"模板渲染失败，缺少数据键: {e}")
            return self.title_template, self.content_template
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "title_template": self.title_template,
            "content_template": self.content_template,
            "channel": self.channel.value,
            "priority": self.priority.value,
            "enabled": self.enabled,
            "triggers": self.triggers,
            "metadata": self.metadata
        }


@dataclass
class TriggerCondition:
    """触发条件"""
    name: str
    condition_type: str
    threshold: float
    comparison: str
    data_key: str
    enabled: bool = True
    
    def check(self, data: Dict[str, Any]) -> bool:
        """检查条件是否满足"""
        value = data.get(self.data_key)
        if value is None:
            return False
        
        try:
            if self.comparison == ">":
                return value > self.threshold
            elif self.comparison == ">=":
                return value >= self.threshold
            elif self.comparison == "<":
                return value < self.threshold
            elif self.comparison == "<=":
                return value <= self.threshold
            elif self.comparison == "==":
                return value == self.threshold
            elif self.comparison == "!=":
                return value != self.threshold
        except Exception:
            return False
        
        return False


class NotificationManager:
    """通知管理器"""
    
    def __init__(self, notifier: Notifier = None, config_dir: str = "config/notifications"):
        """
        初始化通知管理器
        
        Args:
            notifier: 通知器实例
            config_dir: 配置目录
        """
        self.notifier = notifier or Notifier()
        self.config_dir = Path(config_dir)
        self.templates: Dict[str, NotificationTemplate] = {}
        self.triggers: Dict[str, TriggerCondition] = {}
        self.trigger_handlers: Dict[str, List[str]] = {}
        
        self._ensure_config_dir()
        self._load_builtin_templates()
    
    def _ensure_config_dir(self):
        """确保配置目录存在"""
        self.config_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_builtin_templates(self):
        """加载内置模板"""
        builtin_templates = [
            NotificationTemplate(
                id="risk_alert",
                name="风险预警通知",
                title_template="【风险预警】{stock_name}",
                content_template="风险等级: {risk_level}\n风险评分: {risk_score:.2f}\n建议: {recommendation}",
                channel=NotificationChannel.SYSTEM,
                priority=NotificationPriority.HIGH,
                triggers=["risk_high"]
            ),
            NotificationTemplate(
                id="capital_alert",
                name="资金异动通知",
                title_template="【资金异动】{sector_name}",
                content_template="资金流向: {flow_direction}\n净流入: {net_inflow_str}\n时间: {timestamp}",
                channel=NotificationChannel.SYSTEM,
                priority=NotificationPriority.NORMAL,
                triggers=["capital_anomaly"]
            ),
            NotificationTemplate(
                id="daily_report",
                name="每日报告通知",
                title_template="【每日报告】{date}",
                content_template="市场概况:\n{market_summary}\n\n热点板块:\n{hot_sectors}",
                channel=NotificationChannel.EMAIL,
                priority=NotificationPriority.NORMAL,
                triggers=["daily_complete"]
            )
        ]
        
        for template in builtin_templates:
            self.templates[template.id] = template
    
    def create_template(
        self,
        id: str,
        name: str,
        title_template: str,
        content_template: str,
        channel: NotificationChannel,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        triggers: List[str] = None
    ) -> NotificationTemplate:
        """
        创建通知模板
        
        Args:
            id: 模板ID
            name: 模板名称
            title_template: 标题模板
            content_template: 内容模板
            channel: 通知渠道
            priority: 优先级
            triggers: 触发器列表
            
        Returns:
            创建的模板
        """
        template = NotificationTemplate(
            id=id,
            name=name,
            title_template=title_template,
            content_template=content_template,
            channel=channel,
            priority=priority,
            triggers=triggers or []
        )
        
        self.templates[id] = template
        logger.info(f"创建通知模板: {name}")
        
        return template
    
    def get_template(self, template_id: str) -> Optional[NotificationTemplate]:
        """获取模板"""
        return self.templates.get(template_id)
    
    def list_templates(self) -> List[Dict[str, Any]]:
        """列出所有模板"""
        return [t.to_dict() for t in self.templates.values()]
    
    def update_template(self, template_id: str, updates: Dict[str, Any]) -> Optional[NotificationTemplate]:
        """更新模板"""
        template = self.templates.get(template_id)
        if not template:
            return None
        
        if "name" in updates:
            template.name = updates["name"]
        if "title_template" in updates:
            template.title_template = updates["title_template"]
        if "content_template" in updates:
            template.content_template = updates["content_template"]
        if "priority" in updates:
            template.priority = NotificationPriority(updates["priority"])
        if "enabled" in updates:
            template.enabled = updates["enabled"]
        if "triggers" in updates:
            template.triggers = updates["triggers"]
        
        logger.info(f"更新通知模板: {template.name}")
        return template
    
    def delete_template(self, template_id: str) -> bool:
        """删除模板"""
        if template_id in self.templates:
            del self.templates[template_id]
            logger.info(f"删除通知模板: {template_id}")
            return True
        return False
    
    def create_trigger(
        self,
        name: str,
        condition_type: str,
        threshold: float,
        comparison: str,
        data_key: str
    ) -> TriggerCondition:
        """
        创建触发条件
        
        Args:
            name: 触发器名称
            condition_type: 条件类型
            threshold: 阈值
            comparison: 比较运算符
            data_key: 数据键
            
        Returns:
            创建的触发条件
        """
        trigger = TriggerCondition(
            name=name,
            condition_type=condition_type,
            threshold=threshold,
            comparison=comparison,
            data_key=data_key
        )
        
        self.triggers[name] = trigger
        logger.info(f"创建触发条件: {name}")
        
        return trigger
    
    def bind_trigger_to_template(self, trigger_name: str, template_id: str):
        """绑定触发器到模板"""
        if trigger_name not in self.trigger_handlers:
            self.trigger_handlers[trigger_name] = []
        
        if template_id not in self.trigger_handlers[trigger_name]:
            self.trigger_handlers[trigger_name].append(template_id)
            logger.info(f"绑定触发器 {trigger_name} 到模板 {template_id}")
    
    def check_and_notify(self, data: Dict[str, Any]) -> List[NotificationMessage]:
        """
        检查触发条件并发送通知
        
        Args:
            data: 检查数据
            
        Returns:
            发送的通知列表
        """
        sent_messages = []
        
        for trigger_name, trigger in self.triggers.items():
            if not trigger.enabled:
                continue
            
            if trigger.check(data):
                template_ids = self.trigger_handlers.get(trigger_name, [])
                
                for template_id in template_ids:
                    template = self.templates.get(template_id)
                    if template and template.enabled:
                        title, content = template.render(data)
                        
                        success = self.notifier.send(
                            title=title,
                            content=content,
                            channel=template.channel,
                            priority=template.priority
                        )
                        
                        if success:
                            logger.info(f"触发通知已发送: {trigger_name} -> {template.name}")
        
        return sent_messages
    
    def send_with_template(
        self,
        template_id: str,
        data: Dict[str, Any],
        recipients: List[str] = None
    ) -> bool:
        """
        使用模板发送通知
        
        Args:
            template_id: 模板ID
            data: 数据
            recipients: 接收者列表
            
        Returns:
            是否发送成功
        """
        template = self.templates.get(template_id)
        if not template:
            logger.error(f"模板不存在: {template_id}")
            return False
        
        title, content = template.render(data)
        
        return self.notifier.send(
            title=title,
            content=content,
            channel=template.channel,
            recipients=recipients,
            priority=template.priority,
            metadata={"template_id": template_id}
        )
    
    def get_notification_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取通知历史"""
        return self.notifier.get_history(limit)
    
    def save_config(self):
        """保存配置"""
        config = {
            "templates": {k: v.to_dict() for k, v in self.templates.items()},
            "triggers": {
                k: {
                    "name": v.name,
                    "condition_type": v.condition_type,
                    "threshold": v.threshold,
                    "comparison": v.comparison,
                    "data_key": v.data_key,
                    "enabled": v.enabled
                }
                for k, v in self.triggers.items()
            },
            "bindings": self.trigger_handlers
        }
        
        config_file = self.config_dir / "notification_config.json"
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        
        logger.info(f"配置已保存: {config_file}")
    
    def load_config(self):
        """加载配置"""
        config_file = self.config_dir / "notification_config.json"
        if not config_file.exists():
            return
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            for tid, tdata in config.get("templates", {}).items():
                self.templates[tid] = NotificationTemplate(
                    id=tdata["id"],
                    name=tdata["name"],
                    title_template=tdata["title_template"],
                    content_template=tdata["content_template"],
                    channel=NotificationChannel(tdata["channel"]),
                    priority=NotificationPriority(tdata.get("priority", "普通")),
                    enabled=tdata.get("enabled", True),
                    triggers=tdata.get("triggers", [])
                )
            
            for tname, tdata in config.get("triggers", {}).items():
                self.triggers[tname] = TriggerCondition(
                    name=tdata["name"],
                    condition_type=tdata["condition_type"],
                    threshold=tdata["threshold"],
                    comparison=tdata["comparison"],
                    data_key=tdata["data_key"],
                    enabled=tdata.get("enabled", True)
                )
            
            self.trigger_handlers = config.get("bindings", {})
            
            logger.info(f"配置已加载: {config_file}")
            
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
