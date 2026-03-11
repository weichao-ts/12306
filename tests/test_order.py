"""下单模块测试"""

from ticket12306.core.constants import SEAT_TYPE_MAP


class TestSeatTypeMap:
    """座位类型映射测试"""

    def test_common_seat_types(self):
        assert SEAT_TYPE_MAP["二等座"] == "O"
        assert SEAT_TYPE_MAP["一等座"] == "M"
        assert SEAT_TYPE_MAP["商务座"] == "9"
        assert SEAT_TYPE_MAP["硬卧"] == "3"
        assert SEAT_TYPE_MAP["软卧"] == "4"
        assert SEAT_TYPE_MAP["硬座"] == "1"

    def test_all_types_exist(self):
        expected = ["商务座", "特等座", "一等座", "二等座", "高级软卧", "软卧", "动卧", "硬卧", "软座", "硬座", "无座"]
        for seat in expected:
            assert seat in SEAT_TYPE_MAP, f"{seat} 不在映射表中"
