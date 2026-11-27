"""Единая модель рабочего пространства.

Модель не зависит от Streamlit и не читает исходные файлы. Записи хранятся
в сеансе пользователя и сериализуются в резервную копию. Коды записей —
стабильные строки: при обновлении существующая запись заменяется по коду,
а не получает новый номер.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime, timezone
from typing import Any, Iterable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SCHEMA_VERSION = 1
ARCHIVE_FORMAT = "severnaya-liniya.workspace"
MAX_MATERIAL_FILE_BYTES = 5 * 1024 * 1024
MAX_MATERIALS_TOTAL_BYTES = 20 * 1024 * 1024

TASK_STATUSES = ("Новая", "В работе", "Ожидает", "Выполнена", "Отменена")
TASK_PRIORITIES = ("Высокий", "Средний", "Низкий")
PROJECT_STATUSES = ("Планирование", "В работе", "На паузе", "Завершён")
MEETING_STATUSES = ("Запланирована", "Проведена", "Отменена")
DOCUMENT_TYPES = (
    "Паспорт проекта",
    "Повестка встречи",
    "Рабочий план",
    "Исходные данные",
    "Прочее",
)


class ModelError(ValueError):
    """Ошибка структуры или целостности модели."""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _as_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value)


def _as_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple, set)):
        raise ModelError("Ожидался список строковых кодов.")
    result: list[str] = []
    for item in value:
        text = _as_str(item).strip()
        if text:
            result.append(text)
    return result


def _as_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ModelError(f"Ожидалось число, получено: {value!r}.") from exc


def _as_int(value: Any, default: int = 0) -> int:
    if value in (None, ""):
        return default
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ModelError(f"Ожидалось целое число, получено: {value!r}.") from exc


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "да", "истина"}
    return bool(value)


def _as_dict(value: Any, label: str) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ModelError(f"{label}: ожидался объект.")
    return value


def _as_dict_list(value: Any, label: str) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ModelError(f"{label}: ожидался список.")
    result: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            raise ModelError(f"{label}: каждая запись должна быть объектом.")
        result.append(item)
    return result


def _parse_clock(value: str, label: str) -> tuple[int, int]:
    text = _as_str(value).strip()
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", text)
    if not match:
        raise ModelError(f"{label}: ожидалось время в формате ЧЧ:ММ.")
    hours, minutes = int(match.group(1)), int(match.group(2))
    if hours > 23 or minutes > 59:
        raise ModelError(f"{label}: некорректное время.")
    return hours, minutes


def _validate_timezone(value: str) -> None:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ModelError(f"Неизвестный часовой пояс: {value}.") from exc


@dataclass
class Settings:
    coordinator_name: str = "Марина Соколова"
    coordinator_role: str = "Координатор проектов"
    timezone: str = "Europe/Minsk"
    workday_start: str = "09:00"
    workday_end: str = "18:00"
    week_start: int = 0
    deadline_warning_days: int = 3
    show_completed: bool = True
    compact_tables: bool = False

    @classmethod
    def from_dict(cls, data: Any) -> "Settings":
        payload = _as_dict(data, "Настройки")
        defaults = cls()
        return cls(
            coordinator_name=_as_str(
                payload.get("coordinator_name"), defaults.coordinator_name
            ).strip()
            or defaults.coordinator_name,
            coordinator_role=_as_str(
                payload.get("coordinator_role"), defaults.coordinator_role
            ).strip()
            or defaults.coordinator_role,
            timezone=_as_str(payload.get("timezone"), defaults.timezone).strip()
            or defaults.timezone,
            workday_start=_as_str(
                payload.get("workday_start"), defaults.workday_start
            ).strip()
            or defaults.workday_start,
            workday_end=_as_str(
                payload.get("workday_end"), defaults.workday_end
            ).strip()
            or defaults.workday_end,
            week_start=_as_int(payload.get("week_start"), defaults.week_start),
            deadline_warning_days=_as_int(
                payload.get("deadline_warning_days"), defaults.deadline_warning_days
            ),
            show_completed=_as_bool(
                payload.get("show_completed"), defaults.show_completed
            ),
            compact_tables=_as_bool(
                payload.get("compact_tables"), defaults.compact_tables
            ),
        )

    def validate(self) -> None:
        if not self.coordinator_name.strip():
            raise ModelError("Имя координатора не может быть пустым.")
        _validate_timezone(self.timezone)
        start = _parse_clock(self.workday_start, "Начало рабочего дня")
        end = _parse_clock(self.workday_end, "Окончание рабочего дня")
        if start >= end:
            raise ModelError("Начало рабочего дня должно быть раньше окончания.")
        if self.week_start not in (0, 6):
            raise ModelError("Неделя может начинаться в понедельник или воскресенье.")
        if not 0 <= self.deadline_warning_days <= 30:
            raise ModelError("Горизонт предупреждения о сроках должен быть от 0 до 30 дней.")


@dataclass
class Employee:
    code: str
    full_name: str
    position: str = ""
    department: str = ""
    email: str = ""
    active: bool = True

    @classmethod
    def from_dict(cls, data: Any) -> "Employee":
        payload = _as_dict(data, "Сотрудник")
        return cls(
            code=_as_str(payload.get("code")).strip(),
            full_name=_as_str(payload.get("full_name")).strip(),
            position=_as_str(payload.get("position")).strip(),
            department=_as_str(payload.get("department")).strip(),
            email=_as_str(payload.get("email")).strip(),
            active=_as_bool(payload.get("active"), True),
        )


@dataclass
class Project:
    code: str
    name: str
    owner_code: str = ""
    start_date: str = ""
    end_date: str = ""
    status: str = "В работе"
    goal: str = ""

    @classmethod
    def from_dict(cls, data: Any) -> "Project":
        payload = _as_dict(data, "Проект")
        return cls(
            code=_as_str(payload.get("code")).strip(),
            name=_as_str(payload.get("name")).strip(),
            owner_code=_as_str(payload.get("owner_code")).strip(),
            start_date=_as_str(payload.get("start_date")).strip(),
            end_date=_as_str(payload.get("end_date")).strip(),
            status=_as_str(payload.get("status"), "В работе").strip() or "В работе",
            goal=_as_str(payload.get("goal")).strip(),
        )


@dataclass
class Task:
    code: str
    project_code: str
    title: str
    assignee_code: str = ""
    status: str = "Новая"
    priority: str = "Средний"
    plan_date: str = ""
    start_time: str = ""
    planned_hours: float = 0.0
    due_date: str = ""
    completed_date: str = ""
    comment: str = ""
    document_codes: list[str] = field(default_factory=list)
    meeting_codes: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Any) -> "Task":
        payload = _as_dict(data, "Задача")
        return cls(
            code=_as_str(payload.get("code")).strip(),
            project_code=_as_str(payload.get("project_code")).strip(),
            title=_as_str(payload.get("title")).strip(),
            assignee_code=_as_str(payload.get("assignee_code")).strip(),
            status=_as_str(payload.get("status"), "Новая").strip() or "Новая",
            priority=_as_str(payload.get("priority"), "Средний").strip() or "Средний",
            plan_date=_as_str(payload.get("plan_date")).strip(),
            start_time=_as_str(payload.get("start_time")).strip(),
            planned_hours=_as_float(payload.get("planned_hours"), 0.0),
            due_date=_as_str(payload.get("due_date")).strip(),
            completed_date=_as_str(payload.get("completed_date")).strip(),
            comment=_as_str(payload.get("comment")).strip(),
            document_codes=_as_str_list(payload.get("document_codes")),
            meeting_codes=_as_str_list(payload.get("meeting_codes")),
        )


@dataclass
class Meeting:
    code: str
    project_code: str
    title: str
    date: str = ""
    start_time: str = ""
    end_time: str = ""
    participant_codes: list[str] = field(default_factory=list)
    place: str = ""
    status: str = "Запланирована"
    agenda: str = ""
    document_codes: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Any) -> "Meeting":
        payload = _as_dict(data, "Встреча")
        return cls(
            code=_as_str(payload.get("code")).strip(),
            project_code=_as_str(payload.get("project_code")).strip(),
            title=_as_str(payload.get("title")).strip(),
            date=_as_str(payload.get("date")).strip(),
            start_time=_as_str(payload.get("start_time")).strip(),
            end_time=_as_str(payload.get("end_time")).strip(),
            participant_codes=_as_str_list(payload.get("participant_codes")),
            place=_as_str(payload.get("place")).strip(),
            status=_as_str(payload.get("status"), "Запланирована").strip()
            or "Запланирована",
            agenda=_as_str(payload.get("agenda")).strip(),
            document_codes=_as_str_list(payload.get("document_codes")),
        )


@dataclass
class DocumentLink:
    """Карточка материала и её связи с проектом, задачами и встречами.

    Сам файл не хранится в приложении и не попадает в общую папку. В сеансе
    и резервной копии остаются только метаданные и коды связей.
    """

    code: str
    title: str
    filename: str = ""
    document_type: str = "Прочее"
    project_code: str = ""
    task_codes: list[str] = field(default_factory=list)
    meeting_codes: list[str] = field(default_factory=list)
    revision: str = ""
    note: str = ""
    added_at: str = ""
    content: bytes = field(default_factory=bytes, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: Any) -> "DocumentLink":
        payload = _as_dict(data, "Материал")
        return cls(
            code=_as_str(payload.get("code")).strip(),
            title=_as_str(payload.get("title")).strip(),
            filename=_as_str(payload.get("filename")).strip(),
            document_type=_as_str(payload.get("document_type"), "Прочее").strip()
            or "Прочее",
            project_code=_as_str(payload.get("project_code")).strip(),
            task_codes=_as_str_list(payload.get("task_codes")),
            meeting_codes=_as_str_list(payload.get("meeting_codes")),
            revision=_as_str(payload.get("revision")).strip(),
            note=_as_str(payload.get("note")).strip(),
            added_at=_as_str(payload.get("added_at")).strip(),
        )


@dataclass
class Workspace:
    schema_version: int = SCHEMA_VERSION
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    settings: Settings = field(default_factory=Settings)
    projects: list[Project] = field(default_factory=list)
    employees: list[Employee] = field(default_factory=list)
    tasks: list[Task] = field(default_factory=list)
    meetings: list[Meeting] = field(default_factory=list)
    documents: list[DocumentLink] = field(default_factory=list)

    @classmethod
    def empty(cls, settings: Settings | None = None) -> "Workspace":
        now = utc_now_iso()
        return cls(
            schema_version=SCHEMA_VERSION,
            created_at=now,
            updated_at=now,
            settings=settings or Settings(),
        )

    @classmethod
    def from_dict(cls, data: Any) -> "Workspace":
        payload = _as_dict(data, "Рабочее пространство")
        version = _as_int(payload.get("schema_version"), SCHEMA_VERSION)
        if version != SCHEMA_VERSION:
            raise ModelError(
                f"Неподдерживаемая версия модели: {version}. "
                f"Ожидается {SCHEMA_VERSION}."
            )
        now = utc_now_iso()
        return cls(
            schema_version=version,
            created_at=_as_str(payload.get("created_at"), now) or now,
            updated_at=_as_str(payload.get("updated_at"), now) or now,
            settings=Settings.from_dict(payload.get("settings")),
            projects=[
                Project.from_dict(item)
                for item in _as_dict_list(payload.get("projects"), "Проекты")
            ],
            employees=[
                Employee.from_dict(item)
                for item in _as_dict_list(payload.get("employees"), "Сотрудники")
            ],
            tasks=[
                Task.from_dict(item)
                for item in _as_dict_list(payload.get("tasks"), "Задачи")
            ],
            meetings=[
                Meeting.from_dict(item)
                for item in _as_dict_list(payload.get("meetings"), "Встречи")
            ],
            documents=[
                DocumentLink.from_dict(item)
                for item in _as_dict_list(payload.get("documents"), "Материалы")
            ],
        )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for document in data["documents"]:
            document.pop("content", None)
        return data

    @property
    def material_total_bytes(self) -> int:
        return sum(len(document.content or b"") for document in self.documents)

    @property
    def is_empty(self) -> bool:
        return not any(
            (self.projects, self.employees, self.tasks, self.meetings, self.documents)
        )

    def counts(self) -> dict[str, int]:
        return {
            "projects": len(self.projects),
            "employees": len(self.employees),
            "tasks": len(self.tasks),
            "meetings": len(self.meetings),
            "documents": len(self.documents),
        }

    def touch(self) -> None:
        self.updated_at = utc_now_iso()

    def validate(self) -> None:
        if self.schema_version != SCHEMA_VERSION:
            raise ModelError("Версия модели не соответствует текущей версии приложения.")
        self.settings.validate()

        _validate_unique_codes(self.projects, "проектов")
        _validate_unique_codes(self.employees, "сотрудников")
        _validate_unique_codes(self.tasks, "задач")
        _validate_unique_codes(self.meetings, "встреч")
        _validate_unique_codes(self.documents, "материалов")

        project_codes = {item.code for item in self.projects}
        employee_codes = {item.code for item in self.employees}
        task_codes = {item.code for item in self.tasks}
        meeting_codes = {item.code for item in self.meetings}

        for project in self.projects:
            if not project.name:
                raise ModelError(f"Проект {project.code}: не указано название.")
            if project.owner_code and project.owner_code not in employee_codes:
                raise ModelError(
                    f"Проект {project.code}: владелец {project.owner_code} не найден."
                )

        for task in self.tasks:
            if not task.title:
                raise ModelError(f"Задача {task.code}: не указано название.")
            if task.project_code and task.project_code not in project_codes:
                raise ModelError(
                    f"Задача {task.code}: проект {task.project_code} не найден."
                )
            if task.assignee_code and task.assignee_code not in employee_codes:
                raise ModelError(
                    f"Задача {task.code}: исполнитель {task.assignee_code} не найден."
                )

        for meeting in self.meetings:
            if not meeting.title:
                raise ModelError(f"Встреча {meeting.code}: не указана тема.")
            if meeting.project_code and meeting.project_code not in project_codes:
                raise ModelError(
                    f"Встреча {meeting.code}: проект {meeting.project_code} не найден."
                )
            for participant in meeting.participant_codes:
                if participant not in employee_codes:
                    raise ModelError(
                        f"Встреча {meeting.code}: участник {participant} не найден."
                    )

        for document in self.documents:
            if not document.title:
                raise ModelError(f"Материал {document.code}: не указано название.")
            if document.project_code and document.project_code not in project_codes:
                raise ModelError(
                    f"Материал {document.code}: проект {document.project_code} не найден."
                )
            for code in document.task_codes:
                if code not in task_codes:
                    raise ModelError(
                        f"Материал {document.code}: задача {code} не найдена."
                    )
            for code in document.meeting_codes:
                if code not in meeting_codes:
                    raise ModelError(
                        f"Материал {document.code}: встреча {code} не найдена."
                    )
            size = len(document.content or b"")
            if size > MAX_MATERIAL_FILE_BYTES:
                raise ModelError(
                    f"Материал {document.code}: размер файла больше 5 МБ."
                )
        if self.material_total_bytes > MAX_MATERIALS_TOTAL_BYTES:
            raise ModelError("Общий размер материалов больше 20 МБ.")

    @staticmethod
    def next_code(prefix: str, records: Iterable[Any], width: int = 3) -> str:
        """Возвращает следующий свободный код, не меняя существующие."""
        prefix = prefix.strip()
        if not prefix:
            raise ModelError("Префикс кода не может быть пустым.")
        pattern = re.compile(rf"^{re.escape(prefix)}-(\d+)$")
        maximum = 0
        for record in records:
            code = _as_str(getattr(record, "code", "")).strip()
            match = pattern.fullmatch(code)
            if match:
                maximum = max(maximum, int(match.group(1)))
        return f"{prefix}-{maximum + 1:0{width}d}"

    @staticmethod
    def upsert_by_code(records: list[Any], record: Any) -> bool:
        """Обновляет запись с тем же кодом или добавляет новую.

        Возвращает True, если запись добавлена, и False, если обновлена.
        """
        code = _as_str(getattr(record, "code", "")).strip()
        if not code:
            raise ModelError("Нельзя сохранить запись без кода.")
        for index, existing in enumerate(records):
            if _as_str(getattr(existing, "code", "")).strip() == code:
                records[index] = record
                return False
        records.append(record)
        return True


def _validate_unique_codes(records: Iterable[Any], label: str) -> None:
    seen: set[str] = set()
    for record in records:
        code = _as_str(getattr(record, "code", "")).strip()
        if not code:
            raise ModelError(f"В списке {label} есть запись без кода.")
        if code in seen:
            raise ModelError(f"Повторяющийся код в списке {label}: {code}.")
        seen.add(code)


def dataclass_field_names(cls: type[Any]) -> tuple[str, ...]:
    """Вспомогательная функция для диагностики и будущих миграций."""
    return tuple(item.name for item in fields(cls))
