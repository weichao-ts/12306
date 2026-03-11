"""应用配置，使用 pydantic-settings 管理"""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 服务配置
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # 查票间隔（秒）
    query_interval_min: float = 3.0
    query_interval_max: float = 5.0

    # 钉钉通知
    dingtalk_webhook: str = ""
    dingtalk_secret: str = ""

    # 飞书通知
    feishu_webhook: str = ""
    feishu_secret: str = ""

    # 声音提醒
    sound_enabled: bool = True

    # 代理
    proxy_url: str = ""

    # 会话数据目录
    session_dir: Path = Field(default_factory=lambda: PROJECT_ROOT / "session_data")

    # 车站数据路径
    stations_path: Path = Field(default_factory=lambda: PROJECT_ROOT / "config" / "stations.json")

    # 任务配置路径
    tasks_config_path: Path = Field(default_factory=lambda: PROJECT_ROOT / "config" / "tasks.yaml")


settings = Settings()
