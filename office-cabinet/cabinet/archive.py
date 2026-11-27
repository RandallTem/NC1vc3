"""Резервная копия сеанса в ZIP: данные, оригиналы материалов и связи."""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Any

from .model import (
    ARCHIVE_FORMAT,
    MAX_MATERIAL_FILE_BYTES,
    MAX_MATERIALS_TOTAL_BYTES,
    SCHEMA_VERSION,
    ModelError,
    Workspace,
    utc_now_iso,
)

MAX_METADATA_BYTES = 2 * 1024 * 1024


class ArchiveError(ValueError):
    """Архив не удалось прочитать или проверить."""


def _suffix(filename: str) -> str:
    suffix = PurePosixPath(filename).suffix.lower()
    return suffix if suffix in {".docx", ".txt"} else ".bin"


def _member_name(code: str, filename: str) -> str:
    return f"materials/{code}{_suffix(filename)}"


def build_archive(workspace: Workspace) -> bytes:
    """Собирает ZIP в памяти, не записывая оригиналы на диск."""
    workspace.validate()
    workspace_payload = workspace.to_dict()
    for payload, document in zip(workspace_payload["documents"], workspace.documents):
        if not document.content:
            raise ArchiveError(
                f"Материал {document.code} не содержит оригинала. "
                "Удалите его или загрузите файл заново."
            )
        payload["archive_path"] = _member_name(document.code, document.filename)
        payload["size"] = len(document.content)

    metadata = {
        "format": ARCHIVE_FORMAT,
        "schema_version": SCHEMA_VERSION,
        "exported_at": utc_now_iso(),
        "workspace": workspace_payload,
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "workspace.json",
            json.dumps(metadata, ensure_ascii=False, indent=2).encode("utf-8"),
        )
        for document in workspace.documents:
            archive.writestr(
                _member_name(document.code, document.filename), document.content
            )
    return buffer.getvalue()


def _check_member(name: str) -> None:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name:
        raise ArchiveError("Архив содержит недопустимый путь к файлу.")


def read_archive(raw: bytes) -> Workspace:
    """Проверяет ZIP и собирает рабочее пространство в памяти."""
    if not raw:
        raise ArchiveError("Файл архива пуст.")
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile as exc:
        raise ArchiveError("Архив должен быть ZIP-файлом.") from exc

    with archive:
        members = [info for info in archive.infolist() if not info.is_dir()]
        names = {info.filename for info in members}
        if len(names) != len(members):
            raise ArchiveError("Архив содержит повторяющиеся имена файлов.")
        for info in members:
            _check_member(info.filename)
        if "workspace.json" not in names:
            raise ArchiveError("В архиве нет файла workspace.json.")
        metadata_info = archive.getinfo("workspace.json")
        if metadata_info.file_size > MAX_METADATA_BYTES:
            raise ArchiveError("Служебный файл архива слишком большой.")

        total = 0
        for info in members:
            if info.filename == "workspace.json":
                continue
            if not info.filename.startswith("materials/"):
                raise ArchiveError(
                    f"В архиве найден неизвестный файл: {info.filename}."
                )
            if info.file_size > MAX_MATERIAL_FILE_BYTES:
                raise ArchiveError(
                    f"Файл {info.filename} больше допустимых 5 МБ."
                )
            total += info.file_size
            if total > MAX_MATERIALS_TOTAL_BYTES:
                raise ArchiveError("Общий размер материалов в архиве больше 20 МБ.")

        try:
            metadata = json.loads(
                archive.read("workspace.json").decode("utf-8-sig")
            )
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ArchiveError("Не удалось прочитать служебный файл архива.") from exc

        if not isinstance(metadata, dict):
            raise ArchiveError("Служебный файл архива должен быть объектом.")
        if metadata.get("format") != ARCHIVE_FORMAT:
            raise ArchiveError("Это не архив «Рабочего кабинета» Северной линии.")
        if metadata.get("schema_version") != SCHEMA_VERSION:
            raise ArchiveError(
                f"Версия архива {metadata.get('schema_version')!r} "
                f"не поддерживается. Ожидается {SCHEMA_VERSION}."
            )
        workspace_payload = metadata.get("workspace")
        if not isinstance(workspace_payload, dict):
            raise ArchiveError("В архиве отсутствует рабочее пространство.")

        try:
            workspace = Workspace.from_dict(workspace_payload)
        except ModelError as exc:
            raise ArchiveError(f"Архив содержит некорректные данные: {exc}") from exc

        documents_payload = workspace_payload.get("documents") or []
        if not isinstance(documents_payload, list):
            raise ArchiveError("Список материалов в архиве имеет неверный формат.")
        if len(documents_payload) != len(workspace.documents):
            raise ArchiveError("Список материалов в архиве не совпадает с данными.")

        used: set[str] = set()
        total = 0
        for payload, document in zip(documents_payload, workspace.documents):
            if not isinstance(payload, dict):
                raise ArchiveError("Описание материала в архиве имеет неверный формат.")
            member = payload.get("archive_path")
            if not isinstance(member, str) or not member.startswith("materials/"):
                raise ArchiveError(f"Для материала {document.code} не указан файл.")
            if member in used:
                raise ArchiveError(f"Файл {member} указан для нескольких материалов.")
            if member not in names:
                raise ArchiveError(
                    f"В архиве нет оригинала материала {document.code}."
                )
            info = archive.getinfo(member)
            if info.file_size > MAX_MATERIAL_FILE_BYTES:
                raise ArchiveError(f"Оригинал {document.code} больше 5 МБ.")
            content = archive.read(member)
            total += len(content)
            if total > MAX_MATERIALS_TOTAL_BYTES:
                raise ArchiveError("Общий размер материалов больше 20 МБ.")
            document.content = content
            used.add(member)

        material_members = {
            info.filename for info in members if info.filename.startswith("materials/")
        }
        if material_members != used:
            raise ArchiveError("В архиве есть файлы, не связанные с материалами.")

        try:
            workspace.validate()
        except ModelError as exc:
            raise ArchiveError(f"Архив содержит некорректные связи: {exc}") from exc
        return workspace


def archive_filename(now: datetime | None = None) -> str:
    moment = now or datetime.now(timezone.utc)
    return f"severnaya-liniya-backup-{moment:%Y%m%d-%H%M}.zip"
