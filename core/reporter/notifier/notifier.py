#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通知推送器 - 多渠道通知推送功能
"""

import logging
from abc import ABC, abstractmethod
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)


class NotificationChannel(Enum):
    """通知渠道"""
    EMAIL = "邮件"
    SMS = "短信"
    WEBHOOK = "Webhook"
    FEISHU = "飞书"
    WECHAT = "微信"
    SYSTEM = "系统消息"


class NotificationPriority(Enum):
    """通知优先级"""
    LOW = "低"
    NORMAL = "普通"
    HIGH = "高"
    URGENT = "紧急"


@dataclass
class NotificationMessage:
    """通知消息"""
    title: str
    content: str
    channel: NotificationChannel
    priority: NotificationPriority = NotificationPriority.NORMAL
    recipients: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    sent_at: Optional[str] = None
    status: str = "pending"
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "title": self.title,
            "content": self.content,
            "channel": self.channel.value,
            "priority": self.priority.value,
            "recipients": self.recipients,
            "metadata": self.metadata,
            "created_at": self.created_at,
            "sent_at": self.sent_at,
            "status": self.status,
            "error_message": self.error_message
        }


class BaseNotifier(ABC):
    """通知器基类"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
    
    @abstractmethod
    def send(self, message: NotificationMessage) -> bool:
        """发送通知"""
        pass
    
    @abstractmethod
    def validate_config(self) -> bool:
        """验证配置"""
        pass


class EmailNotifier(BaseNotifier):
    """邮件通知器"""
    
    def send(self, message: NotificationMessage) -> bool:
        """发送邮件"""
        try:
            smtp_server = self.config.get("smtp_server")
            smtp_port = self.config.get("smtp_port", 587)
            username = self.config.get("username")
            password = self.config.get("password")
            from_addr = self.config.get("from_addr", username)
            
            if not all([smtp_server, username, password]):
                logger.error("邮件配置不完整")
                return False
            
            msg = MIMEMultipart()
            msg['From'] = from_addr
            msg['To'] = ', '.join(message.recipients)
            msg['Subject'] = message.title
            
            msg.attach(MIMEText(message.content, 'plain', 'utf-8'))
            
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(username, password)
                server.sendmail(from_addr, message.recipients, msg.as_string())
            
            logger.info(f"邮件发送成功: {message.title}")
            return True
            
        except Exception as e:
            logger.error(f"邮件发送失败: {e}")
            return False
    
    def validate_config(self) -> bool:
        """验证邮件配置"""
        required = ["smtp_server", "username", "password"]
        return all(key in self.config for key in required)


