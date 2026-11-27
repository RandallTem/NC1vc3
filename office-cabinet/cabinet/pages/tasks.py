"""Раздел «Задачи»: импорт XLSX, реестр и изменение статуса."""

from __future__ import annotations

import streamlit as st

from .. import ui
from ..filters import current_filters, filtered_tasks
from ..importer import ImportedPlan, WorkbookError, apply_plan, parse_plan
from ..model import TASK_STATUSES, Workspace
from ..state import set_flash

PENDING_KEY = "pending_plan"


def _import_panel(workspace: Workspace) -> None:
    with st.expander("Загрузить рабочий план XLSX", expanded=True):
        st.caption(
            "Нужны четыре листа: «Задачи», «Встречи», «Проекты», «Сотрудники». "
            "Файл заменяет проекты, сотрудников, задачи и встречи."
        )
        uploaded = st.file_uploader(
            "Файл рабочего плана",
            type=["xlsx"],
            key="xlsx_upload",
            help="Исходные коды записей сохраняются.",
        )
        if uploaded is not None:
            size_kb = f"{len(uploaded.getvalue()) / 1024:.1f}".replace(".", ",")
            st.caption(f"{uploaded.name} · {size_kb} КБ")

        if st.button(
            "Проверить файл",
            key="xlsx_check",
            disabled=uploaded is None,
            width="stretch",
        ):
            try:
                plan = parse_plan(uploaded.getvalue(), uploaded.name)
            except WorkbookError as exc:
                st.session_state.pop(PENDING_KEY, None)
                st.error(str(exc))
            else:
                st.session_state[PENDING_KEY] = plan
                st.success("Файл проверен. Текущие данные пока не изменены.")

        plan = st.session_state.get(PENDING_KEY)
        if isinstance(plan, ImportedPlan):
            counts = plan.counts
            st.info(
                "Проверено: "
                f"проекты — {counts['projects']}, "
                f"сотрудники — {counts['employees']}, "
                f"задачи — {counts['tasks']}, "
                f"встречи — {counts['meetings']}. "
                f"Файл: {plan.filename}."
            )
            if st.button(
                "Подтвердить замену данных",
                key="xlsx_apply",
                type="primary",
                width="stretch",
            ):
                apply_plan(workspace, plan)
                st.session_state.pop(PENDING_KEY, None)
                set_flash(
                    "success",
                    "Рабочий план заменён. Исходные коды сохранены.",
                )
                st.rerun()


def _task_rows(workspace: Workspace, tasks: list) -> list[dict[str, str]]:
    projects = {item.code: item.name for item in workspace.projects}
    employees = {item.code: item.full_name for item in workspace.employees}
    return [
        {
            "Код": task.code,
            "Задача": task.title,
            "Проект": projects.get(task.project_code, task.project_code),
            "Ответственный": employees.get(task.assignee_code, task.assignee_code or "—"),
            "Срок": ui.format_date_short(task.due_date),
            "Статус": task.status,
        }
        for task in tasks
    ]


def render(workspace: Workspace) -> None:
    _import_panel(workspace)

    filters = current_filters(workspace)
    tasks = filtered_tasks(workspace, filters)

    st.subheader("Реестр задач")
    if not workspace.tasks:
        st.info(
            "Задач пока нет. Загрузите рабочий план XLSX выше или восстановите "
            "резервную копию."
        )
        return
    if not tasks:
        st.info("По выбранным проекту и сотруднику задач нет.")
        return

    st.dataframe(
        _task_rows(workspace, tasks),
        hide_index=True,
        width="stretch",
        column_order=("Код", "Задача", "Проект", "Ответственный", "Срок", "Статус"),
    )
    st.caption(f"Показано задач: {len(tasks)}.")

    st.subheader("Изменить статус выбранной задачи")
    options = [task.code for task in tasks]
    if st.session_state.get("status_task") not in options:
        st.session_state["status_task"] = options[0]
    task_by_code = {task.code: task for task in tasks}
    selected_code = st.selectbox(
        "Задача",
        options=options,
        format_func=lambda code: f"{code} · {task_by_code[code].title}",
        key="status_task",
    )
    task = task_by_code[selected_code]
    new_status = st.selectbox(
        "Новый статус",
        options=TASK_STATUSES,
        index=TASK_STATUSES.index(task.status) if task.status in TASK_STATUSES else 0,
        key=f"status_value_{task.code}",
    )
    if st.button("Сохранить статус", key="status_save", type="primary"):
        if new_status == task.status:
            st.info("Статус не изменился.")
        else:
            task.status = new_status
            workspace.touch()
            set_flash("success", f"Статус задачи {task.code} изменён на «{new_status}».")
            st.rerun()
