# Agent Manager Design

## Goal

Build a PySide6 desktop application that manages locally developed agents, their AI backends, placeholder workflow nodes, and QQ account bindings.

## Scope

The first working version must run locally, persist configuration in SQLite, and provide a debuggable QQ message loop. QQ integration is represented by a channel interface with a mock channel for local validation and a OneBot HTTP sender hook for real deployments behind NapCat, Lagrange, or another OneBot-compatible bridge.

## Architecture

- `qqbot_manager.core.models` defines plain dataclasses for AI providers, agents, workflow nodes, QQ bindings, and messages.
- `qqbot_manager.core.store` persists providers, agents, nodes, and QQ bindings in SQLite.
- `qqbot_manager.core.workflow` executes configured nodes in order. Current node processing is intentionally a placeholder that emits `<node name>节点处理完毕`.
- `qqbot_manager.core.router` receives inbound QQ messages, finds the bound agent, executes its workflow, and returns an outbound reply.
- `qqbot_manager.integrations.qq` contains a mock QQ channel for debug and a OneBot HTTP sender for real QQ bridges.
- `qqbot_manager.ui.main_window` provides the PySide6 window for editing configuration and sending or simulating messages.

## Data Flow

1. User creates an AI provider: cloud API or local Ollama.
2. User creates an agent and associates it with one provider.
3. User adds workflow nodes to the agent.
4. User binds one or more QQ numbers to the agent.
5. Outbound debug send uses the configured channel to send a message to a QQ number.
6. Inbound QQ messages are routed by QQ number to the configured agent and workflow nodes.

## Testing

Core behavior is covered by `unittest` so it can run before optional GUI dependencies are installed. A GUI smoke check instantiates `QApplication` and `MainWindow` with `QT_QPA_PLATFORM=offscreen` after PySide6 is available.
