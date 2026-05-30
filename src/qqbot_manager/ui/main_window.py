from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from qqbot_manager.core.models import AIProvider, Agent, QQBinding, QQMessage, WorkflowNode
from qqbot_manager.core.router import MessageRouter
from qqbot_manager.core.store import ConfigStore
from qqbot_manager.core.workflow import WorkflowEngine
from qqbot_manager.integrations.qq import MockQQChannel, OneBotEventRouter, OneBotHttpChannel, OneBotWebhookServer


class MainWindow(QMainWindow):
    def __init__(self, store: ConfigStore):
        super().__init__()
        self.store = store
        self.workflow = WorkflowEngine(store)
        self.router = MessageRouter(store, self.workflow)
        self.qq_channel = MockQQChannel()
        self.onebot_server: OneBotWebhookServer | None = None

        self.setWindowTitle("智能体 QQ 管理器")
        self.resize(1180, 760)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self._build_provider_tab()
        self._build_agent_tab()
        self._build_workflow_tab()
        self._build_qq_tab()
        self._build_message_tab()
        self.refresh_all()

    def _build_provider_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)

        self.provider_table = QTableWidget(0, 5)
        self.provider_table.setHorizontalHeaderLabels(["ID", "名称", "类型", "地址", "模型"])
        layout.addWidget(self.provider_table, 2)

        form_box = QGroupBox("新增 AI 配置")
        form = QFormLayout(form_box)
        self.provider_name = QLineEdit()
        self.provider_kind = QComboBox()
        self.provider_kind.addItems(["ollama", "cloud"])
        self.provider_base_url = QLineEdit()
        self.provider_base_url.setPlaceholderText("http://127.0.0.1:11434 或云端 API 地址")
        self.provider_api_key = QLineEdit()
        self.provider_api_key.setEchoMode(QLineEdit.Password)
        self.provider_model = QLineEdit()
        add_provider = QPushButton("保存 AI 配置")
        add_provider.clicked.connect(self.add_provider)
        form.addRow("名称", self.provider_name)
        form.addRow("类型", self.provider_kind)
        form.addRow("Base URL", self.provider_base_url)
        form.addRow("API Key", self.provider_api_key)
        form.addRow("模型", self.provider_model)
        form.addRow(add_provider)
        layout.addWidget(form_box, 1)

        self.tabs.addTab(tab, "AI配置")

    def _build_agent_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)

        self.agent_table = QTableWidget(0, 4)
        self.agent_table.setHorizontalHeaderLabels(["ID", "名称", "AI配置ID", "系统提示词"])
        layout.addWidget(self.agent_table, 2)

        form_box = QGroupBox("新增智能体")
        form = QFormLayout(form_box)
        self.agent_name = QLineEdit()
        self.agent_provider = QComboBox()
        self.agent_prompt = QTextEdit()
        self.agent_prompt.setFixedHeight(130)
        add_agent = QPushButton("保存智能体")
        add_agent.clicked.connect(self.add_agent)
        form.addRow("名称", self.agent_name)
        form.addRow("AI配置", self.agent_provider)
        form.addRow("系统提示词", self.agent_prompt)
        form.addRow(add_agent)
        layout.addWidget(form_box, 1)

        self.tabs.addTab(tab, "智能体")

    def _build_workflow_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)

        self.node_table = QTableWidget(0, 5)
        self.node_table.setHorizontalHeaderLabels(["ID", "智能体ID", "顺序", "名称", "处理器"])
        layout.addWidget(self.node_table, 2)

        form_box = QGroupBox("新增流程节点")
        form = QFormLayout(form_box)
        self.node_agent = QComboBox()
        self.node_name = QLineEdit()
        self.node_order = QSpinBox()
        self.node_order.setRange(1, 999)
        self.node_handler = QLineEdit("placeholder")
        self.node_config = QTextEdit()
        self.node_config.setFixedHeight(120)
        add_node = QPushButton("保存节点")
        add_node.clicked.connect(self.add_node)
        run_nodes = QPushButton("运行所选智能体流程")
        run_nodes.clicked.connect(self.run_selected_workflow)
        form.addRow("智能体", self.node_agent)
        form.addRow("节点名称", self.node_name)
        form.addRow("顺序", self.node_order)
        form.addRow("处理器", self.node_handler)
        form.addRow("配置", self.node_config)
        form.addRow(add_node)
        form.addRow(run_nodes)
        layout.addWidget(form_box, 1)

        self.tabs.addTab(tab, "流程节点")

    def _build_qq_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)

        self.qq_table = QTableWidget(0, 4)
        self.qq_table.setHorizontalHeaderLabels(["ID", "智能体ID", "QQ号", "备注"])
        layout.addWidget(self.qq_table, 2)

        form_box = QGroupBox("绑定 QQ 号")
        form = QFormLayout(form_box)
        self.qq_agent = QComboBox()
        self.qq_number = QLineEdit()
        self.qq_display_name = QLineEdit()
        add_binding = QPushButton("保存绑定")
        add_binding.clicked.connect(self.add_qq_binding)
        form.addRow("智能体", self.qq_agent)
        form.addRow("QQ号", self.qq_number)
        form.addRow("备注", self.qq_display_name)
        form.addRow(add_binding)
        layout.addWidget(form_box, 1)

        self.tabs.addTab(tab, "QQ绑定")

    def _build_message_tab(self) -> None:
        tab = QWidget()
        layout = QGridLayout(tab)

        channel_box = QGroupBox("QQ 通道")
        channel_form = QFormLayout(channel_box)
        self.qq_channel_mode = QComboBox()
        self.qq_channel_mode.addItems(["Mock调试", "OneBot HTTP"])
        self.onebot_base_url = QLineEdit("http://127.0.0.1:3000")
        self.onebot_token = QLineEdit()
        self.onebot_token.setEchoMode(QLineEdit.Password)
        self.onebot_webhook_port = QSpinBox()
        self.onebot_webhook_port.setRange(1024, 65535)
        self.onebot_webhook_port.setValue(8765)
        apply_channel = QPushButton("应用通道设置")
        apply_channel.clicked.connect(self.apply_qq_channel)
        start_webhook = QPushButton("启动 OneBot Webhook")
        start_webhook.clicked.connect(self.start_onebot_webhook)
        stop_webhook = QPushButton("停止 OneBot Webhook")
        stop_webhook.clicked.connect(self.stop_onebot_webhook)
        channel_form.addRow("模式", self.qq_channel_mode)
        channel_form.addRow("OneBot API", self.onebot_base_url)
        channel_form.addRow("Access Token", self.onebot_token)
        channel_form.addRow("Webhook端口", self.onebot_webhook_port)
        channel_form.addRow(apply_channel)
        channel_form.addRow(start_webhook)
        channel_form.addRow(stop_webhook)

        outbound_box = QGroupBox("向 QQ 发送消息")
        outbound_form = QFormLayout(outbound_box)
        self.outbound_qq = QComboBox()
        self.outbound_text = QTextEdit()
        self.outbound_text.setFixedHeight(120)
        send_one = QPushButton("发送到所选 QQ")
        send_one.clicked.connect(self.send_to_selected_qq)
        send_all = QPushButton("发送到全部绑定 QQ")
        send_all.clicked.connect(self.send_to_all_qq)
        outbound_form.addRow("QQ号", self.outbound_qq)
        outbound_form.addRow("消息", self.outbound_text)
        outbound_form.addRow(send_one)
        outbound_form.addRow(send_all)

        inbound_box = QGroupBox("模拟 QQ 用户发来消息")
        inbound_form = QFormLayout(inbound_box)
        self.inbound_qq = QComboBox()
        self.inbound_text = QTextEdit()
        self.inbound_text.setFixedHeight(120)
        receive = QPushButton("路由给智能体并回复")
        receive.clicked.connect(self.simulate_inbound_qq)
        inbound_form.addRow("QQ号", self.inbound_qq)
        inbound_form.addRow("用户消息", self.inbound_text)
        inbound_form.addRow(receive)

        self.message_log = QTextEdit()
        self.message_log.setReadOnly(True)

        layout.addWidget(channel_box, 0, 0, 1, 2)
        layout.addWidget(outbound_box, 1, 0)
        layout.addWidget(inbound_box, 1, 1)
        layout.addWidget(QLabel("调试日志"), 2, 0, 1, 2)
        layout.addWidget(self.message_log, 3, 0, 1, 2)
        layout.setRowStretch(3, 1)

        self.tabs.addTab(tab, "消息调试")

    def refresh_all(self) -> None:
        self.refresh_providers()
        self.refresh_agents()
        self.refresh_nodes()
        self.refresh_qq_bindings()

    def refresh_providers(self) -> None:
        providers = self.store.list_providers()
        self._fill_table(
            self.provider_table,
            [[provider.id, provider.name, provider.kind, provider.base_url, provider.model] for provider in providers],
        )
        self.agent_provider.clear()
        self.agent_provider.addItem("不关联", None)
        for provider in providers:
            self.agent_provider.addItem(f"{provider.name} ({provider.kind})", provider.id)

    def refresh_agents(self) -> None:
        agents = self.store.list_agents()
        self._fill_table(
            self.agent_table,
            [[agent.id, agent.name, agent.provider_id or "", agent.system_prompt] for agent in agents],
        )
        for combo in (self.node_agent, self.qq_agent):
            combo.clear()
            for agent in agents:
                combo.addItem(f"{agent.name} #{agent.id}", agent.id)
        self.refresh_nodes()
        self.refresh_qq_bindings()

    def refresh_nodes(self) -> None:
        rows = []
        for agent in self.store.list_agents():
            for node in self.store.list_workflow_nodes(agent.id or 0):
                rows.append([node.id, node.agent_id, node.order_index, node.name, node.handler])
        self._fill_table(self.node_table, rows)

    def refresh_qq_bindings(self) -> None:
        bindings = self.store.list_qq_bindings()
        self._fill_table(
            self.qq_table,
            [[binding.id, binding.agent_id, binding.qq_number, binding.display_name] for binding in bindings],
        )
        for combo in (self.outbound_qq, self.inbound_qq):
            combo.clear()
            for binding in bindings:
                label = binding.qq_number if not binding.display_name else f"{binding.qq_number} ({binding.display_name})"
                combo.addItem(label, binding.qq_number)

    def add_provider(self) -> None:
        if not self.provider_name.text().strip():
            self._warn("请输入 AI 配置名称")
            return
        self.store.save_provider(
            AIProvider(
                name=self.provider_name.text().strip(),
                kind=self.provider_kind.currentText(),
                base_url=self.provider_base_url.text().strip(),
                api_key=self.provider_api_key.text().strip(),
                model=self.provider_model.text().strip(),
            )
        )
        self.provider_name.clear()
        self.provider_base_url.clear()
        self.provider_api_key.clear()
        self.provider_model.clear()
        self.refresh_providers()

    def add_agent(self) -> None:
        if not self.agent_name.text().strip():
            self._warn("请输入智能体名称")
            return
        self.store.save_agent(
            Agent(
                name=self.agent_name.text().strip(),
                provider_id=self.agent_provider.currentData(),
                system_prompt=self.agent_prompt.toPlainText().strip(),
            )
        )
        self.agent_name.clear()
        self.agent_prompt.clear()
        self.refresh_agents()

    def add_node(self) -> None:
        agent_id = self.node_agent.currentData()
        if agent_id is None:
            self._warn("请先创建智能体")
            return
        if not self.node_name.text().strip():
            self._warn("请输入节点名称")
            return
        self.store.save_workflow_node(
            WorkflowNode(
                agent_id=agent_id,
                name=self.node_name.text().strip(),
                order_index=self.node_order.value(),
                handler=self.node_handler.text().strip() or "placeholder",
                config=self.node_config.toPlainText().strip(),
            )
        )
        self.node_name.clear()
        self.node_config.clear()
        self.refresh_nodes()

    def add_qq_binding(self) -> None:
        agent_id = self.qq_agent.currentData()
        if agent_id is None:
            self._warn("请先创建智能体")
            return
        if not self.qq_number.text().strip():
            self._warn("请输入 QQ 号")
            return
        try:
            self.store.save_qq_binding(
                QQBinding(
                    agent_id=agent_id,
                    qq_number=self.qq_number.text().strip(),
                    display_name=self.qq_display_name.text().strip(),
                )
            )
        except Exception as exc:
            self._warn(str(exc))
            return
        self.qq_number.clear()
        self.qq_display_name.clear()
        self.refresh_qq_bindings()

    def run_selected_workflow(self) -> None:
        agent_id = self.node_agent.currentData()
        if agent_id is None:
            self._warn("请先选择智能体")
            return
        result = self.workflow.run(agent_id, "调试消息")
        self.log(result.reply)

    def send_to_selected_qq(self) -> None:
        qq_number = self.outbound_qq.currentData()
        text = self.outbound_text.toPlainText().strip()
        if qq_number is None or not text:
            self._warn("请选择 QQ 号并填写消息")
            return
        self.qq_channel.send_private_message(qq_number, text)
        self.log(f"已发送到 QQ {qq_number}: {text}")

    def send_to_all_qq(self) -> None:
        text = self.outbound_text.toPlainText().strip()
        if not text:
            self._warn("请填写消息")
            return
        bindings = self.store.list_qq_bindings()
        if not bindings:
            self._warn("还没有绑定 QQ 号")
            return
        for binding in bindings:
            self.qq_channel.send_private_message(binding.qq_number, text)
            self.log(f"已发送到 QQ {binding.qq_number}: {text}")

    def simulate_inbound_qq(self) -> None:
        qq_number = self.inbound_qq.currentData()
        text = self.inbound_text.toPlainText().strip()
        if qq_number is None or not text:
            self._warn("请选择 QQ 号并填写用户消息")
            return
        try:
            outbound = self.router.receive_from_qq(QQMessage(qq_number=qq_number, text=text))
        except Exception as exc:
            self._warn(str(exc))
            return
        self.qq_channel.send_private_message(outbound.qq_number, outbound.text)
        self.log(f"收到 QQ {qq_number}: {text}")
        self.log(f"智能体回复 QQ {outbound.qq_number}:\n{outbound.text}")

    def apply_qq_channel(self) -> None:
        self.stop_onebot_webhook()
        if self.qq_channel_mode.currentText() == "OneBot HTTP":
            self.qq_channel = OneBotHttpChannel(
                self.onebot_base_url.text().strip() or "http://127.0.0.1:3000",
                access_token=self.onebot_token.text().strip(),
            )
            self.log("已切换到 OneBot HTTP 通道")
        else:
            self.qq_channel = MockQQChannel()
            self.log("已切换到 Mock 调试通道")

    def start_onebot_webhook(self) -> None:
        self.stop_onebot_webhook()
        event_router = OneBotEventRouter(self.router, self.qq_channel)
        self.onebot_server = OneBotWebhookServer("127.0.0.1", self.onebot_webhook_port.value(), event_router)
        try:
            self.onebot_server.start()
        except Exception as exc:
            self.onebot_server = None
            self._warn(str(exc))
            return
        self.log(f"OneBot Webhook 已启动: http://127.0.0.1:{self.onebot_webhook_port.value()}")

    def stop_onebot_webhook(self) -> None:
        if self.onebot_server is None:
            return
        self.onebot_server.stop()
        self.onebot_server = None
        self.log("OneBot Webhook 已停止")

    def log(self, text: str) -> None:
        self.message_log.append(text)

    def _warn(self, text: str) -> None:
        QMessageBox.warning(self, "提示", text)

    def closeEvent(self, event) -> None:
        self.stop_onebot_webhook()
        super().closeEvent(event)

    @staticmethod
    def _fill_table(table: QTableWidget, rows: list[list[object]]) -> None:
        table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for col_index, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                table.setItem(row_index, col_index, item)
        table.resizeColumnsToContents()
