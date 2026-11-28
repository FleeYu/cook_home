"""应用配置：数据库连接优先读环境变量，方便换机器/换密码。"""
import os
from pathlib import Path
from urllib.parse import quote_plus

# 读取项目根目录的 .env（如果存在）；已存在的真实环境变量优先
_env_file = Path(__file__).resolve().parent / ".env"
if _env_file.exists():
    for _line in _env_file.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

DB_USER = os.environ.get("COOK_DB_USER", "root")
DB_PASSWORD = os.environ.get("COOK_DB_PASSWORD", "")
DB_HOST = os.environ.get("COOK_DB_HOST", "127.0.0.1")
DB_PORT = os.environ.get("COOK_DB_PORT", "3306")
DB_NAME = os.environ.get("COOK_DB_NAME", "cook_home")

# 完整连接串可直接覆盖，例如 MySQL/MariaDB:
#   COOK_DATABASE_URL=mysql+pymysql://root:密码@127.0.0.1:3306/cook_home?charset=utf8mb4
if os.environ.get("COOK_DATABASE_URL"):
    SQLALCHEMY_DATABASE_URI = os.environ["COOK_DATABASE_URL"]
else:
    # 密码含 @ / : 等特殊字符时需 URL 编码
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
    )
SQLALCHEMY_TRACK_MODIFICATIONS = False
# MariaDB/MySQL 空闲 8 小时断连，pool_recycle 提前回收
SQLALCHEMY_ENGINE_OPTIONS = {"pool_recycle": 280, "pool_pre_ping": True}
