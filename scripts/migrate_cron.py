#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时任务迁移脚本 - 将原有独立skill的定时任务迁移到整合系统
"""

import json
import sys
import os
from pathlib import Path

def get_current_cron_jobs():
    """获取当前定时任务配置"""
    print("获取当前定时任务配置...")
    
    # 这里应该调用OpenClaw API获取当前cron配置
    # 由于我们无法直接调用，我将基于已知配置创建迁移计划
    
    current_jobs = [
        {
            "id": "stock-daily-analysis-1773209541896",
            "name": "东方财富30分钟资金热点监控",
            "description": "每30分钟执行东方财富30分钟资金热点分析",
            "schedule": "0,30 10,13,14 * * 1-5",
            "timezone": "Asia/Shanghai",
            "old_command": "python C:/Users/Administrator/clawd/skills/eastmoney-30min-fundflow/optimized_main.py --mode 30min --output both",
            "new_mode": "30min",
            "new_description": "30分钟资金热点监控（整合版）"
        },
        {
            "id": "beeb753b-ecda-429d-bda7-f99037bf8cd4",
            "name": "盘中资金热点报告",
            "description": "上午11:30和下午14:30推送盘中资金热点报告",
            "schedule": "30 11,14 * * 1-5",
            "timezone": "Asia/Shanghai",
            "old_command": "python C:/Users/Administrator/clawd/skills/eastmoney-30min-fundflow/optimized_main.py --mode midday --output both",
            "new_mode": "midday",
            "new_description": "盘中资金热点报告（整合版）"
        },
        {
            "id": "f7f5ea95-5e36-4c30-80f2-1fdb4694da9d",
            "name": "A股每日交易报告生成",
            "description": "每日16:00执行A股每日行情分析skill",
            "schedule": "0 16 * * 1-5",
            "timezone": "Asia/Shanghai",
            "old_command": "python C:/Users/Administrator/clawd/skills/a-stock-analyzer/main.py",
            "new_mode": "daily",
            "new_description": "每日交易报告（整合版）"
        }
    ]
    
    print(f"找到 {len(current_jobs)} 个定时任务")
    for job in current_jobs:
        print(f"  - {job['name']}: {job['schedule']}")
    
    return current_jobs

def generate_migration_plan(current_jobs):
    """生成迁移计划"""
    print("\n生成迁移计划...")
    
    migration_plan = {
        "tasks_to_update": [],
        "tasks_to_remove": [],
        "new_tasks": [],
        "backup_plan": []
    }
    
    for job in current_jobs:
        # 更新现有任务
        update_info = {
            "old_job_id": job["id"],
            "old_name": job["name"],
            "new_name": f"{job['name']}（整合版）",
            "old_command": job["old_command"],
            "new_command": f"python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode {job['new_mode']} --output push",
            "schedule": job["schedule"],
            "timezone": job["timezone"],
            "description": job["new_description"]
        }
        
        migration_plan["tasks_to_update"].append(update_info)
        
        # 备份计划（保留原任务，但禁用）
        backup_info = {
            "job_id": job["id"],
            "name": f"{job['name']}（旧版-已禁用）",
            "action": "disable",
            "reason": "迁移到整合系统"
        }
        migration_plan["backup_plan"].append(backup_info)
    
    # 添加新的维护任务
    new_task = {
        "name": "数据维护任务",
        "description": "每日凌晨执行数据维护和清理",
        "schedule": "0 2 * * *",
        "timezone": "Asia/Shanghai",
        "command": "python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode maintenance",
        "new_mode": "maintenance"
    }
    migration_plan["new_tasks"].append(new_task)
    
    return migration_plan

def generate_openclaw_commands(migration_plan):
    """生成OpenClaw命令"""
    print("\n生成OpenClaw迁移命令...")
    
    commands = []
    
    # 1. 首先创建新任务
    commands.append("# 1. 创建新的整合系统任务")
    
    for task in migration_plan["new_tasks"]:
        cron_command = f'''/cron add \\
  name="{task['name']}" \\
  schedule="{task['schedule']}" \\
  timezone="{task['timezone']}" \\
  message="执行数据维护：请运行{task['command']}，执行数据清理和维护任务。" \\
  delivery=feishu:oc_c4b2b0445bac7845c2a410f105734f04'''
        commands.append(cron_command)
    
    # 2. 更新现有任务
    commands.append("\n# 2. 更新现有任务到整合系统")
    
    for task in migration_plan["tasks_to_update"]:
        update_command = f"""/cron update {task['old_job_id']} \\
  name="{task['new_name']}" \\
  description="{task['description']}" \\
  message="执行{task['new_mode']}分析：请运行{task['new_command']}，生成{task['new_mode']}分析报告。\""""
        commands.append(update_command)
    
    # 3. 备份计划（禁用旧任务）
    commands.append("\n# 3. 备份计划（可选）- 禁用旧任务")
    
    for backup in migration_plan["backup_plan"]:
        disable_command = f'''# /cron update {backup['job_id']} enabled=false  # {backup['reason']}'''
        commands.append(disable_command)
    
    # 4. 测试命令
    commands.append("\n# 4. 测试命令")
    commands.append("# 测试30分钟快报")
    commands.append("python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode 30min --output console")
    
    commands.append("\n# 测试盘中报告")
    commands.append("python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode midday --output console")
    
    commands.append("\n# 测试每日报告")
    commands.append("python C:/Users/Administrator/clawd/skills/stock-analyzer-pro/main.py --mode daily --output console")
    
    return commands

