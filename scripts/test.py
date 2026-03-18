#!/usr/bin/env python3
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
    print("\n测试目录结构...")
    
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
    print("\n测试配置文件...")
    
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
        print(f"\n{test_name}:")
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"  测试异常: {e}")
            results.append((test_name, False))
    
    print("\n" + "=" * 50)
    print("测试结果:")
    
    all_passed = True
    for test_name, success in results:
        status = "✓ 通过" if success else "✗ 失败"
        print(f"  {test_name}: {status}")
        if not success:
            all_passed = False
    
    if all_passed:
        print("\n✅ 所有测试通过！系统安装成功。")
        print("\n下一步:")
        print("1. 运行完整分析: python main.py --mode test")
        print("2. 生成30分钟快报: python main.py --mode 30min")
        print("3. 配置定时任务: python scripts/setup_cron.py")
    else:
        print("\n❌ 测试失败，请检查安装过程。")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
