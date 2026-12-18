"""MIRA 本机启动器。只在本机监听，保留 Uvicorn 的控制台日志。"""
import http.client
import json
from pathlib import Path
import os
import sys
import threading
import time
import webbrowser

ROOT = Path(__file__).resolve().parent
HOST, PORT = "127.0.0.1", 8000


def ready():
    # 直接查询本机，避免系统代理影响健康检查。
    conn = http.client.HTTPConnection(HOST, PORT, timeout=1)
    try:
        conn.request("GET", "/health")
        response = conn.getresponse()
        if response.status != 200:
            return False
        data = json.loads(response.read(4096))
        return (isinstance(data, dict) and data.get("ready") is True
                and data.get("dimension") == 512
                and type(data.get("total")) is int and data["total"] > 0)
    except (OSError, http.client.HTTPException, ValueError):
        return False
    finally:
        conn.close()


def open_home():
    url = f"http://{HOST}:{PORT}/"
    print("MIRA 已就绪。如浏览器没有自动打开，请访问", url, flush=True)
    try:
        webbrowser.open(url)
    except (OSError, webbrowser.Error):
        pass


def wait_for_server():
    while not ready():
        time.sleep(0.5)
    open_home()


def main():
    os.chdir(ROOT)
    if ready():
        print("检测到已运行的服务，直接打开首页。")
        open_home()
        return 0
    required = ["jiekou.py", "openclip.npz", "database/metadata.json",
                "database/image_features.npy", "database/text_features.npy"]
    missing = [p for p in required if not Path(p).is_file() or not Path(p).stat().st_size]
    if not Path("database/images").is_dir() or not any(Path("database/images").iterdir()):
        missing.append("database/images/")
    if missing:
        print("请补齐下列项目文件后重试", *missing, sep="\n")
        return 1
    try:
        import uvicorn
    except ImportError:
        print("请按 README 在 .venv 中安装项目依赖。")
        return 1
    print("正在加载 MIRA。使用期间请保留此窗口，按 Ctrl+C 停止。", flush=True)
    threading.Thread(target=wait_for_server, daemon=True).start()
    try:
        uvicorn.run("jiekou:app", host=HOST, port=PORT)
    except SystemExit as error:
        if error.code:
            print("启动失败，请查看上方日志。如果端口被占用，请检查 8000 端口。")
        return error.code
    return 0


if __name__ == "__main__":
    sys.exit(main())
