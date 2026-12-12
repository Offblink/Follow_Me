"""python -m follow_me 启动。"""

import sys


def main() -> None:
    try:
        from PyQt6 import QtCore, QtGui, QtWidgets  # noqa: F401
    except ImportError as exc:
        print(f"缺少依赖: {exc}\n请先 pip install PyQt6 requests")
        raise SystemExit(1)

    from .ui import CodeImitationApp

    print(f"正在启动 {__package__} ...")
    CodeImitationApp.run()
    sys.exit(0)


if __name__ == "__main__":
    main()
