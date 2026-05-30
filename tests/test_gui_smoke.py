import os
import unittest


class GuiSmokeTests(unittest.TestCase):
    def test_main_window_has_expected_tabs(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ModuleNotFoundError:
            self.skipTest("PySide6 is not installed")

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from qqbot_manager.core.store import ConfigStore
        from qqbot_manager.ui.main_window import MainWindow

        app = QApplication.instance() or QApplication([])
        store = ConfigStore(":memory:")
        try:
            window = MainWindow(store)
            tab_names = [window.tabs.tabText(index) for index in range(window.tabs.count())]
            self.assertEqual(["AI配置", "智能体", "流程节点", "QQ绑定", "消息调试"], tab_names)
        finally:
            store.close()
            app.processEvents()


if __name__ == "__main__":
    unittest.main()
