"""Точка входа «Рабочего кабинета» Северной линии."""

from __future__ import annotations

import streamlit as st

from cabinet.config import APP_TITLE, BACKUP_NOTICE, COMPANY_NAME
from cabinet.filters import render_filters
from cabinet.pages import (
    backup,
    calendar_page,
    materials,
    overview,
    reports,
    tasks,
)
from cabinet.state import current_page, get_workspace
from cabinet.ui import inject_styles, render_flash, render_page_header, render_sidebar

PAGES = {
    "overview": overview,
    "tasks": tasks,
    "calendar": calendar_page,
    "materials": materials,
    "reports": reports,
    "backup": backup,
}

st.set_page_config(
    page_title=f"{APP_TITLE} · {COMPANY_NAME}",
    page_icon="🗂️",
    layout="wide",
    initial_sidebar_state="auto",
)

inject_styles()
workspace = get_workspace()
page = current_page()
page = render_sidebar(workspace)
render_page_header(workspace, page)
st.info(BACKUP_NOTICE)
render_filters(workspace, page)
render_flash()
PAGES.get(page, overview).render(workspace)
