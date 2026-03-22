# 股票分析专业版配置

from pathlib import Path

# 基础路径
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "database" / "stock_analyzer.db"
CACHE_DIR = DATA_DIR / "cache"
REPORTS_DIR = DATA_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"

# 日志配置
LOG_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": LOGS_DIR / "stock_analyzer.log"
}

# 交易配置
TRADING_CONFIG = {
    "trading_days": [0, 1, 2, 3, 4],  # 周一至周五
    "trading_hours": {
        "morning_start": "09:30",
        "morning_end": "11:30",
        "afternoon_start": "13:00",
        "afternoon_end": "15:00"
    },
    "market_indices": ["000001", "399001", "399006"],  # 上证、深证、创业板
    # 兼容旧代码的键
    "market_open": "09:30",
    "market_close": "15:00",
    "lunch_start": "11:30",
    "lunch_end": "13:00"
}

# 报告配置
REPORT_CONFIG = {
    "output_dir": REPORTS_DIR,
    "format": "markdown",
    "push_channels": ["feishu"],
    "feishu_chat_id": "oc_c4b2b0445bac7845c2a410f105734f04",
    "templates": {
        "30min": "30分钟快报模板",
        "midday": "盘中报告模板",
        "daily": "每日总结模板"
    },
    # 各类型报告的输出目录
    "30min": {
        "output_dir": REPORTS_DIR / "30min"
    },
    "midday": {
        "output_dir": REPORTS_DIR / "midday"
    },
    "daily": {
        "output_dir": REPORTS_DIR / "daily"
    }
}

# 数据源配置
DATA_SOURCES = {
    "pytdx": {
        "enabled": True,
        "priority": 0,
        "timeout": 10,
        "retry_times": 3,
        "description": "通达信数据源 - 零反爬、极致稳定，全品类数据",
        "data_types": ["market", "sector", "stocks", "limit_up", "capital_flow"]
    },
    "sina": {
        "enabled": True,
        "priority": 1,
        "timeout": 10,
        "retry_times": 2,
        "description": "新浪财经数据源 - 市场指数数据备用",
        "data_types": ["market"]
    },
    "miaoxiang": {
        "enabled": True,
        "priority": 2,
        "timeout": 30,
        "retry_times": 3,
        "description": "东方财富妙想AI数据源 - 板块/涨停股/资金流向",
        "data_types": ["sector", "limit_up", "capital_flow"]
    },
    "wencai": {
        "enabled": False,
        "priority": 3,
        "timeout": 10,
        "retry_times": 3,
        "description": "问财(同花顺)数据源 - 已禁用(连接不稳定)"
    },
    "eastmoney_web": {
        "enabled": False,
        "priority": 4,
        "timeout": 15,
        "retry_times": 2,
        "description": "东方财富Web - 已禁用(连接不稳定)"
    }
}

# 缓存配置
CACHE_CONFIG = {
    "enabled": True,
    "ttl_minutes": 30,  # 缓存有效期（分钟）
    "memory_cache_size": 1000,  # 内存缓存条目数
    "disk_cache_dir": str(CACHE_DIR),
    # 兼容旧代码的结构
    "memory": {
        "enabled": True,
        "ttl": 1800,
        "max_size": 1000
    }
}

# 数据库配置
DATABASE_CONFIG = {
    "path": str(DATABASE_PATH),
    "echo": False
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

# 常量定义（兼容旧代码）
class Constants:
    TRADING_HOURS = TRADING_CONFIG["trading_hours"]
    TRADING_DAYS = TRADING_CONFIG["trading_days"]
    MARKET_INDICES = TRADING_CONFIG["market_indices"]
    DATE_FORMAT = "%Y%m%d"
    DATETIME_FORMAT = "%Y%m%d-%H%M"