class WebhookNotifier(BaseNotifier):
    """Webhook通知器"""
    
    def send(self, message: NotificationMessage) -> bool:
        """发送Webhook通知"""
        try:
            import requests
            
            webhook_url = self.config.get("webhook_url")
            if not webhook_url:
                logger.error("Webhook URL未配置")
                return False
            
            payload = {
                "title": message.title,
                "content": message.content,
                "priority": message.priority.value,
                "timestamp": message.created_at,
                **message.metadata
            }
            
            headers = self.config.get("headers", {"Content-Type": "application/json"})
            
            response = requests.post(
                webhook_url,
                json=payload,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Webhook发送成功: {message.title}")
                return True
            else:
                logger.error(f"Webhook发送失败: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Webhook发送失败: {e}")
            return False
    
    def validate_config(self) -> bool:
        """验证Webhook配置"""
        return "webhook_url" in self.config


class FeishuNotifier(BaseNotifier):
    """飞书通知器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.retry_count = config.get("retry_count", 3)
        self.retry_delay = config.get("retry_delay", 1)
    
    def send(self, message: NotificationMessage) -> bool:
        """发送飞书消息"""
        return self.send_feishu_message(
            webhook_url=self.config.get("webhook_url"),
            content=message.content,
            title=message.title
        )
    
    def send_feishu_message(
        self, 
        webhook_url: str, 
        content: str, 
        title: str = "A股行情分析",
        msg_type: str = "interactive"
    ) -> bool:
        """发送飞书消息（支持多种消息类型）"""
        import time
        
        for attempt in range(self.retry_count):
            try:
                import requests
                
                if not webhook_url:
                    logger.error("飞书Webhook URL未配置")
                    return False
                
                if msg_type == "interactive":
                    payload = {
                        "msg_type": "interactive",
                        "card": {
                            "header": {
                                "title": {
                                    "tag": "plain_text",
                                    "content": title
                                },
                                "template": "blue"
                            },
                            "elements": [
                                {
                                    "tag": "markdown",
                                    "content": content[:3000] if len(content) > 3000 else content
                                }
                            ]
                        }
                    }
                elif msg_type == "post":
                    payload = {
                        "msg_type": "post",
                        "content": {
                            "post": {
                                "zh_cn": {
                                    "title": title,
                                    "content": [[{"tag": "text", "text": content[:4000]}]]
                                }
                            }
                        }
                    }
                else:
                    payload = {
                        "msg_type": "text",
                        "content": {"text": f"{title}\n\n{content}"}
                    }
                
                response = requests.post(webhook_url, json=payload, timeout=15)
                
                if response.status_code == 200:
                    result = response.json()
                    if result.get("StatusCode") == 0 or result.get("code") == 0:
                        logger.info(f"飞书消息发送成功: {title}")
                        return True
                    else:
                        logger.warning(f"飞书返回错误: {result}")
                else:
                    logger.warning(f"飞书HTTP错误: {response.status_code}")
                
            except Exception as e:
                logger.error(f"飞书消息发送异常(尝试{attempt+1}/{self.retry_count}): {e}")
                if attempt < self.retry_count - 1:
                    time.sleep(self.retry_delay)
        
        logger.error(f"飞书消息发送失败，已重试{self.retry_count}次")
        return False
    
    def send_rich_card(
        self,
        webhook_url: str,
        title: str,
        sections: List[Dict[str, Any]]
    ) -> bool:
        """发送富文本卡片"""
        try:
            import requests
            
            elements = []
            for section in sections:
                if section.get("type") == "markdown":
                    elements.append({
                        "tag": "markdown",
                        "content": section.get("content", "")
                    })
                elif section.get("type") == "divider":
                    elements.append({"tag": "hr"})
                elif section.get("type") == "field":
                    fields = []
                    for field in section.get("fields", []):
                        fields.append({
                            "is_short": field.get("is_short", True),
                            "text": {
                                "tag": "lark_md",
                                "content": f"**{field.get('label', '')}**\n{field.get('value', '')}"
                            }
                        })
                    elements.append({"tag": "div", "fields": fields})
            
            payload = {
                "msg_type": "interactive",
                "card": {
                    "header": {
                        "title": {"tag": "plain_text", "content": title},
                        "template": "blue"
                    },
                    "elements": elements
                }
            }
            
            response = requests.post(webhook_url, json=payload, timeout=15)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("StatusCode") == 0:
                    logger.info(f"飞书富文本卡片发送成功: {title}")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"飞书富文本卡片发送失败: {e}")
            return False
    
    def validate_config(self) -> bool:
        """验证飞书配置"""
        return "webhook_url" in self.config


class SystemNotifier(BaseNotifier):
    """系统消息通知器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.message_queue: List[NotificationMessage] = []
    
    def send(self, message: NotificationMessage) -> bool:
        """发送系统消息"""
        try:
            self.message_queue.append(message)
            logger.info(f"系统消息已添加: {message.title}")
            return True
        except Exception as e:
            logger.error(f"系统消息添加失败: {e}")
            return False
    
    def validate_config(self) -> bool:
        """验证系统消息配置"""
        return True
    
    def get_messages(self, limit: int = 100) -> List[NotificationMessage]:
        """获取消息列表"""
        return self.message_queue[-limit:]
    
    def clear_messages(self):
        """清空消息队列"""
        self.message_queue.clear()


class Notifier:
    """统一通知器"""
    
    def __init__(self):
        """初始化通知器"""
        self.notifiers: Dict[NotificationChannel, BaseNotifier] = {}
        self.history: List[NotificationMessage] = []
    
    def register_notifier(self, channel: NotificationChannel, notifier: BaseNotifier):
        """注册通知器"""
        self.notifiers[channel] = notifier
        logger.info(f"注册通知器: {channel.value}")
    
    def send(
        self,
        title: str,
        content: str,
        channel: NotificationChannel,
        recipients: List[str] = None,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        metadata: Dict[str, Any] = None
    ) -> bool:
        """
        发送通知
        
        Args:
            title: 标题
            content: 内容
            channel: 渠道
            recipients: 接收者列表
            priority: 优先级
            metadata: 元数据
            
        Returns:
            是否发送成功
        """
        message = NotificationMessage(
            title=title,
            content=content,
            channel=channel,
            priority=priority,
            recipients=recipients or [],
            metadata=metadata or {}
        )
        
        notifier = self.notifiers.get(channel)
        if not notifier:
            logger.error(f"未注册通知器: {channel.value}")
            message.status = "failed"
            message.error_message = f"未注册通知器: {channel.value}"
            self.history.append(message)
            return False
        
        success = notifier.send(message)
        
        message.status = "sent" if success else "failed"
        message.sent_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        self.history.append(message)
        
        return success
    
    def broadcast(
        self,
        title: str,
        content: str,
        channels: List[NotificationChannel] = None,
        priority: NotificationPriority = NotificationPriority.NORMAL
    ) -> Dict[NotificationChannel, bool]:
        """
        广播通知到多个渠道
        
        Args:
            title: 标题
            content: 内容
            channels: 渠道列表（默认所有已注册渠道）
            priority: 优先级
            
        Returns:
            各渠道发送结果
        """
        channels = channels or list(self.notifiers.keys())
        results = {}
        
        for channel in channels:
            results[channel] = self.send(
                title=title,
                content=content,
                channel=channel,
                priority=priority
            )
        
        return results
    
    def get_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取发送历史"""
        return [msg.to_dict() for msg in self.history[-limit:]]
    
    def clear_history(self):
        """清空发送历史"""
        self.history.clear()
