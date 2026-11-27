"""Раздел «Обзор»: три показателя по выбранным задачам."""

from __future__ import annotations

import streamlit as st

from .. import ui
from ..filters import current_filters, filtered_tasks
from ..model import Workspace

DONE = "Выполнена"
CANCELLED = "Отменена"


def render(workspace: Workspace) -> None:
    filters = current_filters(workspace)
    tasks = filtered_tasks(workspace, filters)
    completed = sum(1 for task in tasks if task.status == DONE)
    overdue = 0
    for task in tasks:
        if task.status in {DONE, CANCELLED}:
            continue
        due = ui.parse_date(task.due_date)
        if due and due < filters.control_date:
            overdue += 1

    control_date = ui.format_date_short(filters.control_date)
    st.markdown(
        ui.metric_cards(
            [
                {
                    "label": "Всего задач",
                    "value": str(len(tasks)),
                    "note": (
                        "по выбранной выборке · контрольная дата "
                        f"{control_date}"
                    ),
                },
                {
                    "label": "Выполнено",
                    "value": str(completed),
                    "note": "статус „Выполнена\"",
                },
                {
                    "label": "Просрочено",
                    "value": str(overdue),
                    "note": "срок строго раньше контрольной даты",
                    "tone": "warm",
                },
            ]
        ),
        unsafe_allow_html=True,
    )

    project = "все проекты"
    if filters.project_code:
        project = next(
            (
                f"{item.code} · {item.name}"
                for item in workspace.projects
                if item.code == filters.project_code
            ),
            filters.project_code,
        )
    employee = "все сотрудники"
    if filters.employee_code:
        employee = next(
            (
                f"{item.code} · {item.full_name}"
                for item in workspace.employees
                if item.code == filters.employee_code
            ),
            filters.employee_code,
        )
    st.caption(
        f"Проект: {project} · Сотрудник: {employee} · "
        f"Контрольная дата: {ui.format_date_short(filters.control_date)}"
    )

    if not workspace.tasks:
        st.info(
            "Данных пока нет. Загрузите рабочий план XLSX в разделе «Задачи» "
            "или восстановите резервную копию."
        )
    elif not tasks:
        st.info("По выбранным фильтрам задач нет.")
