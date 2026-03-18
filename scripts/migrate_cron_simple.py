#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时任务迁移脚本 - 简化版
"""

import json
from pathlib import Path

def main():
    print("股票分析专业版 - 定时任务迁移命令生成")
    print("=" * 60)
    
    # 定义迁移任务
    migration_tasks = [
        {
            "id": "stock-daily-analysis-1773209541896",
            "old_name": "东方财富30分钟资金热点监控",
            "new_name": "30分钟资金热点监控（整合版）",
            "schedule": "0,30 10,13,14 * * 1-5",
            "timezone": "Asia/Shanghai",
            "mode": "30min",
            "description": "30分钟资金热点监控（整合系统）"
        },
        {
            "id": "beeb753b-ecda-429d-bda7-f99037bf8cd4",
            "old_name": "盘中资金热点报告",
            "new_name": "盘中资金热点报告（整合版）",
            "schedule": "30 11,14 * * 1-5",
            "timezone": "Asia/Shanghai",
            "mode": "midday",
            "description": "盘中资金热点报告（整合系统）"
        },
        {
            "id": "f7f5ea95-5e36-4c30-80f2-1fdb4694da9d",
            "old_name": "A股每日交易报告生成",
            "new_name": "每日交易报告（整合版）",
            "schedule": "0 16 * * 1-5",
            "timezone": "Asia/Shanghai",
            "mode": "daily",
            "description": "每日交易报告（整合系统）"
        }
    ]
    
    print(f"需要迁移 {len(migration_tasks)} 个定时任务")
    print()
    
    # 生成迁移命令
    commands = []
    commands.append("# ==================================================")
    commands.append("# 股票分析专业版 - 定时任务迁移命令")
    commands.append("# ==================================================")
    commands.append("")
    commands.append("# 1. 更新现有任务到整合系统")
    commands.append("")
    
    for task in migration_tasks:
        command = f'''/cron update {task["id"]} \\
  name="{task['new_name']}" \\
  description="{task['description']}" \\
  message="执行{task['mode']}分析：请运行python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode {task['mode']} --output push，生成{task['mode']}分析报告。"'''
        commands.append(command)
        commands.append("")
    
    commands.append("# 2. 可选：创建新的数据维护任务")
    commands.append("")
    commands.append('''/cron add \\
  name="数据维护任务（整合版）" \\
  schedule="0 2 * * *" \\
  timezone="Asia/Shanghai" \\
  message="执行数据维护：请运行python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode maintenance，执行数据清理和维护任务。" \\
  delivery=feishu:oc_c4b2b0445bac7845c2a410f105734f04''')
    commands.append("")
    
    commands.append("# 3. 测试命令（手动执行验证）")
    commands.append("")
    commands.append("# 测试30分钟快报")
    commands.append("# python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode 30min --output console")
    commands.append("")
    commands.append("# 测试盘中报告")
    commands.append("# python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode midday --output console")
    commands.append("")
    commands.append("# 测试每日报告")
    commands.append("# python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode daily --output console")
    commands.append("")
    
    commands.append("# 4. 验证迁移结果")
    commands.append("")
    commands.append("# 查看当前定时任务")
    commands.append("# /cron list")
    commands.append("")
    commands.append("# 测试任务执行")
    commands.append("# /cron run <task_id>")
    commands.append("")
    
    # 保存命令文件
    project_root = Path(__file__).parent.parent
    commands_file = project_root / "migration_commands.txt"
    
    with open(commands_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(commands))
    
    print("✅ 迁移命令已生成！")
    print(f"文件位置: {commands_file}")
    print()
    print("=" * 60)
    print("迁移步骤:")
    print("1. 复制上述命令到OpenClaw中执行")
    print("2. 先测试新系统功能")
    print("3. 执行迁移命令")
    print("4. 验证定时任务列表")
    print()
    print("注意:")
    print("- 迁移前建议先备份当前配置")
    print("- 可以先测试新系统再迁移")
    print("- 迁移后可以暂时保留原任务（禁用状态）")
    
    return True

if __name__ == "__main__":
    main()