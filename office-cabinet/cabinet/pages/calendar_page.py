"""Раздел «Календарь»: встречи по дням выбранной недели."""

from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from .. import ui
from ..filters import current_filters
from ..model import Meeting, Workspace

WEEK_KEY = "calendar_week"
WEEKDAYS = (
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье",
)


def _monday(value: date) -> date:
    return value - timedelta(days=value.weekday())


def _meetings_for_day(meetings: list[Meeting], day: date) -> list[Meeting]:
    result = [
        meeting
        for meeting in meetings
        if ui.parse_date(meeting.date) == day
    ]
    return sorted(result, key=lambda item: (item.start_time, item.end_time, item.code))


def render(workspace: Workspace) -> None:
    filters = current_filters(workspace)
    control_monday = _monday(filters.control_date)
    mondays = {control_monday}
    for meeting in workspace.meetings:
        meeting_date = ui.parse_date(meeting.date)
        if meeting_date:
            mondays.add(_monday(meeting_date))
    options = sorted(mondays)
    if st.session_state.get(WEEK_KEY) not in options:
        st.session_state[WEEK_KEY] = control_monday

    st.selectbox(
        "Неделя",
        options=options,
        format_func=lambda day: (
            f"{day:%d.%m.%Y} — {(day + timedelta(days=6)):%d.%m.%Y}"
        ),
        key=WEEK_KEY,
    )

    week_start = st.session_state[WEEK_KEY]
    week_end = week_start + timedelta(days=6)
    week_meetings = [
        meeting
        for meeting in workspace.meetings
        if (meeting_date := ui.parse_date(meeting.date))
        and week_start <= meeting_date <= week_end
    ]
    st.caption(
        f"Встреч на неделе: {len(week_meetings)}. "
        f"Период: {ui.format_date_short(week_start)} — {ui.format_date_short(week_end)}."
    )

    if not workspace.meetings:
        st.info(
            "Встреч пока нет. Загрузите рабочий план XLSX в разделе «Задачи» "
            "или восстановите резервную копию."
        )
        return

    projects = {item.code: item.name for item in workspace.projects}
    employees = {item.code: item.full_name for item in workspace.employees}
    for offset in range(7):
        day = week_start + timedelta(days=offset)
        st.subheader(f"{WEEKDAYS[offset]}, {ui.format_date_short(day)}")
        day_meetings = _meetings_for_day(week_meetings, day)
        if not day_meetings:
            st.caption("Встреч нет.")
            continue
        for meeting in day_meetings:
            with st.container(border=True):
                time_text = meeting.start_time or "—"
                if meeting.end_time:
                    time_text += f"–{meeting.end_time}"
                st.markdown(f"**{time_text} · {meeting.title}**")
                place = meeting.place or "место не указано"
                st.caption(
                    f"{meeting.code} · "
                    f"{projects.get(meeting.project_code, meeting.project_code)} · "
                    f"{place}"
                )
                participants = ", ".join(
                    employees.get(code, code) for code in meeting.participant_codes
                )
                st.write(f"Участники: {participants or '—'}")
