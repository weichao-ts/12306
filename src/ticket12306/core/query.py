"""余票查询 + 结果解析"""

from urllib.parse import quote

from ticket12306.core.constants import (
    SEAT_FIELD_TO_CODE,
    TICKET_FIELD_INDEX,
    URL_QUERY_TICKET,
    URL_QUERY_TICKET_ALT_SUFFIXES,
)
from ticket12306.utils.logger import logger


class TrainInfo:
    """单个车次信息"""

    def __init__(self, raw: str) -> None:
        fields = raw.split("|")
        idx = TICKET_FIELD_INDEX

        self.secret_str = fields[idx["secret_str"]] if len(fields) > idx["secret_str"] else ""
        self.train_no = fields[idx["train_no"]] if len(fields) > idx["train_no"] else ""
        self.train_code = fields[idx["train_code"]] if len(fields) > idx["train_code"] else ""
        self.from_station_code = fields[idx["from_station"]] if len(fields) > idx["from_station"] else ""
        self.to_station_code = fields[idx["to_station"]] if len(fields) > idx["to_station"] else ""
        self.depart_time = fields[idx["depart_time"]] if len(fields) > idx["depart_time"] else ""
        self.arrive_time = fields[idx["arrive_time"]] if len(fields) > idx["arrive_time"] else ""
        self.duration = fields[idx["duration"]] if len(fields) > idx["duration"] else ""
        self.can_buy = fields[idx["can_buy"]] == "Y" if len(fields) > idx["can_buy"] else False
        self.train_date = fields[idx["train_date"]] if len(fields) > idx["train_date"] else ""

        # 各座位类型余票
        self.seats = {}
        seat_fields = {
            "swz": "商务座", "ydz": "一等座", "edz": "二等座",
            "gjrw": "高级软卧", "rw": "软卧", "yw": "硬卧",
            "rz": "软座", "yz": "硬座", "wz": "无座",
        }
        for field_name, seat_name in seat_fields.items():
            raw_value = fields[idx[field_name]] if len(fields) > idx[field_name] else ""
            self.seats[seat_name] = self._parse_seat_count(raw_value)

    @staticmethod
    def _parse_seat_count(value: str) -> str:
        """解析座位数量，返回原始字符串（可能是 '有', '无', 数字等）"""
        if not value or value == "--" or value == "*" or value == "":
            return "无"
        return value

    @property
    def from_station(self) -> str:
        from ticket12306.core.station import station_manager

        return station_manager.code_to_name(self.from_station_code) or self.from_station_code

    @property
    def to_station(self) -> str:
        from ticket12306.core.station import station_manager

        return station_manager.code_to_name(self.to_station_code) or self.to_station_code

    def has_seat(self, seat_type: str) -> bool:
        """检查指定座位类型是否有票"""
        count = self.seats.get(seat_type, "无")
        return count not in ("无", "0", "", "--", "*")

    def has_any_seat(self, seat_types: list[str] | None = None) -> bool:
        """检查是否有任意指定类型的票"""
        if seat_types is None:
            seat_types = list(self.seats.keys())
        return any(self.has_seat(st) for st in seat_types)

    def to_dict(self) -> dict:
        return {
            "train_no": self.train_no,
            "train_code": self.train_code,
            "from_station": self.from_station,
            "to_station": self.to_station,
            "depart_time": self.depart_time,
            "arrive_time": self.arrive_time,
            "duration": self.duration,
            "can_buy": self.can_buy,
            "train_date": self.train_date,
            "seats": self.seats,
            "secret_str": self.secret_str,
        }


class TicketQuery:
    """余票查询服务"""

    def __init__(self) -> None:
        self._query_url = URL_QUERY_TICKET
        self._alt_suffix_index = 0

    async def query(
        self,
        train_date: str,
        from_station: str,
        to_station: str,
        purpose_codes: str = "ADULT",
    ) -> list[TrainInfo]:
        """查询余票

        Args:
            train_date: 出发日期，如 "2026-01-28"
            from_station: 出发站名称或电报码
            to_station: 到达站名称或电报码
            purpose_codes: 票类型 ADULT/0X00（学生）

        Returns:
            车次信息列表
        """
        # 转换站名为电报码
        from ticket12306.core.station import station_manager

        from_code = station_manager.name_to_code(from_station) or from_station
        to_code = station_manager.name_to_code(to_station) or to_station

        params = {
            "leftTicketDTO.train_date": train_date,
            "leftTicketDTO.from_station": from_code,
            "leftTicketDTO.to_station": to_code,
            "purpose_codes": purpose_codes,
        }

        try:
            from ticket12306.core.session_mgr import session_manager

            resp = await session_manager.get(self._query_url, params=params)

            # 检查是否需要切换查询 URL
            if resp.status in (302, 404):
                self._switch_query_url()
                resp = await session_manager.get(self._query_url, params=params)

            if resp.status != 200:
                logger.warning(f"查票请求异常，状态码: {resp.status}")
                return []

            result = resp.json()
            data = result.get("data", {})
            result_list = data.get("result", [])

            trains = []
            for raw in result_list:
                try:
                    train = TrainInfo(raw)
                    trains.append(train)
                except (IndexError, ValueError) as e:
                    logger.debug(f"解析车次数据失败: {e}")

            logger.info(f"查询 {from_station}->{to_station} {train_date}，共 {len(trains)} 趟列车")
            return trains

        except Exception as e:
            logger.error(f"查票异常: {e}")
            return []

    def filter_trains(
        self,
        trains: list[TrainInfo],
        train_numbers: list[str] | None = None,
        seat_types: list[str] | None = None,
    ) -> list[TrainInfo]:
        """筛选目标车次

        Args:
            trains: 车次列表
            train_numbers: 目标车次号，None 表示不限
            seat_types: 目标座位类型，None 表示不限
        """
        result = []
        for train in trains:
            # 筛选车次
            if train_numbers and train.train_code not in train_numbers:
                continue
            # 筛选座位
            if not train.can_buy:
                continue
            if seat_types and not train.has_any_seat(seat_types):
                continue
            result.append(train)
        return result

    def _switch_query_url(self) -> None:
        """切换查票 URL 后缀（12306 会动态变更）"""
        suffix = URL_QUERY_TICKET_ALT_SUFFIXES[self._alt_suffix_index % len(URL_QUERY_TICKET_ALT_SUFFIXES)]
        self._query_url = f"https://kyfw.12306.cn/otn/leftTicket/{suffix}"
        self._alt_suffix_index += 1
        logger.info(f"切换查票 URL: {self._query_url}")


# 全局单例
ticket_query = TicketQuery()
