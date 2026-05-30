from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from qqbot_manager.core.store import ConfigStore
from qqbot_manager.ui.main_window import MainWindow


def default_db_path() -> Path:
    return Path.cwd() / "data" / "agent_manager.sqlite"


def main() -> int:
    app = QApplication(sys.argv)
    store = ConfigStore(default_db_path())
    store.seed_demo_data()
    window = MainWindow(store)
    window.show()
    try:
        return app.exec()
    finally:
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
