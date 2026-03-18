#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票分析专业版 - 主调度脚本
"""

import os
import sys
import argparse
import logging
from datetime import datetime, timedelta
from pathlib import Path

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
    parser = argparse.ArgumentParser(description='股票分析专业版')
    
    # 运行模式
    parser.add_argument('--mode', type=str, 
                       choices=['collect', 'analyze', 'report', '30min', 'midday', 'daily', 'full', 'test'],
                       default='full',
                       help='运行模式: collect(采集), analyze(分析), report(报告), 30min(快报), midday(盘中), daily(每日), full(完整), test(测试)')
    
    # 数据参数
    parser.add_argument('--date', type=str,
                       help='指定日期，格式: YYYYMMDD')
    
    parser.add_argument('--start', type=str,
                       help='开始时间，格式: YYYYMMDD-HHMM')
    
    parser.add_argument('--end', type=str,
                       help='结束时间，格式: YYYYMMDD-HHMM')
    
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

def check_trading_time():
    """检查是否为交易时间"""
    now = datetime.now()
    
    # 检查是否为交易日
    if now.weekday() not in TRADING_CONFIG["trading_days"]:
        logger.warning("非交易日")
        return False
    
    # 检查是否在交易时间内
    current_time = now.strftime("%H:%M")
    market_open = TRADING_CONFIG["market_open"]
    market_close = TRADING_CONFIG["market_close"]
    
    if current_time < market_open or current_time >= market_close:
        logger.warning(f"非交易时间 (当前: {current_time}, 交易时间: {market_open}-{market_close})")
        return False
    
    # 检查是否为午休时间
    lunch_start = TRADING_CONFIG["lunch_start"]
    lunch_end = TRADING_CONFIG["lunch_end"]
    
    if lunch_start <= current_time < lunch_end:
        logger.info(f"午休时间 (当前: {current_time}, 午休: {lunch_start}-{lunch_end})")
        # 午休时间仍然可以执行，但数据可能不更新
    
    return True

def run_data_collection(date: str = None):
    """运行数据采集"""
    logger.info("开始数据采集...")
    
    try:
        from core.data_engine import DataCollector
        
        collector = DataCollector()
        
        # 采集市场数据
        market_data = collector.collect_market_data(date)
        if not market_data.empty:
            logger.info(f"市场数据采集完成: {len(market_data)}条记录")
        else:
            logger.warning("市场数据采集失败或为空")
        
        # 采集板块数据
        sector_data = collector.collect_sector_data(date)
        if not sector_data.empty:
            logger.info(f"板块数据采集完成: {len(sector_data)}条记录")
        else:
            logger.warning("板块数据采集失败或为空")
        
        # 采集个股数据
        stock_data = collector.collect_stock_data(date=date)
        if not stock_data.empty:
            logger.info(f"个股数据采集完成: {len(stock_data)}条记录")
        else:
            logger.warning("个股数据采集失败或为空")
        
        # 采集资金流向数据
        capital_data = collector.collect_capital_flow(date)
        if not capital_data.empty:
            logger.info(f"资金流向数据采集完成: {len(capital_data)}条记录")
        else:
            logger.warning("资金流向数据采集失败或为空")
        
        # 显示采集统计
        stats = collector.get_collection_stats()
        logger.info(f"采集统计: 缓存命中率 {stats['cache_hit_rate']:.2%}")
        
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
        # TODO: 实现分析引擎
        from core.analyzer.market import MarketAnalyzer
        from core.analyzer.sector import SectorAnalyzer
        from core.analyzer.stock import StockAnalyzer
        from core.analyzer.capital import CapitalAnalyzer
        
        analysis_results = {}
        
        # 市场分析
        market_analyzer = MarketAnalyzer()
        market_analysis = market_analyzer.analyze(collected_data['market_data'])
        analysis_results['market'] = market_analysis
        logger.info("市场分析完成")
        
        # 板块分析
        sector_analyzer = SectorAnalyzer()
        sector_analysis = sector_analyzer.analyze(collected_data['sector_data'])
        analysis_results['sector'] = sector_analysis
        logger.info(f"板块分析完成: {len(sector_analysis.get('hot_sectors', []))}个热点板块")
        
        # 个股分析
        stock_analyzer = StockAnalyzer()
        stock_analysis = stock_analyzer.analyze(collected_data['stock_data'])
        analysis_results['stock'] = stock_analysis
        logger.info(f"个股分析完成: {len(stock_analysis.get('hot_stocks', []))}个热点个股")
        
        # 资金流向分析
        capital_analyzer = CapitalAnalyzer()
        capital_analysis = capital_analyzer.analyze(collected_data['capital_data'])
        analysis_results['capital'] = capital_analysis
        logger.info("资金流向分析完成")
        
        return analysis_results
        
    except ImportError as e:
        logger.warning(f"分析模块未完全实现: {e}")
        # 返回模拟分析结果
        return {
            'market': {'status': '模拟分析'},
            'sector': {'hot_sectors': []},
            'stock': {'hot_stocks': []},
            'capital': {'flow_summary': {}}
        }
    except Exception as e:
        logger.error(f"数据分析失败: {e}", exc_info=True)
        return None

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
        ("依赖检查", check_dependencies),
        ("目录结构", lambda: logger.info(f"项目根目录: {BASE_DIR}")),
        ("交易时间检查", check_trading_time),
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

def main():
    """主函数"""
    args = parse_args()
    
    print("=" * 60)
    print("股票分析专业版")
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
    
    # 检查交易时间（仅对实时模式）
    if args.mode in ['30min', 'midday', 'collect', 'full']:
        if not check_trading_time() and not args.dry_run:
            logger.warning("非交易时间，跳过执行")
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