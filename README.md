# QQBot Agent Manager

Python/PySide6 desktop application for managing self-developed AI agents.

## Features

- Configure cloud AI API providers or local Ollama providers.
- Associate each agent with an AI provider.
- Configure ordered workflow nodes for each agent.
- Execute placeholder node processing: `<节点名>节点处理完毕`.
- Bind multiple QQ numbers to each agent.
- Send outbound messages through a mock QQ channel for debugging.
- Route inbound QQ messages to the agent bound to that QQ number.
- Provide a OneBot HTTP sender adapter for real QQ bridge deployments.

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m qqbot_manager
```

The app stores local configuration in `data/agent_manager.sqlite`.

## Test

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m unittest discover -v
```
