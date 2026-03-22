#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票分析专业版 - 数据维护脚本
功能：清理过期数据、优化数据库、备份重要数据
"""

import os
import sys
import sqlite3
import shutil
from datetime import datetime, timedelta
from pathlib import Path

# Windows控制台UTF-8编码设置
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# 项目路径
project_root = Path(__file__).parent.parent
data_dir = project_root / "data"
db_path = data_dir / "database" / "stock_data.db"
backup_dir = data_dir / "backups"
cache_dir = data_dir / "cache"
log_dir = data_dir / "logs"

def clean_old_data(days_to_keep=30):
    """清理过期数据"""
    print(f"🧹 清理 {days_to_keep} 天前的数据...")
    
    if not db_path.exists():
        print("⚠️ 数据库文件不存在，跳过清理")
        return
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).strftime('%Y-%m-%d')
    
    # 清理各表的过期数据
    tables = ['market_data', 'sector_data', 'stock_data', 'capital_flow', 'limit_up_stocks', 'news_data']
    total_deleted = 0
    
    for table in tables:
        try:
            cursor.execute(f"DELETE FROM {table} WHERE date < ?", (cutoff_date,))
            deleted = cursor.rowcount
            total_deleted += deleted
            print(f"  - {table}: 删除 {deleted} 条记录")
        except Exception as e:
            print(f"  - {table}: 清理失败 - {e}")
    
    conn.commit()
    conn.close()
    
    print(f"✅ 共删除 {total_deleted} 条过期记录")

def optimize_database():
    """优化数据库"""
    print("\n⚡ 优化数据库...")
    
    if not db_path.exists():
        print("⚠️ 数据库文件不存在，跳过优化")
        return
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # 执行VACUUM压缩数据库
    print("  - 执行VACUUM压缩...")
    cursor.execute("VACUUM")
    
    # 重建索引
    print("  - 重建索引...")
    cursor.execute("REINDEX")
    
    conn.close()
    print("✅ 数据库优化完成")

def backup_database():
    """备份数据库"""
    print("\n💾 备份数据库...")
    
    if not db_path.exists():
        print("⚠️ 数据库文件不存在，跳过备份")
        return
    
    backup_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = backup_dir / f"stock_data_{timestamp}.db"
    
    shutil.copy2(str(db_path), str(backup_file))
    
    # 保留最近7天的备份
    cutoff_time = datetime.now() - timedelta(days=7)
    for old_backup in backup_dir.glob("stock_data_*.db"):
        file_time = datetime.fromtimestamp(old_backup.stat().st_mtime)
        if file_time < cutoff_time:
            old_backup.unlink()
            print(f"  - 删除旧备份: {old_backup.name}")
    
    print(f"✅ 数据库已备份到: {backup_file.name}")

def clean_cache():
    """清理缓存文件"""
    print("\n🗑️ 清理缓存文件...")
    
    if not cache_dir.exists():
        print("  - 缓存目录不存在")
        return
    
    cutoff_time = datetime.now() - timedelta(hours=24)
    total_size = 0
    
    for cache_file in cache_dir.rglob("*"):
        if cache_file.is_file():
            file_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
            if file_time < cutoff_time:
                file_size = cache_file.stat().st_size
                cache_file.unlink()
                total_size += file_size
    
    print(f"✅ 清理缓存: {total_size / 1024 / 1024:.2f} MB")

def clean_logs():
    """清理日志文件"""
    print("\n📋 清理日志文件...")
    
    if not log_dir.exists():
        print("  - 日志目录不存在")
        return
    
    cutoff_time = datetime.now() - timedelta(days=7)
    total_size = 0
    
    for log_file in log_dir.rglob("*.log"):
        if log_file.is_file():
            file_time = datetime.fromtimestamp(log_file.stat().st_mtime)
            if file_time < cutoff_time:
                file_size = log_file.stat().st_size
                log_file.unlink()
                total_size += file_size
    
    print(f"✅ 清理日志: {total_size / 1024 / 1024:.2f} MB")

def main():
    """主函数"""
    print("=" * 60)
    print("📊 股票分析专业版 - 数据维护任务")
    print(f"⏰ 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # 确保数据目录存在
    data_dir.mkdir(parents=True, exist_ok=True)
    
    # 执行维护任务
    clean_old_data(days_to_keep=30)
    optimize_database()
    backup_database()
    clean_cache()
    clean_logs()
    
    print("\n" + "=" * 60)
    print("✅ 数据维护任务完成")
    print("=" * 60)

if __name__ == "__main__":
    main()
