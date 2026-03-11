"""从 YAML 配置文件加载抢票任务"""

from pathlib import Path

import yaml

from ticket12306.scheduler.models import TicketTask
from ticket12306.scheduler.task_manager import task_manager
from ticket12306.settings import settings
from ticket12306.utils.logger import logger


def load_tasks_from_yaml(path: Path | None = None) -> list[TicketTask]:
    """从 YAML 文件加载任务配置

    Args:
        path: YAML 文件路径，默认使用 settings.tasks_config_path

    Returns:
        加载的任务列表
    """
    path = path or settings.tasks_config_path
    if not path.exists():
        logger.debug(f"任务配置文件不存在: {path}")
        return []

    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        if not data or "tasks" not in data:
            logger.warning("任务配置文件为空或格式错误")
            return []

        loaded = []
        for item in data["tasks"]:
            task = TicketTask(
                name=item.get("name", "未命名任务"),
                from_station=item.get("from_station", ""),
                to_station=item.get("to_station", ""),
                train_date=item.get("train_date", ""),
                train_numbers=item.get("train_numbers", []),
                seat_types=item.get("seat_types", []),
                passengers=item.get("passengers", []),
                candidate_enabled=item.get("candidate_enabled", False),
            )
            task_manager.create(task)
            loaded.append(task)

        logger.info(f"从配置文件加载了 {len(loaded)} 个任务")
        return loaded

    except Exception as e:
        logger.error(f"加载任务配置失败: {e}")
        return []
