"""车站名称 <-> 电报码映射"""

import json
from pathlib import Path

from ticket12306.settings import settings
from ticket12306.utils.logger import logger


class StationManager:
    """车站数据管理，支持名称和电报码互查"""

    def __init__(self) -> None:
        self._name_to_code: dict[str, str] = {}
        self._code_to_name: dict[str, str] = {}
        self._loaded = False

    def load(self, path: Path | None = None) -> None:
        """从 JSON 文件加载车站数据"""
        path = path or settings.stations_path
        if not path.exists():
            logger.warning(f"车站数据文件不存在: {path}，请运行 scripts/fetch_stations.py 获取")
            return
        with open(path, encoding="utf-8") as f:
            data: dict[str, str] = json.load(f)
        self._name_to_code = data
        self._code_to_name = {v: k for k, v in data.items()}
        self._loaded = True
        logger.info(f"加载车站数据成功，共 {len(data)} 个车站")

    def ensure_loaded(self) -> None:
        if not self._loaded:
            self.load()

    def name_to_code(self, name: str) -> str | None:
        """车站中文名 -> 电报码"""
        self.ensure_loaded()
        return self._name_to_code.get(name)

    def code_to_name(self, code: str) -> str | None:
        """电报码 -> 车站中文名"""
        self.ensure_loaded()
        return self._code_to_name.get(code)

    def search(self, keyword: str) -> list[dict[str, str]]:
        """模糊搜索车站"""
        self.ensure_loaded()
        results = []
        for name, code in self._name_to_code.items():
            if keyword in name:
                results.append({"name": name, "code": code})
        return results[:20]


# 全局单例
station_manager = StationManager()
