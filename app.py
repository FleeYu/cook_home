"""兼容旧的 python app.py 启动命令，仅启动后端。"""
from backend.app import app, run

if __name__ == "__main__":
    run()
