#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票分析专业版 - 安装脚本
"""

import os
import sys
import shutil
import logging
from pathlib import Path
import subprocess

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from config.settings import (
    BASE_DIR, DATA_DIR, DATABASE_PATH, CACHE_DIR, REPORTS_DIR, LOGS_DIR,
    DATA_SOURCES, Constants
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / "install.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def check_python_version():
    """检查Python版本"""
    import platform
    version = platform.python_version()
    logger.info(f"Python版本: {version}")
    
    major, minor, _ = map(int, version.split('.'))
    if major < 3 or (major == 3 and minor < 8):
        logger.error("需要Python 3.8或更高版本")
        return False
    
    return True

def install_dependencies():
    """安装依赖"""
    logger.info("安装依赖包...")
    
    dependencies = [
        "requests>=2.28.0",
        "pandas>=1.5.0",
        "numpy>=1.24.0",
        "akshare>=1.10.0",
        "tushare>=1.2.0",
        "beautifulsoup4>=4.11.0",
        "sqlalchemy>=2.0.0",
        "pyyaml>=6.0"
    ]
    
    try:
        # 使用pip安装
        cmd = [sys.executable, "-m", "pip", "install"] + dependencies
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info("依赖安装成功")
            return True
        else:
            logger.error(f"依赖安装失败: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"安装依赖时出错: {e}")
        return False

def create_directory_structure():
    """创建目录结构"""
    logger.info("创建目录结构...")
    
    directories = [
        DATA_DIR / "database",
        CACHE_DIR,
        REPORTS_DIR / "30min",
        REPORTS_DIR / "midday",
        REPORTS_DIR / "daily",
        REPORTS_DIR / "alerts",
        LOGS_DIR,
        project_root / "config",
        project_root / "scripts"
    ]
    
    for directory in directories:
        try:
            directory.mkdir(parents=True, exist_ok=True)
            logger.debug(f"创建目录: {directory}")
        except Exception as e:
            logger.error(f"创建目录失败 {directory}: {e}")
            return False
    
    logger.info("目录结构创建完成")
    return True

def create_config_files():
    """创建配置文件"""
    logger.info("创建配置文件...")
    
    config_files = {
        "sources.yaml": """# 数据源配置
data_sources:
  eastmoney_api:
    enabled: true
    priority: 1
    endpoints:
      fund_flow: "https://push2.eastmoney.com/api/qt/clist/get"
      sector_flow: "https://push2.eastmoney.com/api/qt/clist/get"
      stock_flow: "https://push2.eastmoney.com/api/qt/clist/get"
    timeout: 10
    retry_count: 3
    
  akshare:
    enabled: true
    priority: 2
    timeout: 10
    retry_count: 2
    
  tushare:
    enabled: false  # 需要token，默认禁用
    priority: 3
    token: ""  # 在此处填写你的tushare token
    timeout: 10
    retry_count: 2
""",
        
        "tasks.yaml": """# 任务调度配置
tasks:
  monitor_30min:
    enabled: true
    schedule: "0,30 10,13,14 * * 1-5"
    timezone: "Asia/Shanghai"
    command: "python main.py --mode 30min --output both"
    description: "30分钟资金热点监控"
    
  report_midday:
    enabled: true
    schedule: "30 11,14 * * 1-5"
    timezone: "Asia/Shanghai"
    command: "python main.py --mode midday --output both"
    description: "盘中报告"
    
  report_daily:
    enabled: true
    schedule: "0 16 * * 1-5"
    timezone: "Asia/Shanghai"
    command: "python main.py --mode daily --output both"
    description: "每日总结报告"
    
  data_maintenance:
    enabled: true
    schedule: "0 2 * * *"
    timezone: "Asia/Shanghai"
    command: "python scripts/maintenance.py"
    description: "数据维护"
""",
        
        "database.yaml": """# 数据库配置
database:
  url: "sqlite:///data/database/stock_analyzer.db"
  echo: false
  pool_size: 5
  max_overflow: 10
  pool_recycle: 3600
  
tables:
  market_data:
    columns:
      - name: date
        type: DATE
        nullable: false
      - name: index_code
        type: VARCHAR(10)
      - name: index_name
        type: VARCHAR(50)
      - name: close_price
        type: DECIMAL(10,2)
      - name: change_percent
        type: DECIMAL(5,2)
        
  sector_data:
    columns:
      - name: date
        type: DATE
        nullable: false
      - name: sector_code
        type: VARCHAR(20)
      - name: sector_name
        type: VARCHAR(100)
      - name: change_percent
        type: DECIMAL(5,2)
      - name: capital_net
        type: BIGINT
