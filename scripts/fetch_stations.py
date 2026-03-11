#!/usr/bin/env python3
"""从 12306 拉取最新车站代码数据"""

import json
import re
import sys
from pathlib import Path

from scrapling.fetchers import Fetcher


def fetch_stations() -> dict[str, str]:
    """从 12306 获取车站名称和电报码映射"""
    url = "https://kyfw.12306.cn/otn/resources/js/framework/station_name.js"
    print("正在从 12306 获取车站数据...")

    resp = Fetcher.get(url, impersonate="chrome", stealthy_headers=True, timeout=30)

    # 响应格式: var station_names ='@bjb|北京北|VAP|beijingbei|bjb|0|...|@...'
    # Scrapling 的 text 属性对非 HTML 内容可能为空，直接用 body
    text = resp.body.decode("utf-8") if isinstance(resp.body, bytes) else str(resp.body)
    matches = re.findall(r"@([a-z]+)\|([^|]+)\|([A-Z]+)\|", text)

    stations = {}
    for _, name, code in matches:
        stations[name] = code

    print(f"获取到 {len(stations)} 个车站")
    return stations


def main() -> None:
    output_path = Path(__file__).resolve().parent.parent / "config" / "stations.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    stations = fetch_stations()
    if not stations:
        print("获取车站数据失败！", file=sys.stderr)
        sys.exit(1)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(stations, f, ensure_ascii=False, indent=2)

    print(f"车站数据已保存到 {output_path}")


if __name__ == "__main__":
    main()
