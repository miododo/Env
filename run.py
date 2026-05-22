"""启动脚本：双击运行后浏览器访问 http://localhost:8010"""
import os
import sys
import webbrowser
from pathlib import Path


def main():
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    os.environ.setdefault("FLAGS_use_mkldnn", "0")
    os.environ.setdefault("APP_HOST", "0.0.0.0")
    os.environ.setdefault("APP_PORT", "8010")

    host = os.environ["APP_HOST"]
    port = int(os.environ["APP_PORT"])

    import uvicorn

    print(f"环境检测报告AI识别系统启动中...")
    print(f"请在浏览器打开: http://{host}:{port}")
    print(f"按 Ctrl+C 停止服务")

    # 自动打开浏览器
    webbrowser.open(f"http://127.0.0.1:{port}")

    uvicorn.run(
        "integrated_test_app:app",
        host=host,
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