"""
    }
    
    config_dir = project_root / "config"
    
    for filename, content in config_files.items():
        filepath = config_dir / filename
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"创建配置文件: {filename}")
        except Exception as e:
            logger.error(f"创建配置文件失败 {filename}: {e}")
            return False
    
    return True

def initialize_database():
    """初始化数据库"""
    logger.info("初始化数据库...")
    
    try:
        import sqlalchemy as sa
        from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, Float, Date, DateTime, BigInteger
        
        # 创建数据库引擎
        engine = create_engine(f"sqlite:///{DATABASE_PATH}")
        metadata = MetaData()
        
        # 定义数据表
        tables = {
            "market_data": Table(
                "market_data", metadata,
                Column("id", Integer, primary_key=True),
                Column("date", Date, nullable=False),
                Column("index_code", String(10)),
                Column("index_name", String(50)),
                Column("close_price", Float),
                Column("change", Float),
                Column("change_percent", Float),
                Column("volume", BigInteger),
                Column("amount", BigInteger),
                Column("created_at", DateTime, default=sa.func.now()),
                Column("updated_at", DateTime, default=sa.func.now(), onupdate=sa.func.now())
            ),
            
            "sector_data": Table(
                "sector_data", metadata,
                Column("id", Integer, primary_key=True),
                Column("date", Date, nullable=False),
                Column("sector_code", String(20)),
                Column("sector_name", String(100)),
                Column("sector_type", String(20)),
                Column("change_percent", Float),
                Column("volume", BigInteger),
                Column("amount", BigInteger),
                Column("capital_inflow", BigInteger),
                Column("capital_outflow", BigInteger),
                Column("capital_net", BigInteger),
                Column("created_at", DateTime, default=sa.func.now()),
                Column("updated_at", DateTime, default=sa.func.now(), onupdate=sa.func.now())
            ),
            
            "stock_data": Table(
                "stock_data", metadata,
                Column("id", Integer, primary_key=True),
                Column("date", Date, nullable=False),
                Column("stock_code", String(10)),
                Column("stock_name", String(50)),
                Column("close_price", Float),
                Column("change", Float),
                Column("change_percent", Float),
                Column("volume", BigInteger),
                Column("amount", BigInteger),
                Column("high", Float),
                Column("low", Float),
                Column("open", Float),
                Column("capital_main_net", BigInteger),
                Column("capital_super_net", BigInteger),
                Column("capital_retail_net", BigInteger),
                Column("pe_ratio", Float),
                Column("pb_ratio", Float),
                Column("created_at", DateTime, default=sa.func.now()),
                Column("updated_at", DateTime, default=sa.func.now(), onupdate=sa.func.now())
            ),
            
            "capital_flow": Table(
                "capital_flow", metadata,
                Column("id", Integer, primary_key=True),
                Column("date", Date, nullable=False),
                Column("time", String(10)),
                Column("market_type", String(20)),
                Column("capital_total", BigInteger),
                Column("capital_main", BigInteger),
                Column("capital_super", BigInteger),
                Column("capital_large", BigInteger),
                Column("capital_medium", BigInteger),
                Column("capital_small", BigInteger),
                Column("created_at", DateTime, default=sa.func.now()),
                Column("updated_at", DateTime, default=sa.func.now(), onupdate=sa.func.now())
            ),
            
            "watchlist": Table(
                "watchlist", metadata,
                Column("id", Integer, primary_key=True),
                Column("stock_code", String(10), unique=True),
                Column("stock_name", String(50)),
                Column("added_at", DateTime, default=sa.func.now()),
                Column("notes", String(200))
            )
        }
        
        # 创建所有表
        metadata.create_all(engine)
        
        logger.info("数据库初始化完成")
        return True
        
    except ImportError as e:
        logger.error(f"数据库初始化失败，缺少依赖: {e}")
        logger.info("请先安装依赖: pip install sqlalchemy")
        return False
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        return False

def create_sample_scripts():
    """创建示例脚本"""
    logger.info("创建示例脚本...")
    
    scripts = {
        "test_connection.py": '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试数据源连接
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.data_engine import DataCollector

def test_data_sources():
    """测试数据源连接"""
    print("测试数据源连接...")
    print("=" * 50)
    
    collector = DataCollector()
    
    # 测试市场数据
    print("1. 测试市场数据采集...")
    market_data = collector.collect_market_data()
    if not market_data.empty:
        print(f"   成功采集 {len(market_data)} 条市场数据")
        print(f"   示例数据:")
        print(market_data.head().to_string())
    else:
        print("   市场数据采集失败")
    
    print("\\n2. 测试板块数据采集...")
    sector_data = collector.collect_sector_data()
    if not sector_data.empty:
        print(f"   成功采集 {len(sector_data)} 条板块数据")
    else:
        print("   板块数据采集失败")
    
    print("\\n3. 测试个股数据采集...")
    stock_data = collector.collect_stock_data()
    if not stock_data.empty:
        print(f"   成功采集 {len(stock_data)} 条个股数据")
    else:
        print("   个股数据采集失败")
    
    print("\\n4. 采集统计信息:")'''
    stats = collector.get_collection_stats()
    print(f"   缓存命中率: {stats['cache_hit_rate']:.2%}")
    print(f"   数据源状态:")
    for source, status in stats['source_status'].items():
        print(f"     - {source}: {'启用' if status['enabled'] else '禁用'}")
    
    print("\\n测试完成!")
    return True

if __name__ == "__main__":
    success = test_data_sources()
    sys.exit(0 if success else 1)
""",
        
        "quick_start.py": """#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速启动脚本
"""

