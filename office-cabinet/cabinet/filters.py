"""Общие фильтры задач: проект, сотрудник и контрольная дата."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

import streamlit as st

from .model import Task, Workspace

ALL = ""
PROJECT_KEY = "filter_project"
EMPLOYEE_KEY = "filter_employee"
DATE_KEY = "control_date"
DEFAULT_CONTROL_DATE = date(2026, 11, 9)


@dataclass(frozen=True)
class TaskFilters:
    project_code: str = ALL
    employee_code: str = ALL
    control_date: date = DEFAULT_CONTROL_DATE


def _control_date() -> date:
    value = st.session_state.get(DATE_KEY)
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return DEFAULT_CONTROL_DATE


def current_filters(workspace: Workspace) -> TaskFilters:
    project = st.session_state.get(PROJECT_KEY, ALL)
    if project not in {ALL} | {item.code for item in workspace.projects}:
        project = ALL
    employee = st.session_state.get(EMPLOYEE_KEY, ALL)
    if employee not in {ALL} | {item.code for item in workspace.employees}:
        employee = ALL
    return TaskFilters(
        project_code=project,
        employee_code=employee,
        control_date=_control_date(),
    )


def filtered_tasks(workspace: Workspace, filters: TaskFilters) -> list[Task]:
    return [
        task
        for task in workspace.tasks
        if (not filters.project_code or task.project_code == filters.project_code)
        and (
            not filters.employee_code
            or task.assignee_code == filters.employee_code
        )
    ]


def render_filters(workspace: Workspace, page: str) -> TaskFilters:
    if page not in {"overview", "tasks", "reports"}:
        return current_filters(workspace)

    project_options = [ALL, *(item.code for item in workspace.projects)]
    employee_options = [ALL, *(item.code for item in workspace.employees)]
    if st.session_state.get(PROJECT_KEY) not in project_options:
        st.session_state[PROJECT_KEY] = ALL
    if st.session_state.get(EMPLOYEE_KEY) not in employee_options:
        st.session_state[EMPLOYEE_KEY] = ALL
    if DATE_KEY not in st.session_state:
        st.session_state[DATE_KEY] = DEFAULT_CONTROL_DATE

    projects = {item.code: item.name for item in workspace.projects}
    employees = {item.code: item.full_name for item in workspace.employees}

    with st.container(border=True, key="global_filters"):
        columns = (
            st.columns(3, gap="medium")
            if page == "overview"
            else st.columns(2, gap="medium")
        )
        with columns[0]:
            st.selectbox(
                "Проект",
                options=project_options,
                format_func=lambda code: (
                    "Все проекты" if not code else f"{code} · {projects.get(code, code)}"
                ),
                key=PROJECT_KEY,
            )
        with columns[1]:
            st.selectbox(
                "Сотрудник",
                options=employee_options,
                format_func=lambda code: (
                    "Все сотрудники"
                    if not code
                    else f"{code} · {employees.get(code, code)}"
                ),
                key=EMPLOYEE_KEY,
            )
        if page == "overview":
            with columns[2]:
                st.date_input("Контрольная дата", key=DATE_KEY)
    return current_filters(workspace)
