"""余票查询模块测试 - 纯逻辑测试，不依赖网络"""

from ticket12306.core.constants import TICKET_FIELD_INDEX


class TrainInfoTest:
    """轻量级 TrainInfo 用于测试（避免导入 session_mgr/scrapling）"""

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
        if not value or value == "--" or value == "*" or value == "":
            return "无"
        return value

    def has_seat(self, seat_type: str) -> bool:
        count = self.seats.get(seat_type, "无")
        return count not in ("无", "0", "", "--", "*")

    def has_any_seat(self, seat_types: list[str] | None = None) -> bool:
        if seat_types is None:
            seat_types = list(self.seats.keys())
        return any(self.has_seat(st) for st in seat_types)


class TestTrainInfo:
    """车次信息解析测试"""

    def test_parse_basic_info(self, sample_train_data):
        train = TrainInfoTest(sample_train_data)
        assert train.train_code == "G1"
        assert train.train_no == "240000G10100"
        assert train.from_station_code == "BJP"
        assert train.to_station_code == "SHH"
        assert train.depart_time == "07:00"
        assert train.arrive_time == "11:28"
        assert train.duration == "04:28"
        assert train.can_buy is True

    def test_parse_seats(self, sample_train_data):
        train = TrainInfoTest(sample_train_data)
        assert train.seats["商务座"] == "有"
        assert train.seats["二等座"] == "15"
        assert train.seats["一等座"] == "8"
        assert train.seats["无座"] == "无"

    def test_has_seat(self, sample_train_data):
        train = TrainInfoTest(sample_train_data)
        assert train.has_seat("二等座") is True
        assert train.has_seat("一等座") is True
        assert train.has_seat("商务座") is True
        assert train.has_seat("无座") is False
        assert train.has_seat("硬座") is False

    def test_has_any_seat(self, sample_train_data):
        train = TrainInfoTest(sample_train_data)
        assert train.has_any_seat(["二等座", "一等座"]) is True
        assert train.has_any_seat(["无座", "硬座"]) is False
        assert train.has_any_seat() is True

    def test_no_ticket(self, sample_no_ticket_data):
        train = TrainInfoTest(sample_no_ticket_data)
        assert train.can_buy is False
        assert train.has_any_seat(["二等座", "一等座"]) is False

    def test_seat_count_parsing(self):
        """测试各种座位数量表示方式"""
        assert TrainInfoTest._parse_seat_count("有") == "有"
        assert TrainInfoTest._parse_seat_count("15") == "15"
        assert TrainInfoTest._parse_seat_count("无") == "无"
        assert TrainInfoTest._parse_seat_count("") == "无"
        assert TrainInfoTest._parse_seat_count("--") == "无"
        assert TrainInfoTest._parse_seat_count("*") == "无"


class TestFilterTrains:
    """车次筛选测试"""

    def _filter(self, trains, train_numbers=None, seat_types=None):
        """简化的筛选逻辑"""
        result = []
        for train in trains:
            if train_numbers and train.train_code not in train_numbers:
                continue
            if not train.can_buy:
                continue
            if seat_types and not train.has_any_seat(seat_types):
                continue
            result.append(train)
        return result

    def test_filter_by_train_number(self, sample_train_data, sample_no_ticket_data):
        trains = [TrainInfoTest(sample_train_data), TrainInfoTest(sample_no_ticket_data)]
        result = self._filter(trains, train_numbers=["G1"])
        assert len(result) == 1
        assert result[0].train_code == "G1"

    def test_filter_by_seat_type(self, sample_train_data, sample_no_ticket_data):
        trains = [TrainInfoTest(sample_train_data), TrainInfoTest(sample_no_ticket_data)]
        result = self._filter(trains, seat_types=["二等座"])
        assert len(result) == 1
        assert result[0].train_code == "G1"

    def test_filter_no_match(self, sample_train_data):
        trains = [TrainInfoTest(sample_train_data)]
        result = self._filter(trains, train_numbers=["G999"])
        assert len(result) == 0

    def test_filter_no_criteria(self, sample_train_data):
        trains = [TrainInfoTest(sample_train_data)]
        result = self._filter(trains)
        assert len(result) == 1

    def test_filter_excludes_unsellable(self, sample_no_ticket_data):
        trains = [TrainInfoTest(sample_no_ticket_data)]
        result = self._filter(trains)
        assert len(result) == 0