import sys
from pathlib import Path
from datetime import datetime

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def quick_start():
    \"\"\"快速启动\"\"\"
    print("股票分析专业版 - 快速启动")
    print("=" * 50)
    
    print("\\n可用命令:")
    print("1. 数据采集测试")
    print("   python scripts/test_connection.py")
    
    print("\\n2. 运行完整分析流程")
    print("   python main.py --mode full")
    
    print("\\n3. 生成30分钟快报")
    print("   python main.py --mode 30min")
    
    print("\\n4. 生成盘中报告")
    print("   python main.py --mode midday")
    
    print("\\n5. 生成每日总结")
    print("   python main.py --mode daily")
    
    print("\\n6. 测试系统")
    print("   python main.py --mode test")
    
    print("\\n7. 查看帮助")
    print("   python main.py --help")
    
    print("\\n当前时间:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("\\n开始使用吧!")

if __name__ == "__main__":
    quick_start()
"""
    }
    
    scripts_dir = project_root / "scripts"
    
    for filename, content in scripts.items():
        filepath = scripts_dir / filename
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # 设置执行权限（在Unix-like系统上）
            if os.name != 'nt':
                os.chmod(filepath, 0o755)
            
            logger.info(f"创建脚本: {filename}")
        except Exception as e:
            logger.error(f"创建脚本失败 {filename}: {e}")
    
    return True

def setup_cron_jobs():
    """设置定时任务"""
    logger.info("设置定时任务...")
    
    try:
        import yaml
        
        config_dir = project_root / "config"
        tasks_file = config_dir / "tasks.yaml"
        
        if not tasks_file.exists():
            logger.warning("任务配置文件不存在，跳过定时任务设置")
            return True
        
        with open(tasks_file, 'r', encoding='utf-8') as f:
            tasks_config = yaml.safe_load(f)
        
        if not tasks_config or 'tasks' not in tasks_config:
            logger.warning("任务配置为空，跳过定时任务设置")
            return True
        
        logger.info("定时任务配置:")
        for task_name, task_config in tasks_config['tasks'].items():
            if task_config.get('enabled', False):
                logger.info(f"  • {task_name}: {task_config.get('schedule', 'N/A')}")
                logger.info(f"    命令: {task_config.get('command', 'N/A')}")
        
        logger.info("\\n注意: 定时任务需要手动配置到OpenClaw cron系统")
        logger.info("使用命令: cron add --name <任务名> --schedule \"cron:<表达式>\" --payload \"systemEvent:<命令>\"")
        
        return True
        
    except ImportError:
        logger.warning("PyYAML未安装，跳过定时任务配置")
        return True
    except Exception as e:
        logger.error(f"定时任务配置失败: {e}")
        return False

def main():
    """主安装函数"""
    print("=" * 60)
    print("股票分析专业版 - 安装程序")
    print("=" * 60)
    
    steps = [
        ("检查Python版本", check_python_version),
        ("安装依赖包", install_dependencies),
        ("创建目录结构", create_directory_structure),
        ("创建配置文件", create_config_files),
        ("初始化数据库", initialize_database),
        ("创建示例脚本", create_sample_scripts),
        ("设置定时任务", setup_cron_jobs)
    ]
    
    results = []
    for step_name, step_func in steps:
        print(f"\\n执行: {step_name}...")
        try:
            success = step_func()
            status = "成功" if success else "失败"
            results.append((step_name, success, status))
            
            if success:
                print(f"  ✓ {step_name} {status}")
            else:
                print(f"  ✗ {step_name} {status}")
                
        except Exception as e:
            print(f"  ✗ {step_name} 异常: {e}")
            results.append((step_name, False, f"异常: {e}"))
    
    # 显示安装结果
    print("\\n" + "=" * 60)
    print("安装结果:")
    print("=" * 60)
    
    all_success = True
    for step_name, success, status in results:
        if success:
            print(f"✓ {step_name}: {status}")
        else:
            print(f"✗ {step_name}: {status}")
            all_success = False
    
    print("\\n" + "=" * 60)
    if all_success:
        print("安装完成!")
        print("\\n下一步:")
        print("1. 运行测试: python scripts/test_connection.py")
        print("2. 快速开始: python scripts/quick_start.py")
        print("3. 查看帮助: python main.py --help")
    else:
        print("安装过程中出现错误，请检查日志")
        print("日志文件:", LOGS_DIR / "install.log")
    
    print("=" * 60)
    
    return 0 if all_success else 1

if __name__ == "__main__":
    sys.exit(main())