"""12306 API URL 常量和座位类型映射"""

# 12306 基础域名
BASE_URL = "https://kyfw.12306.cn"

# ===== 登录相关 =====
# 生成二维码
URL_QR_CREATE = f"{BASE_URL}/passport/web/create-qr64"
# 检查二维码扫描状态
URL_QR_CHECK = f"{BASE_URL}/passport/web/checkqr"
# 用户登录
URL_USER_LOGIN = f"{BASE_URL}/passport/web/login"
# 获取 UAMTK
URL_UAMTK = f"{BASE_URL}/passport/web/auth/uamtk"
# 客户端认证
URL_UAMAUTH_CLIENT = "https://kyfw.12306.cn/otn/uamauthclient"
# 登录验证
URL_LOGIN_CHECK = f"{BASE_URL}/otn/login/checkUser"

# ===== 查票相关 =====
# 余票查询
URL_QUERY_TICKET = "https://kyfw.12306.cn/otn/leftTicket/query"
# 查询 URL 的备用地址（12306 会动态切换后缀）
URL_QUERY_TICKET_ALT_SUFFIXES = ["queryA", "queryZ", "queryT", "queryG", "queryD"]
# 票价查询
URL_QUERY_PRICE = "https://kyfw.12306.cn/otn/leftTicket/queryTicketPrice"
# 车站数据
URL_STATION_DATA = "https://kyfw.12306.cn/otn/resources/js/framework/station_name.js"

# ===== 下单相关 =====
# 提交订单请求
URL_SUBMIT_ORDER = f"{BASE_URL}/otn/leftTicket/submitOrderRequest"
# 初始化下单页面
URL_INIT_DC = f"{BASE_URL}/otn/confirmPassenger/initDc"
# 获取乘客信息
URL_GET_PASSENGERS = f"{BASE_URL}/otn/confirmPassenger/getPassengerDTOs"
# 检查订单
URL_CHECK_ORDER = f"{BASE_URL}/otn/confirmPassenger/checkOrderInfo"
# 获取排队计数
URL_GET_QUEUE_COUNT = f"{BASE_URL}/otn/confirmPassenger/getQueueCount"
# 确认下单
URL_CONFIRM_SINGLE = f"{BASE_URL}/otn/confirmPassenger/confirmSingleForQueue"
# 查询订单等待状态
URL_QUERY_ORDER_WAIT = f"{BASE_URL}/otn/confirmPassenger/queryOrderWaitTime"
# 订单结果
URL_ORDER_RESULT = f"{BASE_URL}/otn/confirmPassenger/resultOrderForDcQueue"

# ===== 候补相关 =====
# 候补下单
URL_CANDIDATE_SUBMIT = f"{BASE_URL}/otn/afterNate/submitOrderRequest"
# 候补排队
URL_CANDIDATE_QUEUE = f"{BASE_URL}/otn/afterNate/getQueueCount"
# 候补确认
URL_CANDIDATE_CONFIRM = f"{BASE_URL}/otn/afterNate/confirmHB"
# 候补查询
URL_CANDIDATE_QUERY = f"{BASE_URL}/otn/afterNate/queryQueue"

# ===== 座位类型映射 =====
# 12306 API 返回数据中各字段位置到座位类型的映射
SEAT_TYPE_MAP = {
    "商务座": "9",
    "特等座": "P",
    "一等座": "M",
    "二等座": "O",
    "高级软卧": "6",
    "软卧": "4",
    "动卧": "F",
    "硬卧": "3",
    "软座": "2",
    "硬座": "1",
    "无座": "1",  # 无座与硬座共用代码，通过 ticket_type 区分
}

# 座位类型代码 -> 中文名称
SEAT_CODE_TO_NAME = {v: k for k, v in SEAT_TYPE_MAP.items() if k != "无座"}
SEAT_CODE_TO_NAME["1"] = "硬座/无座"

# 余票查询结果中各座位类型在 split 后的索引位置
# 格式: data.split("|") 后的索引
TICKET_FIELD_INDEX = {
    "train_no": 2,       # 车次编号
    "train_code": 3,     # 车次代码（如 G1）
    "from_station": 6,   # 出发站电报码
    "to_station": 7,     # 到达站电报码
    "depart_time": 8,    # 出发时间
    "arrive_time": 9,    # 到达时间
    "duration": 10,      # 历时
    "can_buy": 11,       # 是否可购买（Y/N）
    "train_date": 13,    # 列车日期
    "swz": 25,           # 商务座/特等座
    "ydz": 31,           # 一等座
    "edz": 30,           # 二等座
    "gjrw": 21,          # 高级软卧
    "rw": 23,            # 软卧/动卧
    "yw": 28,            # 硬卧
    "rz": 24,            # 软座
    "yz": 29,            # 硬座
    "wz": 26,            # 无座
    "secret_str": 0,     # 加密串（下单用）
}

# 座位字段名 -> 座位类型代码
SEAT_FIELD_TO_CODE = {
    "swz": "9",
    "ydz": "M",
    "edz": "O",
    "gjrw": "6",
    "rw": "4",
    "yw": "3",
    "rz": "2",
    "yz": "1",
    "wz": "1",
}

# 乘客票类型
TICKET_TYPE_ADULT = "1"     # 成人票
TICKET_TYPE_CHILD = "2"     # 儿童票
TICKET_TYPE_STUDENT = "3"   # 学生票
TICKET_TYPE_DISABLED = "4"  # 残军票
