"""应用配置：数据库连接优先读环境变量，方便换机器/换密码。"""
import os
from pathlib import Path
from urllib.parse import quote_plus

# 后端只读取自己的 .env；进程环境变量优先。
BASE_DIR = Path(__file__).resolve().parent
_env_file = BASE_DIR / ".env"
if _env_file.exists():
    for _line in _env_file.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

HOST = os.environ.get("COOK_HOST", "127.0.0.1")
PORT = int(os.environ.get("COOK_PORT", "5000"))
ALLOWED_ORIGINS = {
    origin.strip().rstrip("/")
    for origin in os.environ.get("COOK_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
}

# 原有项目继续使用原地的数据库和照片。独立部署时数据默认放在后端目录。
_legacy = (BASE_DIR.parent / "cook_home.db").is_file() or (BASE_DIR.parent / "uploads").is_dir()
DATA_DIR = (BASE_DIR / os.environ.get("COOK_DATA_DIR", ".." if _legacy else ".")).resolve()
SQLITE_PATH = DATA_DIR / "cook_home.db"

DB_USER = os.environ.get("COOK_DB_USER", "root")
DB_PASSWORD = os.environ.get("COOK_DB_PASSWORD", "")
DB_HOST = os.environ.get("COOK_DB_HOST", "127.0.0.1")
DB_PORT = os.environ.get("COOK_DB_PORT", "3306")
DB_NAME = os.environ.get("COOK_DB_NAME", "cook_home")

# 完整连接串可直接覆盖，例如 MySQL/MariaDB:
#   COOK_DATABASE_URL=mysql+pymysql://root:密码@127.0.0.1:3306/cook_home?charset=utf8mb4
if os.environ.get("COOK_DATABASE_URL"):
    SQLALCHEMY_DATABASE_URI = os.environ["COOK_DATABASE_URL"]
elif any(key.startswith("COOK_DB_") for key in os.environ):
    # 密码含 @ / : 等特殊字符时需 URL 编码
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
    )
else:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + SQLITE_PATH.as_posix()
SQLALCHEMY_TRACK_MODIFICATIONS = False
# MariaDB/MySQL 空闲 8 小时断连，pool_recycle 提前回收
SQLALCHEMY_ENGINE_OPTIONS = {"pool_recycle": 280, "pool_pre_ping": True}
