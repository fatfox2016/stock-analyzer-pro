#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
风险分析器 - 8维风险评估、风险识别、风险评估、风险应对策略
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """风险等级"""
    LOW = "低"
    MEDIUM = "中"
    HIGH = "高"
    CRITICAL = "极高"


class RiskCategory(Enum):
    """风险类别"""
    MARKET = "市场风险"
    LIQUIDITY = "流动性风险"
    VOLATILITY = "波动性风险"
    TREND = "趋势风险"
    CAPITAL = "资金风险"
    TECHNICAL = "技术风险"
    FUNDAMENTAL = "基本面风险"
    SENTIMENT = "情绪风险"


@dataclass
class RiskFactor:
    """风险因子"""
    name: str
    category: RiskCategory
    score: float
    weight: float
    description: str = ""
    threshold_low: float = 0.3
    threshold_high: float = 0.7
    
    @property
    def level(self) -> RiskLevel:
        if self.score < self.threshold_low:
            return RiskLevel.LOW
        elif self.score < self.threshold_high:
            return RiskLevel.MEDIUM
        elif self.score < 0.9:
            return RiskLevel.HIGH
        return RiskLevel.CRITICAL


@dataclass
class RiskAssessment:
    """风险评估结果"""
    overall_score: float
    overall_level: RiskLevel
    factors: List[RiskFactor] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": self.overall_score,
            "overall_level": self.overall_level.value,
            "factors": [
                {
                    "name": f.name,
                    "category": f.category.value,
                    "score": f.score,
                    "weight": f.weight,
                    "level": f.level.value,
                    "description": f.description
                }
                for f in self.factors
            ],
            "recommendations": self.recommendations,
            "timestamp": self.timestamp
        }


