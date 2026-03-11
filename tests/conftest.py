"""测试配置"""

import pytest


@pytest.fixture
def sample_train_data():
    """模拟余票查询返回的单条车次数据"""
    # 模拟 12306 API 返回的 | 分隔数据
    fields = [""] * 40
    fields[0] = "FAKE_SECRET_STR"  # secret_str
    fields[2] = "240000G10100"     # train_no
    fields[3] = "G1"              # train_code
    fields[6] = "BJP"             # from_station
    fields[7] = "SHH"             # to_station
    fields[8] = "07:00"           # depart_time
    fields[9] = "11:28"           # arrive_time
    fields[10] = "04:28"          # duration
    fields[11] = "Y"              # can_buy
    fields[13] = "20260128"       # train_date
    fields[25] = "有"             # 商务座
    fields[26] = "无"             # 无座
    fields[28] = "无"             # 硬卧
    fields[29] = "无"             # 硬座
    fields[30] = "15"             # 二等座
    fields[31] = "8"              # 一等座
    return "|".join(fields)


@pytest.fixture
def sample_no_ticket_data():
    """模拟无票的车次数据"""
    fields = [""] * 40
    fields[0] = "FAKE_SECRET_STR_2"
    fields[2] = "240000G30300"
    fields[3] = "G3"
    fields[6] = "BJP"
    fields[7] = "SHH"
    fields[8] = "08:00"
    fields[9] = "12:28"
    fields[10] = "04:28"
    fields[11] = "N"
    fields[13] = "20260128"
    fields[25] = "无"
    fields[26] = "无"
    fields[28] = "无"
    fields[29] = "无"
    fields[30] = "无"
    fields[31] = "无"
    return "|".join(fields)