def save_migration_files(migration_plan, commands):
    """保存迁移文件"""
    print("\n保存迁移文件...")
    
    project_root = Path(__file__).parent.parent
    migration_dir = project_root / "migration"
    migration_dir.mkdir(exist_ok=True)
    
    # 保存迁移计划
    plan_file = migration_dir / "migration_plan.json"
    with open(plan_file, 'w', encoding='utf-8') as f:
        json.dump(migration_plan, f, ensure_ascii=False, indent=2)
    print(f"  迁移计划已保存: {plan_file}")
    
    # 保存命令文件
    commands_file = migration_dir / "migration_commands.txt"
    with open(commands_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(commands))
    print(f"  命令文件已保存: {commands_file}")
    
    # 创建回滚脚本
    rollback_script = migration_dir / "rollback.py"
    rollback_content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
回滚脚本 - 如果需要恢复到原系统
"""

import json
from pathlib import Path

def main():
    print("回滚脚本 - 恢复到原系统")
    print("=" * 50)
    
    project_root = Path(__file__).parent.parent
    plan_file = project_root / "migration" / "migration_plan.json"
    
    if not plan_file.exists():
        print("错误: 找不到迁移计划文件")
        return False
    
    with open(plan_file, 'r', encoding='utf-8') as f:
        migration_plan = json.load(f)
    
    print("回滚步骤:")
    print("1. 重新启用原任务")
    for backup in migration_plan.get("backup_plan", []):
        print(f"   /cron update {backup['job_id']} enabled=true")
    
    print("\\n2. 删除新增的整合任务")
    for task in migration_plan.get("new_tasks", []):
        print(f"   # 需要手动删除任务: {task.get('name', '未知')}")
    
    print("\\n3. 恢复原命令")
    for task in migration_plan.get("tasks_to_update", []):
        print(f"   /cron update {task['old_job_id']} message=\\"执行原任务: {task['old_command']}\\"")
    
    print("\\n注意: 需要手动执行上述命令")
    return True

if __name__ == "__main__":
    main()
'''
    
    with open(rollback_script, 'w', encoding='utf-8') as f:
        f.write(rollback_content)
    print(f"  回滚脚本已保存: {rollback_script}")
    
    return True

def main():
    """主函数"""
    print("股票分析专业版 - 定时任务迁移工具")
    print("=" * 50)
    
    # 获取当前配置
    current_jobs = get_current_cron_jobs()
    
    # 生成迁移计划
    migration_plan = generate_migration_plan(current_jobs)
    
    # 生成命令
    commands = generate_openclaw_commands(migration_plan)
    
    # 保存文件
    save_migration_files(migration_plan, commands)
    
    print("\n" + "=" * 50)
    print("✅ 迁移计划生成完成！")
    print("\n下一步:")
    print("1. 查看迁移命令: cat migration/migration_commands.txt")
    print("2. 执行迁移命令（复制到OpenClaw中执行）")
    print("3. 测试新系统: python main.py --mode test")
    print("4. 验证定时任务: /cron list")
    print("\n注意: 迁移前建议先备份当前配置")
    
    return True

if __name__ == "__main__":
    main()