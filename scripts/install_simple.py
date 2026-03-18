#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票分析专业版 - 简化安装脚本
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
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
    
    project_root = Path(__file__).parent.parent
    directories = [
        project_root / "data" / "database",
        project_root / "data" / "cache",
        project_root / "data" / "reports" / "30min",
        project_root / "data" / "reports" / "midday",
        project_root / "data" / "reports" / "daily",
        project_root / "data" / "reports" / "alerts",
        project_root / "logs",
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
    
    return True

def create_config_files():
    """创建配置文件"""
    logger.info("创建配置文件...")
    
    project_root = Path(__file__).parent.parent
    
    # 创建基础配置文件
    config_content = '''# 股票分析专业版配置

# 数据源配置
DATA_SOURCES = {
    "eastmoney": {
        "enabled": True,
        "priority": 1,
        "timeout": 10,
        "retry_times": 3
    },
    "akshare": {
        "enabled": True,
        "priority": 2,
        "timeout": 15,
        "retry_times": 2
    },
    "tushare": {
        "enabled": True,
        "priority": 3,
        "timeout": 10,
        "retry_times": 3,
        "token": ""  # 需要填写tushare token
    }
}

# 缓存配置
CACHE_CONFIG = {
    "enabled": True,
    "ttl_minutes": 30,  # 缓存有效期（分钟）
    "memory_cache_size": 1000,  # 内存缓存条目数
    "disk_cache_dir": "data/cache"
}

# 数据库配置
DATABASE_CONFIG = {
    "path": "data/database/stock_analyzer.db",
    "echo": False
}

# 报告配置
REPORT_CONFIG = {
    "output_dir": "data/reports",
    "format": "markdown",
    "push_channels": ["feishu"],
    "feishu_chat_id": "oc_c4b2b0445bac7845c2a410f105734f04"
}

# 定时任务配置
TASK_CONFIG = {
    "30min_monitor": {
        "enabled": True,
        "schedule": "0,30 10,13,14 * * 1-5",
        "timezone": "Asia/Shanghai"
    },
    "midday_report": {
        "enabled": True,
        "schedule": "30 11,14 * * 1-5",
        "timezone": "Asia/Shanghai"
    },
    "daily_report": {
        "enabled": True,
        "schedule": "0 16 * * 1-5",
        "timezone": "Asia/Shanghai"
    }
}

# 常量定义
class Constants:
    TRADING_HOURS = {
        "morning_start": "09:30",
        "morning_end": "11:30",
        "afternoon_start": "13:00",
        "afternoon_end": "15:00"
    }
    TRADING_DAYS = [0, 1, 2, 3, 4]  # 周一至周五
    MARKET_INDICES = ["000001", "399001", "399006"]  # 上证、深证、创业板
'''
    
    config_file = project_root / "config" / "settings.py"
    try:
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write(config_content)
        logger.info(f"配置文件已创建: {config_file}")
        return True
    except Exception as e:
        logger.error(f"创建配置文件失败: {e}")
        return False

def create_test_script():
    """创建测试脚本"""
    logger.info("创建测试脚本...")
    
    project_root = Path(__file__).parent.parent
    test_script = project_root / "scripts" / "test.py"
    
    test_content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_imports():
    """测试导入"""
    print("测试导入模块...")
    
    modules = [
        "requests",
        "pandas",
        "numpy",
        "akshare",
        "sqlalchemy"
    ]
    
    for module in modules:
        try:
            __import__(module)
            print(f"  ✓ {module}")
        except ImportError as e:
            print(f"  ✗ {module}: {e}")
            return False
    
    return True

def test_directories():
    """测试目录结构"""
    print("\\n测试目录结构...")
    
    required_dirs = [
        "data/database",
        "data/cache",
        "data/reports/30min",
        "data/reports/midday",
        "data/reports/daily",
        "logs",
        "config"
    ]
    
    for dir_path in required_dirs:
        full_path = project_root / dir_path
        if full_path.exists():
            print(f"  ✓ {dir_path}")
        else:
            print(f"  ✗ {dir_path} (不存在)")
            return False
    
    return True

def test_config():
    """测试配置文件"""
    print("\\n测试配置文件...")
    
    config_file = project_root / "config" / "settings.py"
    if config_file.exists():
        print(f"  ✓ config/settings.py")
        
        # 尝试导入配置
        try:
            from config.settings import DATA_SOURCES, Constants
            print(f"    数据源数量: {len(DATA_SOURCES)}")
            print(f"    交易时间: {Constants.TRADING_HOURS['morning_start']}-{Constants.TRADING_HOURS['afternoon_end']}")
            return True
        except Exception as e:
            print(f"  ✗ 导入配置失败: {e}")
            return False
    else:
        print(f"  ✗ config/settings.py (不存在)")
        return False

def main():
    print("股票分析专业版 - 系统测试")
    print("=" * 50)
    
    tests = [
        ("模块导入", test_imports),
        ("目录结构", test_directories),
        ("配置文件", test_config)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\\n{test_name}:")
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"  测试异常: {e}")
            results.append((test_name, False))
    
    print("\\n" + "=" * 50)
    print("测试结果:")
    
    all_passed = True
    for test_name, success in results:
        status = "✓ 通过" if success else "✗ 失败"
        print(f"  {test_name}: {status}")
        if not success:
            all_passed = False
    
    if all_passed:
        print("\\n✅ 所有测试通过！系统安装成功。")
        print("\\n下一步:")
        print("1. 运行完整分析: python main.py --mode test")
        print("2. 生成30分钟快报: python main.py --mode 30min")
        print("3. 配置定时任务: python scripts/setup_cron.py")
    else:
        print("\\n❌ 测试失败，请检查安装过程。")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
'''
    
    try:
        with open(test_script, 'w', encoding='utf-8') as f:
            f.write(test_content)
        logger.info(f"测试脚本已创建: {test_script}")
        return True
    except Exception as e:
        logger.error(f"创建测试脚本失败: {e}")
        return False

def main():
    """主安装函数"""
    logger.info("开始安装股票分析专业版...")
    logger.info("=" * 50)
    
    # 检查Python版本
    if not check_python_version():
        return False
    
    # 安装依赖
    if not install_dependencies():
        return False
    
    # 创建目录结构
    if not create_directory_structure():
        return False
    
    # 创建配置文件
    if not create_config_files():
        return False
    
    # 创建测试脚本
    if not create_test_script():
        return False
    
    logger.info("=" * 50)
    logger.info("✅ 安装完成！")
    logger.info("")
    logger.info("下一步:")
    logger.info("1. 运行测试: python scripts/test.py")
    logger.info("2. 测试系统: python main.py --mode test")
    logger.info("3. 配置tushare token (如果需要): 编辑 config/settings.py")
    logger.info("4. 设置定时任务")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)