"""Состояние сеанса Streamlit.

Все пользовательские данные живут только в st.session_state. Приложение не
создаёт общих папок с загрузками и не подключает внешнюю базу данных.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from .config import DEFAULT_PAGE
from .model import Workspace

WORKSPACE_KEY = "workspace"
PAGE_KEY = "page"
FLASH_KEY = "flash"


def get_workspace() -> Workspace:
    workspace = st.session_state.get(WORKSPACE_KEY)
    if not isinstance(workspace, Workspace):
        workspace = Workspace.empty()
        st.session_state[WORKSPACE_KEY] = workspace
    return workspace


def set_workspace(workspace: Workspace) -> None:
    st.session_state[WORKSPACE_KEY] = workspace


def reset_workspace() -> Workspace:
    workspace = Workspace.empty()
    set_workspace(workspace)
    return workspace


def navigate(page: str) -> None:
    st.session_state[PAGE_KEY] = page


def current_page() -> str:
    page = st.session_state.get(PAGE_KEY, DEFAULT_PAGE)
    return page if isinstance(page, str) else DEFAULT_PAGE


def set_flash(kind: str, text: str) -> None:
    st.session_state[FLASH_KEY] = {"kind": kind, "text": text}


def pop_flash() -> dict[str, Any] | None:
    flash = st.session_state.pop(FLASH_KEY, None)
    return flash if isinstance(flash, dict) else None
