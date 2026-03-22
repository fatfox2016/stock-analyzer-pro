#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票分析专业版 - 主调度脚本
"""

import os
import sys

# Windows控制台UTF-8编码设置（必须在其他输出之前）
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import argparse
import logging
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config.settings import (
    BASE_DIR, LOG_CONFIG, TRADING_CONFIG, REPORT_CONFIG, Constants
)

# 配置日志
logging.basicConfig(
    level=getattr(logging, LOG_CONFIG["level"]),
    format=LOG_CONFIG["format"],
    handlers=[
        logging.FileHandler(LOG_CONFIG["file"], encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='股票分析专业版 v2.1')
    
    # 运行模式
    parser.add_argument('--mode', type=str, 
                       choices=[
                           # v1.0 模式
                           'collect', 'analyze', 'report', '30min', 'midday', 'daily', 'full', 'test',
                           # v2.0 新增模式
                           'check_environment', 'scan_sectors', 'scan_stocks', 
                           'generate_signals', 'check_positions', 't1_full',
                           # v2.1 新增模式
                           'history_collect', 'backtest_t1', 'history_report'
                       ],
                       default='full',
                       help='运行模式: collect(采集), analyze(分析), report(报告), 30min(快报), midday(盘中), daily(每日), full(完整), test(测试), check_environment(大盘环境检查), scan_sectors(板块扫描), scan_stocks(个股扫描), generate_signals(信号生成), check_positions(持仓检查), t1_full(T+1完整流程), history_collect(历史数据采集), backtest_t1(T+1策略回测), history_report(回溯报告生成)')
    
    # 数据参数
    parser.add_argument('--date', type=str,
                       help='指定日期，格式: YYYYMMDD')
    
    parser.add_argument('--start', type=str,
                       help='开始时间，格式: YYYYMMDD 或 YYYY-MM-DD')
    
    parser.add_argument('--end', type=str,
                       help='结束时间，格式: YYYYMMDD 或 YYYY-MM-DD')
    
    # v2.1新增参数
    parser.add_argument('--type', type=str,
                       choices=['fund_flow', 'dragon_list', 'institution', 'all'],
                       default='all',
                       help='历史数据类型: fund_flow(资金流向), dragon_list(龙虎榜), institution(机构持仓), all(全部)')
    
    parser.add_argument('--scope', type=str,
                       choices=['stock', 'sector', 'market'],
                       default='market',
                       help='采集范围: stock(个股), sector(板块), market(市场)')
    
    parser.add_argument('--code', type=str,
                       help='股票/板块代码')
    
    parser.add_argument('--output-format', type=str,
                       choices=['md', 'excel', 'pdf'],
                       default='md',
                       help='报告输出格式: md(Markdown), excel, pdf')
    
    # 分析参数
    parser.add_argument('--stock', type=str,
                       help='分析特定股票代码')
    
    parser.add_argument('--sector', type=str,
                       help='分析特定板块')
    
    # 输出参数
    parser.add_argument('--output', type=str,
                       choices=['console', 'file', 'both', 'push'],
                       default='both',
                       help='输出方式: console(控制台), file(文件), both(两者), push(推送)')
    
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='详细输出模式')
    
    parser.add_argument('--dry-run', action='store_true',
                       help='试运行，不实际执行')

    parser.add_argument('--force', action='store_true',
                       help='强制执行，跳过交易时段检查')

    return parser.parse_args()

def check_dependencies():
    """检查依赖"""
    dependencies = [
        ('requests', 'requests'),
        ('pandas', 'pandas'),
        ('numpy', 'numpy'),
        ('akshare', 'akshare'),
        ('sqlalchemy', 'sqlalchemy')
    ]
    
    missing = []
    for package, import_name in dependencies:
        try:
            __import__(import_name)
            logger.info(f"[OK] {package} 已安装")
        except ImportError:
            missing.append(package)
            logger.error(f"[ERROR] {package} 未安装")
    
    if missing:
        logger.error(f"缺少依赖: {', '.join(missing)}")
        logger.error("请运行: pip install " + " ".join(missing))
        return False
    
    return True

def check_trading_time(strict: bool = False):
    """
    检查是否为交易时间
    
    Args:
        strict: 严格模式，午休时间也返回False
    
    Returns:
        tuple: (is_trading_time: bool, reason: str)
    """
    now = datetime.now()
    
    # 检查是否为交易日
    if now.weekday() not in TRADING_CONFIG["trading_days"]:
        reason = f"非交易日 (周{now.weekday() + 1})"
        logger.warning(reason)
        return False, reason
    
    # 检查是否在交易时间内
    current_time = now.strftime("%H:%M")
    market_open = TRADING_CONFIG["market_open"]
    market_close = TRADING_CONFIG["market_close"]
    
    if current_time < market_open:
        reason = f"开盘前 (当前: {current_time}, 开盘: {market_open})"
        logger.warning(reason)
        return False, reason
    
    if current_time >= market_close:
        reason = f"收盘后 (当前: {current_time}, 收盘: {market_close})"
        logger.warning(reason)
        return False, reason
    
    # 检查是否为午休时间
    lunch_start = TRADING_CONFIG["lunch_start"]
    lunch_end = TRADING_CONFIG["lunch_end"]
    
    if lunch_start <= current_time < lunch_end:
        reason = f"午休时间 (当前: {current_time}, 午休: {lunch_start}-{lunch_end})"
        logger.info(reason)
        if strict:
            return False, reason
        # 非严格模式下，午休时间仍然可以执行，但数据可能不更新
        return True, reason
    
    return True, f"交易时间 (当前: {current_time})"

import signal
from contextlib import contextmanager

class TimeoutError(Exception):
    pass

@contextmanager
def timeout_handler(seconds, error_message="操作超时"):
    """超时控制上下文管理器"""
    def signal_handler(signum, frame):
        raise TimeoutError(error_message)
    
    # Windows不支持SIGALRM，使用简单的时间检查
    # 这里我们依赖requests的timeout参数来控制网络请求超时
    yield

def run_data_collection(date: str = None, timeout_seconds: int = 120):
    """
    运行数据采集（带超时控制）
    
    Args:
        date: 日期
        timeout_seconds: 单个数据源超时时间（秒）
    """
    logger.info("开始数据采集...")
    
    try:
        from core.data_engine import DataCollector
        
        collector = DataCollector()
        
        # 采集市场数据
        try:
            market_data = collector.collect_market_data(date)
            if not market_data.empty:
                logger.info(f"市场数据采集完成: {len(market_data)}条记录")
            else:
                logger.warning("市场数据采集失败或为空")
        except Exception as e:
            logger.error(f"市场数据采集异常: {e}")
            market_data = pd.DataFrame()
        
        # 采集板块数据
        try:
            sector_data = collector.collect_sector_data(date)
            if not sector_data.empty:
                logger.info(f"板块数据采集完成: {len(sector_data)}条记录")
            else:
                logger.warning("板块数据采集失败或为空")
        except Exception as e:
            logger.error(f"板块数据采集异常: {e}")
            sector_data = pd.DataFrame()
        
        # 采集个股数据
        try:
            stock_data = collector.collect_stock_data(date=date)
            if not stock_data.empty:
                logger.info(f"个股数据采集完成: {len(stock_data)}条记录")
            else:
                logger.warning("个股数据采集失败或为空")
        except Exception as e:
            logger.error(f"个股数据采集异常: {e}")
            stock_data = pd.DataFrame()
        
        # 采集资金流向数据
        try:
            capital_data = collector.collect_capital_flow(date)
            if not capital_data.empty:
                logger.info(f"资金流向数据采集完成: {len(capital_data)}条记录")
            else:
                logger.warning("资金流向数据采集失败或为空")
        except Exception as e:
            logger.error(f"资金流向数据采集异常: {e}")
            capital_data = pd.DataFrame()
        
        # 显示采集统计
        stats = collector.get_collection_stats()
        logger.info(f"采集统计: 缓存命中率 {stats['cache_hit_rate']:.2%}")
        
        # 检查是否有任何有效数据
        has_data = any([
            not market_data.empty,
            not sector_data.empty,
            not stock_data.empty,
            not capital_data.empty
        ])
        
        if not has_data:
            logger.error("所有数据采集失败")
            return None
        
        return {
            'market_data': market_data,
            'sector_data': sector_data,
            'stock_data': stock_data,
            'capital_data': capital_data,
            'collector': collector
        }
        
    except Exception as e:
        logger.error(f"数据采集失败: {e}", exc_info=True)
        return None

def run_data_analysis(collected_data: dict):
    """运行数据分析"""
    logger.info("开始数据分析...")
    
    try:
        from core.analyzer.market import MarketAnalyzer
        from core.analyzer.sector import SectorAnalyzer
        from core.analyzer.stock import StockAnalyzer
        from core.analyzer.capital import CapitalAnalyzer
        
        analysis_results = {}
        
        # 市场分析
        market_analyzer = MarketAnalyzer()
        market_analysis = market_analyzer.analyze(collected_data['market_data'])
        analysis_results['market'] = market_analysis
        # 为报告生成器提取扁平化的市场数据
        analysis_results['market_flat'] = _flatten_market_data(collected_data['market_data'])
        logger.info("市场分析完成")
        
        # 板块分析
        sector_analyzer = SectorAnalyzer()
        sector_analysis = sector_analyzer.analyze(collected_data['sector_data'])
        analysis_results['sector'] = sector_analysis
        # 为报告生成器提供热门板块
        analysis_results['hot_sectors'] = sector_analysis.get('hot_sectors', [])
        logger.info(f"板块分析完成: {len(sector_analysis.get('hot_sectors', []))}个热点板块")
        
        # 个股分析
        stock_analyzer = StockAnalyzer()
        stock_analysis = stock_analyzer.analyze(collected_data['stock_data'])
        analysis_results['stock'] = stock_analysis
        analysis_results['hot_stocks'] = stock_analysis.get('hot_stocks', [])
        logger.info(f"个股分析完成: {len(stock_analysis.get('hot_stocks', []))}个热点个股")
        
        # 资金流向分析
        capital_analyzer = CapitalAnalyzer()
        capital_analysis = capital_analyzer.analyze(collected_data['capital_data'])
        analysis_results['capital'] = capital_analysis
        # 为报告生成器提供资金流向数据
        analysis_results['capital_flow'] = _flatten_capital_data(collected_data['capital_data'], capital_analysis)
        logger.info("资金流向分析完成")
        
        # 涨停股分析
        try:
            limit_up_data = collected_data['collector'].collect_limit_up_stocks()
            analysis_results['limit_up'] = _process_limit_up_data(limit_up_data)
            logger.info(f"涨停股分析完成: {len(analysis_results['limit_up'])}只涨停股")
        except Exception as e:
            logger.warning(f"涨停股分析失败: {e}")
            analysis_results['limit_up'] = []
        
        return analysis_results
        
    except ImportError as e:
        logger.warning(f"分析模块未完全实现: {e}")
        return {
            'market': {'status': '模拟分析'},
            'market_flat': {},
            'sector': {'hot_sectors': []},
            'hot_sectors': [],
            'stock': {'hot_stocks': []},
            'hot_stocks': [],
            'capital': {'flow_summary': {}},
            'capital_flow': {},
            'limit_up': []
        }
    except Exception as e:
        logger.error(f"数据分析失败: {e}", exc_info=True)
        return None


def _flatten_market_data(market_data: pd.DataFrame) -> dict:
    """将市场数据扁平化为报告生成器期望的格式"""
    result = {}
    
    if market_data is None or market_data.empty:
        return result
    
    # 尝试从DataFrame中提取指数数据
    index_mapping = {
        '上证指数': ('sh', '000001'),
        '深证成指': ('sz', '399001'),
        '创业板指': ('cyb', '399006')
    }
    
    for idx, row in market_data.iterrows():
        name = str(row.get('名称', row.get('板块名称', '')))
        for index_name, (prefix, code) in index_mapping.items():
            if index_name in name or str(row.get('代码', '')).startswith(code):
                result[f'{prefix}_close'] = float(row.get('最新价', row.get('收盘价', 0)) or 0)
                result[f'{prefix}_change_percent'] = float(row.get('涨跌幅', 0) or 0)
                result[f'{prefix}_change'] = float(row.get('涨跌额', 0) or 0)
                break
    
    return result


def _flatten_capital_data(capital_data: pd.DataFrame, capital_analysis: dict) -> dict:
    """将资金流向数据扁平化"""
    result = {
        'main_net_inflow': 0,
        'super_net_inflow': 0,
        'large_net_inflow': 0,
        'medium_net_inflow': 0,
        'small_net_inflow': 0,
        'capital_leaders': []
    }
    
    if capital_data is None or capital_data.empty:
        return result
    
    # 计算总资金流向
    for col_name, result_key in [
        ('主力净流入', 'main_net_inflow'),
        ('超大单净流入', 'super_net_inflow'),
        ('大单净流入', 'large_net_inflow'),
        ('中单净流入', 'medium_net_inflow'),
        ('小单净流入', 'small_net_inflow')
    ]:
        if col_name in capital_data.columns:
            total = pd.to_numeric(capital_data[col_name], errors='coerce').sum()
            result[result_key] = total
    
    # 提取资金流入龙头
    if '主力净流入' in capital_data.columns and '名称' in capital_data.columns:
        sorted_data = capital_data.copy()
        sorted_data['_flow'] = pd.to_numeric(sorted_data['主力净流入'], errors='coerce')
        sorted_data = sorted_data.dropna(subset=['_flow'])
        sorted_data = sorted_data.sort_values('_flow', ascending=False)
        
        for _, row in sorted_data.head(5).iterrows():
            flow_value = row['_flow']
            result['capital_leaders'].append({
                '名称': row.get('名称', ''),
                'net_inflow': flow_value,
                'net_inflow_str': _format_amount(flow_value)
            })
    
    return result


def _process_limit_up_data(limit_up_data: pd.DataFrame) -> list:
    """处理涨停股数据"""
    if limit_up_data is None or limit_up_data.empty:
        return []
    
    result = []
    for _, row in limit_up_data.iterrows():
        stock_info = {
            '代码': str(row.get('代码', '')),
            '名称': str(row.get('名称', '')),
            '最新价': float(row.get('最新价', 0) or 0),
            '涨跌幅': float(row.get('涨跌幅', 0) or 0),
            '涨停时间': str(row.get('涨停时间', '-')),
            '封单额': float(row.get('封单额', 0) or 0),
            '换手率': float(row.get('换手率', 0) or 0),
            '流通市值': float(row.get('流通市值', 0) or 0),
            '涨停原因': str(row.get('涨停原因', row.get('所属行业', '其他'))),
            '风险等级': _assess_limit_up_risk(row)
        }
        result.append(stock_info)
    
    return result


def _assess_limit_up_risk(row: pd.Series) -> str:
    """评估涨停股风险等级"""
    try:
        seal = float(row.get('封单额', 0) or 0)
        turnover = float(row.get('换手率', 0) or 0)
        
        if seal > 1e8 and turnover < 10:
            return "低"
        elif seal > 5000e4 and turnover < 15:
            return "中"
        else:
            return "高"
    except:
        return "中"


def _format_amount(amount: float) -> str:
    """格式化金额"""
    if abs(amount) >= 1e8:
        return f"{amount/1e8:.2f}亿"
    elif abs(amount) >= 1e4:
        return f"{amount/1e4:.2f}万"
    return f"{amount:.2f}"

def generate_report(mode: str, analysis_results: dict, date: str = None):
    """生成报告"""
    logger.info(f"生成 {mode} 报告...")
    
    try:
        from core.reporter.generators import ReportGenerator
        
        generator = ReportGenerator()
        
        if mode == '30min':
            report = generator.generate_30min_report(analysis_results, date)
        elif mode == 'midday':
            report = generator.generate_midday_report(analysis_results, date)
        elif mode == 'daily':
            report = generator.generate_daily_report(analysis_results, date)
        else:
            report = generator.generate_summary_report(analysis_results, date)
        
        logger.info(f"报告生成完成，长度: {len(report)}字符")
        return report
        
    except ImportError as e:
        logger.warning(f"报告生成模块未完全实现: {e}")
        # 生成简单报告
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"股票分析专业版报告\n时间: {current_time}\n模式: {mode}\n状态: 系统开发中，功能即将上线\n"
    except Exception as e:
        logger.error(f"报告生成失败: {e}", exc_info=True)
        return None

def save_report(report: str, mode: str, date: str = None):
    """保存报告到文件"""
    if date is None:
        date = datetime.now().strftime(Constants.DATE_FORMAT)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    
    if mode == '30min':
        report_dir = REPORT_CONFIG["30min"]["output_dir"]
        filename = f"30min_report_{timestamp}.md"
    elif mode == 'midday':
        report_dir = REPORT_CONFIG["midday"]["output_dir"]
        filename = f"midday_report_{timestamp}.md"
    elif mode == 'daily':
        report_dir = REPORT_CONFIG["daily"]["output_dir"]
        filename = f"daily_report_{timestamp}.md"
    else:
        report_dir = BASE_DIR / "data" / "reports" / "custom"
        filename = f"report_{timestamp}.md"
    
    # 确保目录存在
    report_dir.mkdir(parents=True, exist_ok=True)
    
    filepath = report_dir / filename
    
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        logger.info(f"报告已保存到: {filepath}")
        return str(filepath)
    except Exception as e:
        logger.error(f"保存报告失败: {e}")
        return None

def push_report(report: str, mode: str):
    """推送报告"""
    logger.info(f"推送 {mode} 报告...")
    
    try:
        from core.reporter.notifier import ReportNotifier
        
        notifier = ReportNotifier()
        
        if mode == '30min':
            success = notifier.send_30min_report(report)
        elif mode == 'midday':
            success = notifier.send_midday_report(report)
        elif mode == 'daily':
            success = notifier.send_daily_report(report)
        else:
            success = notifier.send_custom_report(report, f"股票分析报告 - {mode}")
        
        if success:
            logger.info("报告推送成功")
        else:
            logger.warning("报告推送失败")
        
        return success
        
    except ImportError as e:
        logger.warning(f"报告推送模块未完全实现: {e}")
        return False
    except Exception as e:
        logger.error(f"报告推送失败: {e}", exc_info=True)
        return False

def run_test_mode():
    """运行测试模式"""
    logger.info("运行测试模式...")
    
    tests = [
        ("依赖检查", lambda: check_dependencies()),
        ("目录结构", lambda: logger.info(f"项目根目录: {BASE_DIR}")),
        ("交易时间检查", lambda: check_trading_time()[0]),
    ]
    
    all_passed = True
    for test_name, test_func in tests:
        try:
            result = test_func()
            if result is not False:
                logger.info(f"[OK] {test_name} 通过")
            else:
                logger.error(f"[ERROR] {test_name} 失败")
                all_passed = False
        except Exception as e:
            logger.error(f"[ERROR] {test_name} 异常: {e}")
            all_passed = False
    
    if all_passed:
        logger.info("所有测试通过!")
        return True
    else:
        logger.error("部分测试失败")
        return False


def run_environment_check():
    """大盘环境检查"""
    logger.info("运行大盘环境检查...")
    
    try:
        from core.analyzer.market.environment_analyzer import EnvironmentAnalyzer
        from core.reporter.templates.t1_reports import T1ReportGenerator
        
        analyzer = EnvironmentAnalyzer()
        result = analyzer.analyze()
        
        generator = T1ReportGenerator()
        report = generator.generate_environment_report({
            "timestamp": result.timestamp,
            "score": result.score,
            "level": result.level,
            "level_text": result.level_text,
            "tradable": result.tradable,
            "signals": result.signals,
            "warnings": result.warnings,
            "data": result.data,
        })
        
        return report
    except Exception as e:
        logger.error(f"大盘环境检查失败: {e}")
        return f"大盘环境检查失败: {e}"


def run_sector_scan():
    """板块扫描"""
    logger.info("运行板块扫描...")
    
    try:
        from core.analyzer.market.environment_analyzer import EnvironmentAnalyzer
        from core.analyzer.sector.hot_sector_filter import HotSectorFilter
        from core.reporter.templates.t1_reports import T1ReportGenerator
        
        env_analyzer = EnvironmentAnalyzer()
        env = env_analyzer.analyze()
        
        if not env.tradable:
            return f"大盘环境不佳，暂停板块扫描\n环境评分: {env.score}/100\n原因: {', '.join(env.warnings) if env.warnings else '环境不满足条件'}"
        
        sector_filter = HotSectorFilter()
        sectors = sector_filter.filter()
        
        sector_list = [
            {
                "name": s.name,
                "change": s.change,
                "rank": s.rank,
                "capital_inflow": s.capital_inflow,
                "up_ratio": s.up_ratio,
                "limit_up_count": s.limit_up_count,
                "score": s.score,
                "matches": s.matches,
            }
            for s in sectors
        ]
        
        generator = T1ReportGenerator()
        report = generator.generate_sector_report(sector_list)
        
        return report
    except Exception as e:
        logger.error(f"板块扫描失败: {e}")
        return f"板块扫描失败: {e}"


def run_stock_scan():
    """个股扫描"""
    logger.info("运行个股扫描...")
    
    try:
        from core.analyzer.sector.hot_sector_filter import HotSectorFilter
        from core.analyzer.stock.stock_selector import StockSelector
        from core.reporter.templates.t1_reports import T1ReportGenerator
        
        sector_filter = HotSectorFilter()
        sectors = sector_filter.filter()
        
        if not sectors:
            return "无符合条件的热点板块"
        
        stock_selector = StockSelector()
        stocks = stock_selector.select(sectors)
        
        stock_list = [
            {
                "code": s.code,
                "name": s.name,
                "sector": s.sector,
                "price": s.price,
                "change": s.change,
                "capital_inflow": s.capital_inflow,
                "inflow_ratio": s.inflow_ratio,
                "score": s.score,
                "buy_range": s.buy_range,
                "signals": s.signals,
            }
            for s in stocks
        ]
        
        generator = T1ReportGenerator()
        report = generator.generate_stock_report(stock_list)
        
        return report
    except Exception as e:
        logger.error(f"个股扫描失败: {e}")
        return f"个股扫描失败: {e}"


def run_signal_generation():
    """信号生成"""
    logger.info("运行信号生成...")
    
    try:
        from core.analyzer.strategy.t1_strategy import T1Strategy
        from core.reporter.templates.t1_reports import T1ReportGenerator
        
        strategy = T1Strategy()
        result = strategy.run_full_analysis()
        
        signals = result.get("buy_signals", [])
        
        generator = T1ReportGenerator()
        report = generator.generate_buy_signal_report(signals)
        
        return report
    except Exception as e:
        logger.error(f"信号生成失败: {e}")
        return f"信号生成失败: {e}"


def run_position_check():
    """持仓检查"""
    logger.info("运行持仓检查...")
    
    try:
        from core.analyzer.strategy.t1_strategy import T1Strategy
        from core.reporter.templates.t1_reports import T1ReportGenerator
        
        strategy = T1Strategy()
        signals = strategy.check_positions()
        
        generator = T1ReportGenerator()
        report = generator.generate_sell_signal_report(signals)
        
        return report
    except Exception as e:
        logger.error(f"持仓检查失败: {e}")
        return f"持仓检查失败: {e}"


def run_t1_full():
    """T+1完整流程"""
    logger.info("运行T+1完整流程...")
    
    try:
        from core.analyzer.strategy.t1_strategy import T1Strategy
        from core.reporter.templates.t1_reports import T1ReportGenerator
        
        strategy = T1Strategy()
        result = strategy.run_full_analysis()
        
        generator = T1ReportGenerator()
        report = generator.generate_t1_full_report(result)
        
        return report
    except Exception as e:
        logger.error(f"T+1完整流程失败: {e}")
        return f"T+1完整流程失败: {e}"


def _parse_date(date_str: str) -> str:
    """
    解析日期字符串，支持多种格式
    
    支持格式：
    - YYYYMMDD -> YYYY-MM-DD
    - YYYY-MM-DD -> YYYY-MM-DD
    - YYYY/MM/DD -> YYYY-MM-DD
    """
    if not date_str:
        return date_str
    
    date_str = date_str.strip()
    
    if len(date_str) == 8 and date_str.isdigit():
        return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
    
    if "-" in date_str:
        parts = date_str.split("-")
        if len(parts) == 3:
            return f"{parts[0]}-{parts[1].zfill(2)}-{parts[2].zfill(2)}"
    
    if "/" in date_str:
        parts = date_str.split("/")
        if len(parts) == 3:
            return f"{parts[0]}-{parts[1].zfill(2)}-{parts[2].zfill(2)}"
    
    return date_str


def run_history_collect(args):
    """历史数据采集 - v2.1新增"""
    logger.info("运行历史数据采集...")
    
    try:
        from core.data_engine.history_collectors import HistoryDataCollector
        from core.storage.history_storage import HistoryStorage
        
        collector = HistoryDataCollector()
        storage = HistoryStorage()
        
        start_date = _parse_date(args.start) if args.start else "2024-01-01"
        end_date = _parse_date(args.end) if args.end else datetime.now().strftime("%Y-%m-%d")
        
        results = []
        
        data_types = [args.type] if args.type != "all" else ["fund_flow", "dragon_list", "institution"]
        
        for data_type in data_types:
            if data_type == "fund_flow":
                result = collector.collect_fund_flow_history(
                    start_date, end_date,
                    scope=args.scope,
                    code=args.code
                )
                results.append(f"资金流向采集: {result.count}条记录")
                
            elif data_type == "dragon_list":
                result = collector.collect_dragon_list_history(
                    start_date, end_date,
                    code=args.code
                )
                results.append(f"龙虎榜采集: {result.count}条记录")
                
            elif data_type == "institution":
                result = collector.collect_institution_holding_history(
                    start_date, end_date,
                    code=args.code
                )
                results.append(f"机构持仓采集: {result.count}条记录")
        
        collector.close()
        storage.close()
        
        report = f"# 历史数据采集报告\n\n"
        report += f"**采集时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        report += f"**采集区间**: {start_date} ~ {end_date}\n\n"
        report += f"## 采集结果\n\n"
        for r in results:
            report += f"- {r}\n"
        
        return report
    except Exception as e:
        logger.error(f"历史数据采集失败: {e}")
        return f"历史数据采集失败: {e}"


def run_backtest_t1(args):
    """T+1策略回测 - v2.1新增"""
    logger.info("运行T+1策略回测...")
    
    try:
        from core.analyzer.history.fund_flow_backtest import FundFlowBacktest
        from core.reporter.templates.history_reports import HistoryReportGenerator
        
        backtest = FundFlowBacktest()
        
        start_date = _parse_date(args.start) if args.start else "2024-01-01"
        end_date = _parse_date(args.end) if args.end else datetime.now().strftime("%Y-%m-%d")
        
        result = backtest.backtest_t1_strategy(
            start_date, end_date,
            risk_control=True
        )
        
        generator = HistoryReportGenerator()
        report = generator.generate_backtest_report(result)
        
        generator.save_report(report, "backtest_t1")
        
        backtest.close()
        
        return report
    except Exception as e:
        logger.error(f"T+1策略回测失败: {e}")
        return f"T+1策略回测失败: {e}"


def run_history_report(args):
    """回溯报告生成 - v2.1新增"""
    logger.info("运行回溯报告生成...")
    
    try:
        from core.analyzer.history.fund_flow_backtest import FundFlowBacktest
        from core.analyzer.history.dragon_list_analyzer import DragonListAnalyzer
        from core.analyzer.history.institution_holding_analyzer import InstitutionHoldingAnalyzer
        from core.reporter.templates.history_reports import HistoryReportGenerator
        
        generator = HistoryReportGenerator()
        
        start_date = _parse_date(args.start) if args.start else "2024-01-01"
        end_date = _parse_date(args.end) if args.end else datetime.now().strftime("%Y-%m-%d")
        
        reports = []
        
        if args.type in ["fund_flow", "all"]:
            if args.code:
                backtest = FundFlowBacktest()
                data = backtest.analyze_fund_flow_trend(args.code, start_date, end_date)
                report = generator.generate_fund_flow_report(data)
                reports.append(("fund_flow", report))
                backtest.close()
        
        if args.type in ["dragon_list", "all"]:
            if args.code:
                analyzer = DragonListAnalyzer()
                data = analyzer.analyze_stock(args.code)
                report = generator.generate_dragon_list_report({
                    "code": data.code,
                    "name": data.name,
                    "total_appearances": data.total_appearances,
                    "avg_change_after_1d": data.avg_change_after_1d,
                    "avg_change_after_3d": data.avg_change_after_3d,
                    "avg_change_after_5d": data.avg_change_after_5d,
                    "win_rate_1d": data.win_rate_1d,
                    "win_rate_3d": data.win_rate_3d,
                    "win_rate_5d": data.win_rate_5d,
                    "top_buy_seats": data.top_buy_seats,
                    "top_sell_seats": data.top_sell_seats,
                    "institution_activity": data.institution_activity,
                })
                reports.append(("dragon_list", report))
                analyzer.close()
        
        if args.type in ["institution", "all"]:
            if args.code:
                analyzer = InstitutionHoldingAnalyzer()
                data = analyzer.analyze_stock(args.code)
                report = generator.generate_institution_report({
                    "code": data.code,
                    "name": data.name,
                    "total_institutions": data.total_institutions,
                    "total_holding_ratio": data.total_holding_ratio,
                    "recent_change": data.recent_change,
                    "change_ratio": data.change_ratio,
                    "institution_types": data.institution_types,
                    "holding_history": data.holding_history,
                })
                reports.append(("institution", report))
                analyzer.close()
        
        if not reports:
            return "请使用 --code 参数指定股票代码"
        
        combined_report = "# 历史回溯综合报告\n\n"
        combined_report += f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        combined_report += f"**股票代码**: {args.code}\n\n"
        combined_report += f"**分析区间**: {start_date} ~ {end_date}\n\n"
        combined_report += "---\n\n"
        
        for report_type, report in reports:
            combined_report += report + "\n\n---\n\n"
        
        generator.save_report(combined_report, "history_comprehensive")
        
        return combined_report
    except Exception as e:
        logger.error(f"回溯报告生成失败: {e}")
        return f"回溯报告生成失败: {e}"


def main():
    """主函数"""
    args = parse_args()
    
    print("=" * 60)
    print("股票分析专业版 v2.1")
    print("=" * 60)
    print(f"模式: {args.mode}")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # 测试模式
    if args.mode == 'test':
        success = run_test_mode()
        return 0 if success else 1
    
    # 检查依赖
    if not check_dependencies():
        return 1
    
    # v2.0 新增模式
    if args.mode == 'check_environment':
        report = run_environment_check()
        print("\n" + report)
        return 0
    
    if args.mode == 'scan_sectors':
        report = run_sector_scan()
        print("\n" + report)
        return 0
    
    if args.mode == 'scan_stocks':
        report = run_stock_scan()
        print("\n" + report)
        return 0
    
    if args.mode == 'generate_signals':
        report = run_signal_generation()
        print("\n" + report)
        return 0
    
    if args.mode == 'check_positions':
        report = run_position_check()
        print("\n" + report)
        return 0
    
    if args.mode == 't1_full':
        report = run_t1_full()
        print("\n" + report)
        return 0
    
    # v2.1 新增模式
    if args.mode == 'history_collect':
        report = run_history_collect(args)
        print("\n" + report)
        return 0
    
    if args.mode == 'backtest_t1':
        report = run_backtest_t1(args)
        print("\n" + report)
        return 0
    
    if args.mode == 'history_report':
        report = run_history_report(args)
        print("\n" + report)
        return 0
    
    # 检查交易时间（仅对实时模式，除非使用--force）
    if args.mode in ['30min', 'midday', 'collect', 'full']:
        is_trading, reason = check_trading_time()
        if not is_trading and not args.dry_run and not args.force:
            logger.warning(f"非交易时间，跳过执行: {reason}")
            print(f"\n跳过执行: {reason}")
            print("任务将在下一个交易时段自动执行。")
            print("提示: 使用 --force 参数可强制执行。")
            return 0
    
    # 试运行模式
    if args.dry_run:
        logger.info("试运行模式，不实际执行")
        print("将执行以下操作:")
        print(f"  1. 数据采集 (模式: {args.mode})")
        print(f"  2. 数据分析")
        print(f"  3. 报告生成")
        print(f"  4. 输出方式: {args.output}")
        return 0
    
    # 执行流程
    try:
        date = args.date or datetime.now().strftime(Constants.DATE_FORMAT)
        
        # 数据采集
        if args.mode in ['collect', 'analyze', 'report', '30min', 'midday', 'daily', 'full']:
            collected_data = run_data_collection(date)
            if collected_data is None:
                logger.error("数据采集失败，终止执行")
                return 1
        
        # 数据分析
        if args.mode in ['analyze', 'report', '30min', 'midday', 'daily', 'full']:
            analysis_results = run_data_analysis(collected_data)
            if analysis_results is None:
                logger.error("数据分析失败，终止执行")
                return 1
        
        # 报告生成
        if args.mode in ['report', '30min', 'midday', 'daily', 'full']:
            report_mode = args.mode if args.mode in ['30min', 'midday', 'daily'] else 'summary'
            report = generate_report(report_mode, analysis_results, date)
            if report is None:
                logger.error("报告生成失败，终止执行")
                return 1
            
            # 输出报告
            if args.output in ['console', 'both']:
                print("\n" + "=" * 60)
                print("分析报告:")
                print("=" * 60)
                # Windows控制台编码兼容处理：移除emoji字符
                import sys
                if sys.platform == 'win32':
                    safe_report = report.encode('gbk', errors='replace').decode('gbk')
                    print(safe_report)
                else:
                    print(report)
            
            # 保存报告
            if args.output in ['file', 'both', 'push']:
                filepath = save_report(report, report_mode, date)
                if filepath and args.verbose:
                    logger.info(f"报告文件: {filepath}")
            
            # 推送报告
            if args.output == 'push' or (args.output == 'both' and report_mode in ['30min', 'midday', 'daily']):
                push_success = push_report(report, report_mode)
                if not push_success and args.verbose:
                    logger.warning("报告推送失败")
        
        # 显示完成信息
        print("\n" + "=" * 60)
        print("执行完成!")
        print("=" * 60)
        
        return 0
        
    except KeyboardInterrupt:
        logger.info("用户中断执行")
        return 130
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        return 1

if __name__ == "__main__":
    sys.exit(main())