"""Раздел «Резервная копия»: ZIP со всеми данными и оригиналами."""

from __future__ import annotations

import streamlit as st

from .. import ui
from ..archive import ArchiveError, archive_filename, build_archive, read_archive
from ..model import Workspace
from ..state import set_flash, set_workspace

PENDING_RESTORE_KEY = "pending_restore"
UPLOAD_NONCE_KEY = "backup_upload_nonce"


def _size_text(size: int) -> str:
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} КБ".replace(".", ",")
    return f"{size / (1024 * 1024):.2f} МБ".replace(".", ",")


def _summary(workspace: Workspace) -> None:
    counts = workspace.counts()
    left, middle, right = st.columns(3, gap="medium")
    with left:
        st.metric("Задач", counts["tasks"])
    with middle:
        st.metric("Встреч", counts["meetings"])
    with right:
        st.metric("Материалов", counts["documents"])
    st.caption(
        f"Проектов: {counts['projects']} · сотрудников: {counts['employees']} · "
        f"оригиналы материалов: {_size_text(workspace.material_total_bytes)}."
    )


def render(workspace: Workspace) -> None:
    st.subheader("Скачать архив")
    st.caption(
        "В ZIP входят все проекты, сотрудники, задачи, встречи, настройки, "
        "связи и оригиналы материалов независимо от фильтров."
    )
    _summary(workspace)
    try:
        archive = build_archive(workspace)
    except ArchiveError as exc:
        st.error(str(exc))
    else:
        filename = archive_filename(ui.local_now(workspace.settings))
        st.download_button(
            "Скачать ZIP",
            data=archive,
            file_name=filename,
            mime="application/zip",
            type="primary",
            width="stretch",
            key="backup_download",
        )
        st.caption(f"{filename} · {_size_text(len(archive))}")

    st.divider()
    st.subheader("Восстановить из архива")
    st.caption(
        "Архив проверяется полностью в памяти. Текущие данные заменяются "
        "только после подтверждения."
    )
    nonce = st.session_state.get(UPLOAD_NONCE_KEY, 0)
    uploaded = st.file_uploader(
        "ZIP-архив",
        type=["zip"],
        accept_multiple_files=False,
        key=f"backup_upload_{nonce}",
    )
    if st.button(
        "Проверить архив",
        key="backup_check",
        disabled=uploaded is None,
        width="stretch",
    ):
        try:
            candidate = read_archive(uploaded.getvalue())
        except ArchiveError as exc:
            st.session_state.pop(PENDING_RESTORE_KEY, None)
            st.error(str(exc))
        except Exception as exc:
            st.session_state.pop(PENDING_RESTORE_KEY, None)
            st.error(f"Не удалось проверить архив: {exc}")
        else:
            st.session_state[PENDING_RESTORE_KEY] = candidate
            st.success("Архив проверен. Текущие данные пока не изменены.")

    candidate = st.session_state.get(PENDING_RESTORE_KEY)
    if isinstance(candidate, Workspace):
        st.info(
            "В архиве: "
            f"проекты — {len(candidate.projects)}, "
            f"сотрудники — {len(candidate.employees)}, "
            f"задачи — {len(candidate.tasks)}, "
            f"встречи — {len(candidate.meetings)}, "
            f"материалы — {len(candidate.documents)} "
            f"({_size_text(candidate.material_total_bytes)})."
        )
        if st.button(
            "Подтвердить замену данных",
            key="backup_restore",
            type="primary",
            width="stretch",
        ):
            set_workspace(candidate)
            st.session_state.pop(PENDING_RESTORE_KEY, None)
            st.session_state.pop("pending_plan", None)
            st.session_state["backup_upload_nonce"] = nonce + 1
            set_flash("success", "Данные восстановлены из архива.")
            st.rerun()
