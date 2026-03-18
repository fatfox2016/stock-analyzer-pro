#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票分析专业版 - 每日报告运行脚本
调用A股每日行情分析系统采集数据，生成报告并推送飞书
"""

import os
import sys
import io

# 修复Windows控制台编码问题
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import json
import subprocess
from datetime import datetime
from pathlib import Path

# 项目路径
PROJECT_ROOT = Path(__file__).parent
A_STOCK_ANALYZER = PROJECT_ROOT.parent / "a-stock-analyzer"
DATA_DIR = Path.home() / "clawd-data" / "a-stock"
REPORTS_DIR = PROJECT_ROOT / "reports" / "daily"

def run_data_collection(date: str = None):
    """运行A股每日行情分析采集数据"""
    if date is None:
        date = datetime.now().strftime("%Y%m%d")
    
    print(f"📊 开始采集数据: {date}")
    print("=" * 60)
    
    # 调用A股每日行情分析系统
    cmd = [
        sys.executable,
        str(A_STOCK_ANALYZER / "main.py"),
        "--date", date
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=False, text=True, timeout=300)
        if result.returncode == 0:
            print("✅ 数据采集完成")
            return True
        else:
            print(f"❌ 数据采集失败: {result.returncode}")
            return False
    except Exception as e:
        print(f"❌ 数据采集异常: {e}")
        return False

def load_collected_data(date: str = None):
    """加载采集的数据"""
    if date is None:
        date = datetime.now().strftime("%Y%m%d")
    
    data = {
        "date": date,
        "market": {},
        "sectors": [],
        "limit_up": [],
        "news": []
    }
    
    # 加载市场数据
    daily_file = DATA_DIR / "daily" / f"daily_{date}.csv"
    if daily_file.exists():
        import pandas as pd
        df = pd.read_csv(daily_file, encoding='utf-8')
        if not df.empty:
            record = df.iloc[0].to_dict()
            data["market"] = {
                "sh_close": record.get("sh_close", 0),
                "sh_change_percent": record.get("sh_change_percent", 0),
                "sz_close": record.get("sz_close", 0),
                "sz_change_percent": record.get("sz_change_percent", 0),
                "cyb_close": record.get("cyb_close", 0),
                "cyb_change_percent": record.get("cyb_change_percent", 0),
                "total_volume": record.get("total_volume", 0),
                "total_amount": record.get("total_amount", 0)
            }
    
    # 加载板块数据 - UTF-8 with BOM
    sectors_file = DATA_DIR / "sectors" / f"sectors_{date}.csv"
    if sectors_file.exists():
        import pandas as pd
        # 读取时处理BOM
        with open(sectors_file, 'rb') as f:
            content = f.read()
            if content.startswith(b'\xef\xbb\xbf'):
                content = content[3:]
        
        from io import StringIO
        df = pd.read_csv(StringIO(content.decode('utf-8')))
        if not df.empty:
            sectors = []
            for _, row in df.iterrows():
                sector = {
                    "name": row.get("板块", row.get("名称", "未知")),
                    "change_percent": float(row.get("涨跌幅", 0)) if row.get("涨跌幅") else 0,
                    "turnover_rate": float(row.get("换手率", 0)) if row.get("换手率") else 0,
                    "net_inflow": row.get("净流入", 0)
                }
                sectors.append(sector)
            data["sectors"] = sectors
    
    # 加载涨停数据 - UTF-8 with BOM
    limit_up_file = DATA_DIR / "limit-up" / f"limit-up_{date}.csv"
    if limit_up_file.exists():
        import pandas as pd
        with open(limit_up_file, 'rb') as f:
            content = f.read()
            if content.startswith(b'\xef\xbb\xbf'):
                content = content[3:]
        
        from io import StringIO
        df = pd.read_csv(StringIO(content.decode('utf-8')))
        if not df.empty:
            limit_up = []
            for _, row in df.iterrows():
                stock = {
                    "code": row.get("代码", ""),
                    "name": row.get("名称", ""),
                    "change_percent": float(row.get("涨跌幅", 0)) if row.get("涨跌幅") else 0,
                    "reason": row.get("涨停原因", "市场资金推动"),
                    "risk_level": row.get("风险等级", "中")
                }
                limit_up.append(stock)
            data["limit_up"] = limit_up
    
    # 加载新闻数据 - UTF-8 with BOM
    news_file = DATA_DIR / "news" / f"news_{date}.csv"
    if news_file.exists():
        import pandas as pd
        with open(news_file, 'rb') as f:
            content = f.read()
            if content.startswith(b'\xef\xbb\xbf'):
                content = content[3:]
        
        from io import StringIO
        df = pd.read_csv(StringIO(content.decode('utf-8')))
        if not df.empty:
            news = []
            for _, row in df.iterrows():
                item = {
                    "title": row.get("标题", ""),
                    "source": row.get("来源", "")
                }
                news.append(item)
            data["news"] = news[:10]  # 只取前10条
    
    return data

def generate_report(data: dict) -> str:
    """生成每日报告"""
    date = data.get("date", datetime.now().strftime("%Y%m%d"))
    
    lines = []
    lines.append("# 📊 A股每日行情分析报告\n")
    lines.append(f"**交易日**: {date}\n")
    lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append("\n---\n")
    
    # 一、市场概况
    lines.append("## 一、市场概况\n")
    market = data.get("market", {})
    if market:
        lines.append("\n### 1.1 指数表现\n")
        lines.append("| 指数 | 收盘价 | 涨跌幅 |\n")
        lines.append("|------|--------|--------|\n")
        lines.append(f"| 上证指数 | {market.get('sh_close', 0):.2f} | {market.get('sh_change_percent', 0):+.2f}% |\n")
        lines.append(f"| 深证成指 | {market.get('sz_close', 0):.2f} | {market.get('sz_change_percent', 0):+.2f}% |\n")
        lines.append(f"| 创业板指 | {market.get('cyb_close', 0):.2f} | {market.get('cyb_change_percent', 0):+.2f}% |\n")
        
        if market.get("total_amount"):
            amount = market["total_amount"]
            if amount >= 1e12:
                amount_str = f"{amount/1e12:.2f}万亿"
            elif amount >= 1e8:
                amount_str = f"{amount/1e8:.2f}亿"
            else:
                amount_str = f"{amount/1e4:.2f}万"
            lines.append(f"\n**成交额**: {amount_str}元\n")
    else:
        lines.append("暂无市场数据\n")
    
    # 二、热门板块
    lines.append("\n## 二、热门板块\n")
    sectors = data.get("sectors", [])
    if sectors:
        lines.append("\n| 排名 | 板块名称 | 涨跌幅 | 换手率 |\n")
        lines.append("|------|----------|--------|--------|\n")
        for i, sector in enumerate(sectors[:10], 1):
            name = sector.get("板块名称", sector.get("name", "未知"))
            change = sector.get("涨跌幅", sector.get("change_percent", 0))
            turnover = sector.get("换手率", sector.get("turnover_rate", 0))
            lines.append(f"| {i} | {name} | {change:+.2f}% | {turnover:.2f}% |\n")
    else:
        lines.append("暂无板块数据\n")
    
    # 三、涨停个股
    lines.append("\n## 三、涨停个股分析\n")
    limit_up = data.get("limit_up", [])
    if limit_up:
        lines.append(f"\n**涨停总数**: {len(limit_up)}只\n")
        lines.append("\n### 涨停个股列表（前20只）\n")
        lines.append("\n| 股票代码 | 股票名称 | 涨停原因 | 风险等级 |\n")
        lines.append("|----------|----------|----------|----------|\n")
        for stock in limit_up[:20]:
            code = stock.get("股票代码", stock.get("code", ""))
            name = stock.get("股票名称", stock.get("name", ""))
            reason = stock.get("涨停原因", stock.get("reason", "市场资金推动"))
            risk = stock.get("风险等级", stock.get("risk_level", "中"))
            lines.append(f"| {code} | {name} | {reason} | {risk} |\n")
    else:
        lines.append("暂无涨停数据\n")
    
    # 四、重要新闻
    lines.append("\n## 四、重要新闻\n")
    news = data.get("news", [])
    if news:
        for i, item in enumerate(news[:5], 1):
            title = item.get("标题", item.get("title", ""))
            source = item.get("来源", item.get("source", ""))
            lines.append(f"{i}. **{title}** ({source})\n")
    else:
        lines.append("暂无重要新闻\n")
    
    # 五、操作建议
    lines.append("\n## 五、操作建议\n")
    if market:
        sh_change = market.get("sh_change_percent", 0)
        if sh_change > 1:
            lines.append("- 市场表现强势，可适当关注热点板块龙头股\n")
        elif sh_change > 0:
            lines.append("- 市场小幅上涨，建议观望为主，关注低位补涨机会\n")
        elif sh_change > -1:
            lines.append("- 市场小幅调整，注意控制仓位，等待企稳信号\n")
        else:
            lines.append("- 市场调整较大，建议谨慎操作，规避风险\n")
    
    if limit_up and len(limit_up) > 50:
        lines.append(f"- 涨停股较多({len(limit_up)}只)，市场情绪活跃，注意分化风险\n")
    
    lines.append("\n---\n")
    lines.append("*本报告由股票分析专业版自动生成，仅供参考，不构成投资建议。*\n")
    
    return "".join(lines)

def save_report(report: str, date: str = None):
    """保存报告到文件"""
    if date is None:
        date = datetime.now().strftime("%Y%m%d")
    
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    filename = f"daily_report_{date}_{timestamp}.md"
    filepath = REPORTS_DIR / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"📄 报告已保存: {filepath}")
    return str(filepath)

def push_to_feishu(report: str, date: str = None):
    """推送报告到飞书"""
    if date is None:
        date = datetime.now().strftime("%Y%m%d")
    
    print(f"📤 推送报告到飞书...")
    
    try:
        # 导入飞书推送模块
        sys.path.insert(0, str(PROJECT_ROOT))
        from core.reporter.notifier import ReportNotifier
        
        notifier = ReportNotifier()
        success = notifier.send_daily_report(report)
        
        if success:
            print("✅ 报告推送成功")
            return True
        else:
            print("❌ 报告推送失败")
            return False
    except Exception as e:
        print(f"❌ 推送异常: {e}")
        # 尝试使用飞书机器人直接发送
        try:
            import requests
            webhook_url = os.getenv("FEISHU_WEBHOOK_URL")
            if not webhook_url:
                print("⚠️ 未配置飞书Webhook URL")
                return False
            
            # 截取报告前4000字符（飞书限制）
            content = report[:4000] if len(report) > 4000 else report
            
            payload = {
                "msg_type": "text",
                "content": {
                    "text": content
                }
            }
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            if response.status_code == 200:
                print("✅ 通过Webhook推送成功")
                return True
            else:
                print(f"❌ Webhook推送失败: {response.text}")
                return False
        except Exception as e2:
            print(f"❌ Webhook推送异常: {e2}")
            return False

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='股票分析专业版 - 每日报告')
    parser.add_argument('--date', type=str, help='指定日期，格式: YYYYMMDD')
    parser.add_argument('--skip-collect', action='store_true', help='跳过数据采集，使用已有数据')
    parser.add_argument('--output', type=str, choices=['console', 'file', 'both', 'push'], 
                       default='both', help='输出方式')
    
    args = parser.parse_args()
    
    date = args.date or datetime.now().strftime("%Y%m%d")
    
    print("=" * 60)
    print("📊 股票分析专业版 - 每日报告")
    print("=" * 60)
    print(f"📅 日期: {date}")
    print(f"⏰ 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # 1. 数据采集
    if not args.skip_collect:
        if not run_data_collection(date):
            print("⚠️ 数据采集失败，尝试使用已有数据")
    
    # 2. 加载数据
    print("\n📊 加载分析数据...")
    data = load_collected_data(date)
    print(f"  - 市场数据: {'✅' if data.get('market') else '❌'}")
    print(f"  - 板块数据: {len(data.get('sectors', []))}条")
    print(f"  - 涨停数据: {len(data.get('limit_up', []))}条")
    print(f"  - 新闻数据: {len(data.get('news', []))}条")
    
    # 3. 生成报告
    print("\n📝 生成报告...")
    report = generate_report(data)
    print(f"  报告长度: {len(report)}字符")
    
    # 4. 输出报告
    if args.output in ['console', 'both']:
        print("\n" + "=" * 60)
        print(report)
    
    if args.output in ['file', 'both', 'push']:
        filepath = save_report(report, date)
    
    if args.output == 'push':
        push_to_feishu(report, date)
    
    print("\n" + "=" * 60)
    print("✅ 执行完成!")
    print("=" * 60)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
