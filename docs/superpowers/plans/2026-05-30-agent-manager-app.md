# Agent Manager App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a PySide6 desktop app for configuring AI-backed agents, placeholder workflow nodes, and QQ account message routing.

**Architecture:** Keep domain logic independent from PySide6 so tests can validate configuration, workflow, and QQ routing without a display server. The UI calls the same store and router services used by tests.

**Tech Stack:** Python 3.13, PySide6, SQLite, standard-library `unittest`, optional OneBot HTTP integration.

---

### Task 1: Core Agent Routing

**Files:**
- Create: `tests/test_core_routing.py`
- Create: `src/qqbot_manager/core/models.py`
- Create: `src/qqbot_manager/core/workflow.py`
- Create: `src/qqbot_manager/core/store.py`
- Create: `src/qqbot_manager/core/router.py`

- [ ] Write failing tests proving providers, agents, nodes, QQ bindings, and inbound routing work.
- [ ] Run `python -m unittest tests.test_core_routing -v` and verify imports fail because the package does not exist yet.
- [ ] Implement dataclasses, SQLite persistence, workflow placeholder execution, and message routing.
- [ ] Re-run `python -m unittest tests.test_core_routing -v` and verify all tests pass.

### Task 2: QQ Channel Adapters

**Files:**
- Create: `tests/test_qq_channels.py`
- Create: `src/qqbot_manager/integrations/qq.py`

- [ ] Write failing tests for mock QQ send history and OneBot HTTP request construction.
- [ ] Run `python -m unittest tests.test_qq_channels -v` and verify imports fail.
- [ ] Implement `MockQQChannel` and `OneBotHttpChannel`.
- [ ] Re-run `python -m unittest tests.test_qq_channels -v` and verify all tests pass.

### Task 3: PySide6 Window

**Files:**
- Create: `src/qqbot_manager/ui/main_window.py`
- Create: `src/qqbot_manager/app.py`
- Create: `src/qqbot_manager/__main__.py`
- Create: `tests/test_gui_smoke.py`

- [ ] Write a smoke test that instantiates the main window offscreen and checks the key tabs exist.
- [ ] Run `python -m unittest tests.test_gui_smoke -v` and verify it skips when PySide6 is unavailable or fails before UI code exists.
- [ ] Implement the main window with Provider, Agent, Workflow, QQ, and Message Test tabs.
- [ ] Re-run the smoke test after installing PySide6 and verify it passes.

### Task 4: Project Setup and Manual Validation

**Files:**
- Create: `pyproject.toml`
- Create: `requirements.txt`
- Create: `README.md`

- [ ] Add package metadata and runtime dependencies.
- [ ] Create a virtual environment and install dependencies.
- [ ] Run `python -m unittest discover -v`.
- [ ] Run `python -m qqbot_manager` or an offscreen startup command to verify the PySide6 entry point imports and constructs the app.

## Self-Review

The plan covers all explicit requirements: AI provider configuration, agent association, workflow nodes with placeholder processing, multiple QQ bindings per agent, outbound QQ sends, and inbound QQ-to-agent routing. There are no placeholder task descriptions; all tasks name concrete files and verification commands.
