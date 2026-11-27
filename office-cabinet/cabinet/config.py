"""Общие константы интерфейса «Рабочего кабинета»."""

from __future__ import annotations

APP_TITLE = "Рабочий кабинет"
COMPANY_NAME = "Северная линия"
COMPANY_SUBTITLE = "Операционное сопровождение"
DEFAULT_PAGE = "overview"
BACKUP_NOTICE = (
    "Перед выходом скачайте резервную копию. При следующем посещении "
    "загрузите её. Автосохранения между посещениями нет"
)

NAV_ITEMS: tuple[tuple[str, str], ...] = (
    ("tasks", "Задачи"),
    ("calendar", "Календарь"),
    ("materials", "Материалы"),
    ("overview", "Обзор"),
    ("reports", "Отчёты"),
    ("backup", "Резервная копия"),
)

PAGE_META: dict[str, tuple[str, str]] = {
    "overview": (
        "Обзор проектов и задач",
        "Три показателя по выбранным задачам",
    ),
    "tasks": (
        "Задачи",
        "Импорт плана, реестр и изменение статуса",
    ),
    "calendar": (
        "Календарь",
        "Встречи по дням выбранной недели",
    ),
    "materials": (
        "Материалы",
        "Оригиналы документов и привязка к проектам",
    ),
    "reports": (
        "Отчёты",
        "Выгрузка текущей выборки задач",
    ),
    "backup": (
        "Резервная копия",
        "ZIP со всеми данными и оригиналами материалов",
    ),
}

TIMEZONES: tuple[str, ...] = (
    "Europe/Minsk",
    "Europe/Moscow",
    "Europe/Kaliningrad",
    "Asia/Yekaterinburg",
    "Asia/Novosibirsk",
    "Asia/Vladivostok",
    "UTC",
)
