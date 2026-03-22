#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告通知器 - 专门用于股票分析报告的推送
"""

import logging
import requests
import json
from typing import Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class ReportNotifier:
    """报告通知器 - 封装报告推送逻辑"""
    
    # 飞书应用配置（从OpenClaw配置读取）
    FEISHU_APP_ID = 'cli_a924c09af03ddbca'
    FEISHU_APP_SECRET = 'dKjhPRzErsqgmAe3mjewCgGmi5qhrfkU'
    
    def __init__(self, feishu_chat_id: str = None):
        """
        初始化报告通知器
        
        Args:
            feishu_chat_id: 飞书群聊ID（可选，默认从配置读取）
        """
        self.feishu_chat_id = feishu_chat_id
        self._tenant_token = None
        
        # 从配置读取默认值
        if not self.feishu_chat_id:
            try:
                from config.settings import REPORT_CONFIG
                self.feishu_chat_id = REPORT_CONFIG.get("feishu_chat_id")
            except ImportError:
                logger.warning("无法加载配置，使用默认值")
    
    def _get_tenant_access_token(self) -> Optional[str]:
        """获取飞书tenant_access_token"""
        if self._tenant_token:
            return self._tenant_token
            
        try:
            url = 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal'
            data = {
                'app_id': self.FEISHU_APP_ID,
                'app_secret': self.FEISHU_APP_SECRET
            }
            response = requests.post(url, json=data, timeout=10)
            result = response.json()
            
            if result.get('code') == 0:
                self._tenant_token = result.get('tenant_access_token')
                return self._tenant_token
            else:
                logger.error(f"获取飞书token失败: {result}")
                return None
        except Exception as e:
            logger.error(f"获取飞书token异常: {e}")
            return None
    
    def send_30min_report(self, report: str) -> bool:
        """
        发送30分钟快报
        
        Args:
            report: 报告内容
            
        Returns:
            是否发送成功
        """
        title = f"📊 30分钟资金热点快报 - {datetime.now().strftime('%H:%M')}"
        return self._send_to_feishu(title, report)
    
    def send_midday_report(self, report: str) -> bool:
        """
        发送盘中报告
        
        Args:
            report: 报告内容
            
        Returns:
            是否发送成功
        """
        title = f"📈 盘中资金热点报告 - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        return self._send_to_feishu(title, report)
    
    def send_daily_report(self, report: str) -> bool:
        """
        发送每日报告
        
        Args:
            report: 报告内容
            
        Returns:
            是否发送成功
        """
        title = f"📋 A股每日行情分析报告 - {datetime.now().strftime('%Y-%m-%d')}"
        return self._send_to_feishu(title, report)
    
    def send_custom_report(self, report: str, title: str = None) -> bool:
        """
        发送自定义报告
        
        Args:
            report: 报告内容
            title: 报告标题
            
        Returns:
            是否发送成功
        """
        if not title:
            title = f"📊 股票分析报告 - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        return self._send_to_feishu(title, report)
    
    def _send_to_feishu(self, title: str, content: str) -> bool:
        """
        发送消息到飞书
        
        Args:
            title: 消息标题
            content: 消息内容
            
        Returns:
            是否发送成功
        """
        if not self.feishu_chat_id:
            logger.warning("未配置飞书chat_id，跳过推送")
            return False
        
        try:
            # 构建消息内容
            message = f"{title}\n\n{content}"
            
            # 限制消息长度（飞书单条消息最大30KB）
            if len(message) > 29000:
                message = message[:29000] + "\n\n... (内容已截断)"
            
            return self._send_via_feishu_api(message)
            
        except Exception as e:
            logger.error(f"发送飞书消息失败: {e}", exc_info=True)
            return False
    
    def _send_via_feishu_api(self, message: str) -> bool:
        """
        通过飞书API发送消息
        
        Args:
            message: 消息内容
            
        Returns:
            是否发送成功
        """
        # 获取token
        token = self._get_tenant_access_token()
        if not token:
            logger.error("无法获取飞书access token")
            return False
        
        try:
            url = 'https://open.feishu.cn/open-apis/im/v1/messages'
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json'
            }
            params = {'receive_id_type': 'chat_id'}
            data = {
                'receive_id': self.feishu_chat_id,
                'msg_type': 'text',
                'content': json.dumps({'text': message})
            }
            
            response = requests.post(url, params=params, json=data, headers=headers, timeout=15)
            result = response.json()
            
            if result.get('code') == 0:
                logger.info(f"飞书消息发送成功")
                return True
            else:
                logger.error(f"飞书消息发送失败: {result}")
                return False
                
        except Exception as e:
            logger.error(f"飞书API调用失败: {e}", exc_info=True)
            return False