class RiskAnalyzer:
    """风险分析器"""
    
    DEFAULT_WEIGHTS = {
        RiskCategory.MARKET: 0.15,
        RiskCategory.LIQUIDITY: 0.12,
        RiskCategory.VOLATILITY: 0.15,
        RiskCategory.TREND: 0.12,
        RiskCategory.CAPITAL: 0.15,
        RiskCategory.TECHNICAL: 0.10,
        RiskCategory.FUNDAMENTAL: 0.12,
        RiskCategory.SENTIMENT: 0.09
    }
    
    def __init__(self, weights: Optional[Dict[RiskCategory, float]] = None):
        """
        初始化风险分析器
        
        Args:
            weights: 各风险类别的权重配置
        """
        self.weights = weights or self.DEFAULT_WEIGHTS.copy()
        self._normalize_weights()
    
    def _normalize_weights(self):
        """归一化权重"""
        total = sum(self.weights.values())
        if total > 0:
            self.weights = {k: v/total for k, v in self.weights.items()}
    
    def analyze(self, data: Dict[str, Any]) -> RiskAssessment:
        """
        执行完整风险分析
        
        Args:
            data: 包含各类市场数据的字典
            
        Returns:
            RiskAssessment: 风险评估结果
        """
        factors = []
        
        factors.append(self._analyze_market_risk(data))
        factors.append(self._analyze_liquidity_risk(data))
        factors.append(self._analyze_volatility_risk(data))
        factors.append(self._analyze_trend_risk(data))
        factors.append(self._analyze_capital_risk(data))
        factors.append(self._analyze_technical_risk(data))
        factors.append(self._analyze_fundamental_risk(data))
        factors.append(self._analyze_sentiment_risk(data))
        
        overall_score = self._calculate_overall_score(factors)
        overall_level = self._determine_level(overall_score)
        
        recommendations = self._generate_recommendations(factors, overall_score)
        
        return RiskAssessment(
            overall_score=overall_score,
            overall_level=overall_level,
            factors=factors,
            recommendations=recommendations
        )
    
    def identify_risks(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        风险识别
        
        Args:
            data: 市场数据
            
        Returns:
            识别出的风险列表
        """
        risks = []
        
        market_risk = data.get('market_risk', {})
        if market_risk.get('index_change', 0) < -0.02:
            risks.append({
                "type": "市场下跌风险",
                "severity": "高" if market_risk.get('index_change', 0) < -0.03 else "中",
                "description": f"指数下跌{abs(market_risk.get('index_change', 0)*100):.2f}%"
            })
        
        capital_flow = data.get('capital_flow', {})
        if capital_flow.get('main_net_inflow', 0) < -1e9:
            risks.append({
                "type": "资金流出风险",
                "severity": "高",
                "description": f"主力资金净流出{abs(capital_flow.get('main_net_inflow', 0))/1e8:.2f}亿"
            })
        
        volatility = data.get('volatility', {})
        if volatility.get('atr_ratio', 0) > 0.03:
            risks.append({
                "type": "高波动风险",
                "severity": "中",
                "description": f"ATR比率{volatility.get('atr_ratio', 0)*100:.2f}%"
            })
        
        volume = data.get('volume', {})
        if volume.get('turnover_rate', 0) < 0.01:
            risks.append({
                "type": "流动性风险",
                "severity": "中",
                "description": f"换手率仅{volume.get('turnover_rate', 0)*100:.2f}%"
            })
        
        return risks
    
    def assess_risk(self, risk_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        单项风险评估
        
        Args:
            risk_type: 风险类型
            data: 相关数据
            
        Returns:
            风险评估结果
        """
        assessment = {
            "risk_type": risk_type,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "score": 0.0,
            "level": "低",
            "factors": []
        }
        
        if risk_type == "market":
            score = self._calculate_market_risk_score(data)
            assessment["score"] = score
            assessment["level"] = self._determine_level(score).value
            assessment["factors"] = [
                {"name": "指数涨跌", "value": data.get('index_change', 0)},
                {"name": "涨跌比", "value": data.get('advance_decline_ratio', 1)}
            ]
        
        elif risk_type == "capital":
            score = self._calculate_capital_risk_score(data)
            assessment["score"] = score
            assessment["level"] = self._determine_level(score).value
            assessment["factors"] = [
                {"name": "主力净流入", "value": data.get('main_net_inflow', 0)},
                {"name": "超大单占比", "value": data.get('super_ratio', 0)}
            ]
        
        return assessment
    
    def generate_strategy(self, assessment: RiskAssessment) -> Dict[str, Any]:
        """
        生成风险应对策略
        
        Args:
            assessment: 风险评估结果
            
        Returns:
            应对策略
        """
        strategy = {
            "overall_strategy": "",
            "position_advice": "",
            "stop_loss_advice": "",
            "hedging_advice": "",
            "monitoring_points": []
        }
        
        score = assessment.overall_score
        level = assessment.overall_level
        
        if level == RiskLevel.LOW:
            strategy["overall_strategy"] = "市场风险较低，可保持正常投资策略"
            strategy["position_advice"] = "可维持现有仓位或适当加仓"
            strategy["stop_loss_advice"] = "设置常规止损位（-5%至-8%）"
            strategy["hedging_advice"] = "暂无需对冲操作"
        
        elif level == RiskLevel.MEDIUM:
            strategy["overall_strategy"] = "市场存在一定风险，建议谨慎操作"
            strategy["position_advice"] = "建议降低仓位至60%-70%"
            strategy["stop_loss_advice"] = "收紧止损位至-5%以内"
            strategy["hedging_advice"] = "可考虑配置防御性资产"
        
        elif level == RiskLevel.HIGH:
            strategy["overall_strategy"] = "市场风险较高，建议采取防御策略"
            strategy["position_advice"] = "建议大幅降低仓位至30%-40%"
            strategy["stop_loss_advice"] = "设置严格止损位（-3%至-5%）"
            strategy["hedging_advice"] = "建议配置对冲工具或持有现金"
        
        else:
            strategy["overall_strategy"] = "市场风险极高，建议避险为主"
            strategy["position_advice"] = "建议清仓或仅保留核心持仓"
            strategy["stop_loss_advice"] = "立即止损，控制损失"
            strategy["hedging_advice"] = "全部转为现金或国债等安全资产"
        
        for factor in assessment.factors:
            if factor.score > 0.7:
                strategy["monitoring_points"].append({
                    "factor": factor.name,
                    "category": factor.category.value,
                    "current_score": factor.score,
                    "action": f"重点关注{factor.name}变化"
                })
        
        return strategy
    
    def _analyze_market_risk(self, data: Dict[str, Any]) -> RiskFactor:
        """分析市场风险"""
        market_data = data.get('market', {})
        score = self._calculate_market_risk_score(market_data)
        
        return RiskFactor(
            name="市场风险",
            category=RiskCategory.MARKET,
            score=score,
            weight=self.weights.get(RiskCategory.MARKET, 0.15),
            description=f"指数涨跌{market_data.get('index_change', 0)*100:.2f}%"
        )
    
    def _analyze_liquidity_risk(self, data: Dict[str, Any]) -> RiskFactor:
        """分析流动性风险"""
        volume_data = data.get('volume', {})
        score = self._calculate_liquidity_risk_score(volume_data)
        
        return RiskFactor(
            name="流动性风险",
            category=RiskCategory.LIQUIDITY,
            score=score,
            weight=self.weights.get(RiskCategory.LIQUIDITY, 0.12),
            description=f"换手率{volume_data.get('turnover_rate', 0)*100:.2f}%"
        )
    
    def _analyze_volatility_risk(self, data: Dict[str, Any]) -> RiskFactor:
        """分析波动性风险"""
        volatility_data = data.get('volatility', {})
        score = self._calculate_volatility_risk_score(volatility_data)
        
        return RiskFactor(
            name="波动性风险",
            category=RiskCategory.VOLATILITY,
            score=score,
            weight=self.weights.get(RiskCategory.VOLATILITY, 0.15),
            description=f"ATR比率{volatility_data.get('atr_ratio', 0)*100:.2f}%"
        )
    
    def _analyze_trend_risk(self, data: Dict[str, Any]) -> RiskFactor:
        """分析趋势风险"""
        trend_data = data.get('trend', {})
        score = self._calculate_trend_risk_score(trend_data)
        
        return RiskFactor(
            name="趋势风险",
            category=RiskCategory.TREND,
            score=score,
            weight=self.weights.get(RiskCategory.TREND, 0.12),
            description=f"趋势强度{trend_data.get('trend_strength', 0):.2f}"
        )
    
    def _analyze_capital_risk(self, data: Dict[str, Any]) -> RiskFactor:
        """分析资金风险"""
        capital_data = data.get('capital', {})
        score = self._calculate_capital_risk_score(capital_data)
        
        return RiskFactor(
            name="资金风险",
            category=RiskCategory.CAPITAL,
            score=score,
            weight=self.weights.get(RiskCategory.CAPITAL, 0.15),
            description=f"主力净流入{capital_data.get('main_net_inflow', 0)/1e8:.2f}亿"
        )
    
    def _analyze_technical_risk(self, data: Dict[str, Any]) -> RiskFactor:
        """分析技术风险"""
        technical_data = data.get('technical', {})
        score = self._calculate_technical_risk_score(technical_data)
        
        return RiskFactor(
            name="技术风险",
            category=RiskCategory.TECHNICAL,
            score=score,
            weight=self.weights.get(RiskCategory.TECHNICAL, 0.10),
            description=f"RSI={technical_data.get('rsi', 50):.2f}"
        )
    
    def _analyze_fundamental_risk(self, data: Dict[str, Any]) -> RiskFactor:
        """分析基本面风险"""
        fundamental_data = data.get('fundamental', {})
        score = self._calculate_fundamental_risk_score(fundamental_data)
        
        return RiskFactor(
            name="基本面风险",
            category=RiskCategory.FUNDAMENTAL,
            score=score,
            weight=self.weights.get(RiskCategory.FUNDAMENTAL, 0.12),
            description=f"PE={fundamental_data.get('pe_ratio', 0):.2f}"
        )
    
    def _analyze_sentiment_risk(self, data: Dict[str, Any]) -> RiskFactor:
        """分析情绪风险"""
        sentiment_data = data.get('sentiment', {})
        score = self._calculate_sentiment_risk_score(sentiment_data)
        
        return RiskFactor(
            name="情绪风险",
            category=RiskCategory.SENTIMENT,
            score=score,
            weight=self.weights.get(RiskCategory.SENTIMENT, 0.09),
            description=f"情绪指数{sentiment_data.get('sentiment_index', 50):.2f}"
        )
    
    def _calculate_market_risk_score(self, data: Dict[str, Any]) -> float:
        """计算市场风险分数"""
        index_change = data.get('index_change', 0)
        advance_decline_ratio = data.get('advance_decline_ratio', 1)
        
        score = 0.5
        
        if index_change < -0.03:
            score += 0.4
        elif index_change < -0.02:
            score += 0.3
        elif index_change < -0.01:
            score += 0.2
        elif index_change < 0:
            score += 0.1
        elif index_change > 0.02:
            score -= 0.1
        
        if advance_decline_ratio < 0.5:
            score += 0.2
        elif advance_decline_ratio < 0.8:
            score += 0.1
        elif advance_decline_ratio > 2:
            score -= 0.1
        
        return max(0, min(1, score))
    
    def _calculate_liquidity_risk_score(self, data: Dict[str, Any]) -> float:
        """计算流动性风险分数"""
        turnover_rate = data.get('turnover_rate', 0.02)
        volume_ratio = data.get('volume_ratio', 1)
        
        score = 0.5
        
        if turnover_rate < 0.005:
            score += 0.4
        elif turnover_rate < 0.01:
            score += 0.3
        elif turnover_rate < 0.02:
            score += 0.1
        
        if volume_ratio < 0.5:
            score += 0.2
        elif volume_ratio < 0.8:
            score += 0.1
        
        return max(0, min(1, score))
    
    def _calculate_volatility_risk_score(self, data: Dict[str, Any]) -> float:
        """计算波动性风险分数"""
        atr_ratio = data.get('atr_ratio', 0.02)
        volatility = data.get('volatility', 0.02)
        
        score = 0.5
        
        if atr_ratio > 0.05:
            score += 0.4
        elif atr_ratio > 0.03:
            score += 0.3
        elif atr_ratio > 0.02:
            score += 0.1
        
        if volatility > 0.04:
            score += 0.1
        
        return max(0, min(1, score))
    
    def _calculate_trend_risk_score(self, data: Dict[str, Any]) -> float:
        """计算趋势风险分数"""
        trend_strength = data.get('trend_strength', 0)
        trend_direction = data.get('trend_direction', 0)
        
        score = 0.5
        
        if trend_direction < 0:
            if trend_strength > 0.7:
                score += 0.4
            elif trend_strength > 0.5:
                score += 0.3
            elif trend_strength > 0.3:
                score += 0.2
        
        return max(0, min(1, score))
    
    def _calculate_capital_risk_score(self, data: Dict[str, Any]) -> float:
        """计算资金风险分数"""
        main_net_inflow = data.get('main_net_inflow', 0)
        super_ratio = data.get('super_ratio', 0.5)
        
        score = 0.5
        
        if main_net_inflow < -2e9:
            score += 0.4
        elif main_net_inflow < -1e9:
            score += 0.3
        elif main_net_inflow < -5e8:
            score += 0.2
        elif main_net_inflow < 0:
            score += 0.1
        elif main_net_inflow > 1e9:
            score -= 0.1
        
        if super_ratio < 0.3:
            score += 0.1
        
        return max(0, min(1, score))
    
    def _calculate_technical_risk_score(self, data: Dict[str, Any]) -> float:
        """计算技术风险分数"""
        rsi = data.get('rsi', 50)
        macd = data.get('macd', 0)
        kdj = data.get('kdj', 50)
        
        score = 0.5
        
        if rsi > 80:
            score += 0.3
        elif rsi > 70:
            score += 0.2
        elif rsi < 20:
            score -= 0.1
        elif rsi < 30:
            score -= 0.05
        
        if macd < 0:
            score += 0.1
        
        if kdj > 80:
            score += 0.1
        elif kdj < 20:
            score -= 0.05
        
        return max(0, min(1, score))
    
    def _calculate_fundamental_risk_score(self, data: Dict[str, Any]) -> float:
        """计算基本面风险分数"""
        pe_ratio = data.get('pe_ratio', 15)
        pb_ratio = data.get('pb_ratio', 1.5)
        roe = data.get('roe', 0.1)
        
        score = 0.5
        
        if pe_ratio > 50:
            score += 0.3
        elif pe_ratio > 30:
            score += 0.2
        elif pe_ratio > 20:
            score += 0.1
        elif pe_ratio < 10:
            score -= 0.1
        
        if pb_ratio > 5:
            score += 0.1
        
        if roe < 0.05:
            score += 0.2
        elif roe < 0.1:
            score += 0.1
        
        return max(0, min(1, score))
    
    def _calculate_sentiment_risk_score(self, data: Dict[str, Any]) -> float:
        """计算情绪风险分数"""
        sentiment_index = data.get('sentiment_index', 50)
        fear_greed_index = data.get('fear_greed_index', 50)
        
        score = 0.5
        
        if sentiment_index > 80:
            score += 0.3
        elif sentiment_index > 70:
            score += 0.2
        elif sentiment_index < 20:
            score += 0.2
        elif sentiment_index < 30:
            score += 0.1
        
        if fear_greed_index > 80:
            score += 0.2
        elif fear_greed_index < 20:
            score += 0.2
        
        return max(0, min(1, score))
    
    def _calculate_overall_score(self, factors: List[RiskFactor]) -> float:
        """计算综合风险分数"""
        if not factors:
            return 0.5
        
        weighted_sum = sum(f.score * f.weight for f in factors)
        total_weight = sum(f.weight for f in factors)
        
        return weighted_sum / total_weight if total_weight > 0 else 0.5
    
    def _determine_level(self, score: float) -> RiskLevel:
        """确定风险等级"""
        if score < 0.3:
            return RiskLevel.LOW
        elif score < 0.6:
            return RiskLevel.MEDIUM
        elif score < 0.8:
            return RiskLevel.HIGH
        return RiskLevel.CRITICAL
    
    def _generate_recommendations(self, factors: List[RiskFactor], overall_score: float) -> List[str]:
        """生成风险建议"""
        recommendations = []
        
        high_risk_factors = [f for f in factors if f.score >= 0.7]
        for factor in high_risk_factors:
            recommendations.append(f"关注{factor.name}：{factor.description}")
        
        if overall_score >= 0.7:
            recommendations.append("整体风险较高，建议降低仓位")
        elif overall_score >= 0.5:
            recommendations.append("市场存在一定风险，建议谨慎操作")
        
        return recommendations
