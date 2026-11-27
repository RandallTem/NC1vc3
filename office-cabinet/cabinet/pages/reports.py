"""Раздел «Отчёты»: CSV текущей выборки задач."""

from __future__ import annotations

import csv
import io

import streamlit as st

from .. import ui
from ..filters import current_filters, filtered_tasks
from ..model import TASK_STATUSES, Workspace

STATUS_KEY = "report_status"
ALL_STATUSES = ""

COLUMNS = (
    "Код",
    "Проект",
    "Задача",
    "Ответственный",
    "Статус",
    "Приоритет",
    "Дата плана",
    "Срок",
    "Дата завершения",
    "Комментарий",
)


def render(workspace: Workspace) -> None:
    filters = current_filters(workspace)
    tasks = filtered_tasks(workspace, filters)
    projects = {item.code: item.name for item in workspace.projects}
    employees = {item.code: item.full_name for item in workspace.employees}

    status_options = [ALL_STATUSES, *TASK_STATUSES]
    if st.session_state.get(STATUS_KEY) not in status_options:
        st.session_state[STATUS_KEY] = ALL_STATUSES
    status = st.selectbox(
        "Статус",
        options=status_options,
        format_func=lambda value: "Все статусы" if not value else value,
        key=STATUS_KEY,
    )
    if status:
        tasks = [task for task in tasks if task.status == status]

    st.caption(
        "В выгрузку попадают задачи по выбранным проекту, сотруднику и статусу. "
        "Файл: UTF-8 с BOM, разделитель «;»."
    )
    if not workspace.tasks:
        st.info(
            "Задач пока нет. Загрузите рабочий план XLSX в разделе «Задачи» "
            "или восстановите резервную копию."
        )
        return
    if not tasks:
        st.info("По выбранным проекту, сотруднику и статусу задач нет.")
        return

    output = io.StringIO(newline="")
    writer = csv.DictWriter(
        output,
        fieldnames=COLUMNS,
        delimiter=";",
        lineterminator="\r\n",
    )
    writer.writeheader()
    for task in tasks:
        writer.writerow(
            {
                "Код": task.code,
                "Проект": projects.get(task.project_code, task.project_code),
                "Задача": task.title,
                "Ответственный": employees.get(
                    task.assignee_code, task.assignee_code
                ),
                "Статус": task.status,
                "Приоритет": task.priority,
                "Дата плана": ui.format_date_short(task.plan_date),
                "Срок": ui.format_date_short(task.due_date),
                "Дата завершения": ui.format_date_short(task.completed_date),
                "Комментарий": task.comment,
            }
        )

    data = ("\ufeff" + output.getvalue()).encode("utf-8")
    st.metric("Задач в выгрузке", len(tasks))
    st.download_button(
        "Скачать CSV",
        data=data,
        file_name="severnaya-liniya-zadachi.csv",
        mime="text/csv; charset=utf-8",
        type="primary",
        width="stretch",
    )
    st.caption("Текущая выборка сформирована по фильтрам проекта, сотрудника и статуса.")
