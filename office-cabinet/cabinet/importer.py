"""Проверка и импорт рабочего плана из XLSX."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, time
from io import BytesIO
from typing import Any, Iterable

import openpyxl
from openpyxl.utils.datetime import from_excel

from .model import (
    MEETING_STATUSES,
    PROJECT_STATUSES,
    TASK_PRIORITIES,
    TASK_STATUSES,
    Employee,
    Meeting,
    ModelError,
    Project,
    Task,
    Workspace,
)

MAX_XLSX_BYTES = 20 * 1024 * 1024
SHEETS = ("Задачи", "Встречи", "Проекты", "Сотрудники")

HEADERS = {
    "Задачи": (
        "Код задачи",
        "Код проекта",
        "Название задачи",
        "Код ответственного",
        "Статус",
        "Приоритет",
        "Дата плана",
        "Начало работы",
        "План, ч",
        "Срок",
        "Дата завершения",
        "Комментарий",
    ),
    "Встречи": (
        "Код встречи",
        "Код проекта",
        "Тема встречи",
        "Дата",
        "Начало",
        "Окончание",
        "Коды участников",
        "Место",
        "Статус",
        "Повестка",
    ),
    "Проекты": (
        "Код проекта",
        "Название проекта",
        "Код владельца",
        "Начало",
        "Завершение",
        "Статус",
        "Цель проекта",
    ),
    "Сотрудники": ("Код сотрудника", "ФИО", "Должность", "Подразделение"),
}


class WorkbookError(ValueError):
    """XLSX не прошёл проверку и не может заменить текущие данные."""


@dataclass
class ImportedPlan:
    filename: str
    projects: list[Project] = field(default_factory=list)
    employees: list[Employee] = field(default_factory=list)
    tasks: list[Task] = field(default_factory=list)
    meetings: list[Meeting] = field(default_factory=list)

    @property
    def counts(self) -> dict[str, int]:
        return {
            "projects": len(self.projects),
            "employees": len(self.employees),
            "tasks": len(self.tasks),
            "meetings": len(self.meetings),
        }


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _date(value: Any, label: str, row: int, required: bool = True) -> str:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return from_excel(value).date().isoformat()
        except (TypeError, ValueError, OverflowError) as exc:
            raise WorkbookError(f"{label}, строка {row}: некорректная дата.") from exc
    text = _text(value)
    if not text:
        if required:
            raise WorkbookError(f"{label}, строка {row}: дата не заполнена.")
        return ""
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text).date().isoformat()
    except ValueError as exc:
        raise WorkbookError(
            f"{label}, строка {row}: дата {text!r} не распознана."
        ) from exc


def _clock(value: Any, label: str, row: int) -> str:
    if isinstance(value, time):
        return value.strftime("%H:%M")
    if isinstance(value, datetime):
        return value.strftime("%H:%M")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return from_excel(value).strftime("%H:%M")
        except (TypeError, ValueError, OverflowError) as exc:
            raise WorkbookError(f"{label}, строка {row}: некорректное время.") from exc
    text = _text(value)
    if not text:
        return ""
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).strftime("%H:%M")
        except ValueError:
            continue
    raise WorkbookError(f"{label}, строка {row}: время {text!r} не распознано.")


def _number(value: Any, label: str, row: int) -> float:
    if value in (None, ""):
        return 0.0
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    text = _text(value).replace(",", ".")
    try:
        return float(text)
    except ValueError as exc:
        raise WorkbookError(f"{label}, строка {row}: ожидалось число.") from exc


def _status(value: Any, allowed: Iterable[str], label: str, row: int) -> str:
    text = _text(value)
    if not text:
        raise WorkbookError(f"{label}, строка {row}: статус не заполнен.")
    if text not in allowed:
        raise WorkbookError(f"{label}, строка {row}: недопустимый статус {text!r}.")
    return text


def _rows(worksheet: Any, sheet: str) -> Iterable[tuple[int, dict[str, Any]]]:
    values = worksheet.iter_rows(values_only=True)
    try:
        header_row = next(values)
    except StopIteration as exc:
        raise WorkbookError(f"Лист «{sheet}» пуст.") from exc
    headers = [_text(value) for value in header_row]
    filled = [header for header in headers if header]
    if len(filled) != len(set(filled)):
        raise WorkbookError(f"Лист «{sheet}»: повторяющиеся названия столбцов.")
    positions = {header: index for index, header in enumerate(headers) if header}
    missing = [header for header in HEADERS[sheet] if header not in positions]
    if missing:
        raise WorkbookError(
            f"Лист «{sheet}»: нет обязательных столбцов: {', '.join(missing)}."
        )
    for row_number, row in enumerate(values, start=2):
        if all(value in (None, "") for value in row):
            continue
        yield row_number, {
            header: row[positions[header]] if positions[header] < len(row) else None
            for header in HEADERS[sheet]
        }


def _unique(code: str, seen: set[str], sheet: str, row: int) -> None:
    if not code:
        raise WorkbookError(f"Лист «{sheet}», строка {row}: пустой код.")
    if code in seen:
        raise WorkbookError(
            f"Лист «{sheet}», строка {row}: повторяющийся код {code}."
        )
    seen.add(code)


def _require(code: str, known: set[str], label: str, sheet: str, row: int) -> None:
    if not code:
        raise WorkbookError(f"Лист «{sheet}», строка {row}: не заполнен {label}.")
    if code not in known:
        raise WorkbookError(
            f"Лист «{sheet}», строка {row}: {label} {code} не найден."
        )


def parse_plan(data: bytes, filename: str = "Рабочий_план.xlsx") -> ImportedPlan:
    """Читает четыре листа, проверяет данные и возвращает набор для замены."""
    if not data:
        raise WorkbookError("Файл XLSX пуст.")
    if len(data) > MAX_XLSX_BYTES:
        raise WorkbookError("Файл XLSX больше 20 МБ.")
    try:
        workbook = openpyxl.load_workbook(
            BytesIO(data), read_only=True, data_only=True
        )
    except Exception as exc:
        raise WorkbookError("Не удалось открыть файл как XLSX.") from exc

    try:
        missing_sheets = [sheet for sheet in SHEETS if sheet not in workbook.sheetnames]
        if missing_sheets:
            raise WorkbookError(
                "В файле нет листов: " + ", ".join(missing_sheets) + "."
            )

        employees: list[Employee] = []
        employee_codes: set[str] = set()
        for row, values in _rows(workbook["Сотрудники"], "Сотрудники"):
            code = _text(values["Код сотрудника"])
            _unique(code, employee_codes, "Сотрудники", row)
            name = _text(values["ФИО"])
            if not name:
                raise WorkbookError(f"Лист «Сотрудники», строка {row}: не заполнено ФИО.")
            employees.append(
                Employee(
                    code=code,
                    full_name=name,
                    position=_text(values["Должность"]),
                    department=_text(values["Подразделение"]),
                )
            )
        if not employees:
            raise WorkbookError("Лист «Сотрудники» не содержит строк.")

        projects: list[Project] = []
        project_codes: set[str] = set()
        for row, values in _rows(workbook["Проекты"], "Проекты"):
            code = _text(values["Код проекта"])
            _unique(code, project_codes, "Проекты", row)
            name = _text(values["Название проекта"])
            if not name:
                raise WorkbookError(f"Лист «Проекты», строка {row}: нет названия.")
            owner = _text(values["Код владельца"])
            _require(owner, employee_codes, "владелец", "Проекты", row)
            projects.append(
                Project(
                    code=code,
                    name=name,
                    owner_code=owner,
                    start_date=_date(values["Начало"], "Проекты", row),
                    end_date=_date(values["Завершение"], "Проекты", row),
                    status=_status(
                        values["Статус"], PROJECT_STATUSES, "Проекты", row
                    ),
                    goal=_text(values["Цель проекта"]),
                )
            )
        if not projects:
            raise WorkbookError("Лист «Проекты» не содержит строк.")

        tasks: list[Task] = []
        task_codes: set[str] = set()
        for row, values in _rows(workbook["Задачи"], "Задачи"):
            code = _text(values["Код задачи"])
            _unique(code, task_codes, "Задачи", row)
            project = _text(values["Код проекта"])
            _require(project, project_codes, "проект", "Задачи", row)
            assignee = _text(values["Код ответственного"])
            _require(assignee, employee_codes, "ответственный", "Задачи", row)
            title = _text(values["Название задачи"])
            if not title:
                raise WorkbookError(f"Лист «Задачи», строка {row}: нет названия.")
            priority = _text(values["Приоритет"]) or "Средний"
            if priority not in TASK_PRIORITIES:
                raise WorkbookError(
                    f"Лист «Задачи», строка {row}: недопустимый приоритет {priority!r}."
                )
            tasks.append(
                Task(
                    code=code,
                    project_code=project,
                    title=title,
                    assignee_code=assignee,
                    status=_status(values["Статус"], TASK_STATUSES, "Задачи", row),
                    priority=priority,
                    plan_date=_date(values["Дата плана"], "Задачи", row),
                    start_time=_clock(values["Начало работы"], "Задачи", row),
                    planned_hours=_number(values["План, ч"], "Задачи", row),
                    due_date=_date(values["Срок"], "Задачи", row),
                    completed_date=_date(
                        values["Дата завершения"], "Задачи", row, required=False
                    ),
                    comment=_text(values["Комментарий"]),
                )
            )
        if not tasks:
            raise WorkbookError("Лист «Задачи» не содержит строк.")

        meetings: list[Meeting] = []
        meeting_codes: set[str] = set()
        for row, values in _rows(workbook["Встречи"], "Встречи"):
            code = _text(values["Код встречи"])
            _unique(code, meeting_codes, "Встречи", row)
            project = _text(values["Код проекта"])
            _require(project, project_codes, "проект", "Встречи", row)
            title = _text(values["Тема встречи"])
            if not title:
                raise WorkbookError(f"Лист «Встречи», строка {row}: нет темы.")
            participants = [
                part.strip()
                for part in re.split(r"[;,\n]+", _text(values["Коды участников"]))
                if part.strip()
            ]
            for participant in participants:
                _require(
                    participant,
                    employee_codes,
                    "участник",
                    "Встречи",
                    row,
                )
            meetings.append(
                Meeting(
                    code=code,
                    project_code=project,
                    title=title,
                    date=_date(values["Дата"], "Встречи", row),
                    start_time=_clock(values["Начало"], "Встречи", row),
                    end_time=_clock(values["Окончание"], "Встречи", row),
                    participant_codes=participants,
                    place=_text(values["Место"]),
                    status=_status(
                        values["Статус"], MEETING_STATUSES, "Встречи", row
                    ),
                    agenda=_text(values["Повестка"]),
                )
            )
        if not meetings:
            raise WorkbookError("Лист «Встречи» не содержит строк.")
    finally:
        workbook.close()

    candidate = Workspace.empty()
    candidate.projects = projects
    candidate.employees = employees
    candidate.tasks = tasks
    candidate.meetings = meetings
    try:
        candidate.validate()
    except ModelError as exc:
        raise WorkbookError(f"Проверка связей не пройдена: {exc}") from exc

    return ImportedPlan(
        filename=filename,
        projects=projects,
        employees=employees,
        tasks=tasks,
        meetings=meetings,
    )


def apply_plan(workspace: Workspace, plan: ImportedPlan) -> None:
    """Заменяет импортируемый набор, сохраняя материалы и их валидные связи."""
    project_codes = {project.code for project in plan.projects}
    task_codes = {task.code for task in plan.tasks}
    meeting_codes = {meeting.code for meeting in plan.meetings}
    workspace.projects = plan.projects
    workspace.employees = plan.employees
    workspace.tasks = plan.tasks
    workspace.meetings = plan.meetings
    for document in workspace.documents:
        if document.project_code and document.project_code not in project_codes:
            document.project_code = ""
        document.task_codes = [
            code for code in document.task_codes if code in task_codes
        ]
        document.meeting_codes = [
            code for code in document.meeting_codes if code in meeting_codes
        ]
    workspace.touch()
