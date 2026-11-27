"""Раздел «Материалы»: оригиналы DOCX/TXT и привязка к проекту."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from ..model import (
    MAX_MATERIAL_FILE_BYTES,
    MAX_MATERIALS_TOTAL_BYTES,
    DocumentLink,
    Workspace,
    utc_now_iso,
)
from ..state import set_flash

UPLOAD_NONCE_KEY = "materials_upload_nonce"


def _size_text(size: int) -> str:
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} КБ".replace(".", ",")
    return f"{size / (1024 * 1024):.2f} МБ".replace(".", ",")


def _mime(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".docx":
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return "text/plain"


def render(workspace: Workspace) -> None:
    if not workspace.projects:
        st.info(
            "Сначала загрузите рабочий план XLSX в разделе «Задачи», чтобы "
            "привязать материалы к проектам."
        )
        return

    project_options = [item.code for item in workspace.projects]
    project_names = {item.code: item.name for item in workspace.projects}
    if st.session_state.get("materials_project") not in project_options:
        st.session_state["materials_project"] = project_options[0]
    project = st.selectbox(
        "Проект для загружаемых файлов",
        options=project_options,
        format_func=lambda code: f"{code} · {project_names.get(code, code)}",
        key="materials_project",
    )

    nonce = st.session_state.get(UPLOAD_NONCE_KEY, 0)
    files = st.file_uploader(
        "Файлы DOCX или TXT",
        type=["docx", "txt"],
        accept_multiple_files=True,
        key=f"materials_upload_{nonce}",
        help="До 5 МБ на файл и до 20 МБ суммарно. Содержимое не извлекается.",
    )
    used = workspace.material_total_bytes
    st.caption(
        f"Занято: {_size_text(used)} из 20 МБ. Один файл — не больше 5 МБ."
    )

    if st.button(
        "Добавить материалы",
        key="materials_add",
        type="primary",
        disabled=not files,
        width="stretch",
    ):
        pending: list[tuple[str, bytes]] = []
        error = ""
        for uploaded in files:
            data = uploaded.getvalue()
            suffix = Path(uploaded.name).suffix.lower()
            if suffix not in {".docx", ".txt"}:
                error = f"Файл {uploaded.name}: допустимы только DOCX и TXT."
                break
            if not data:
                error = f"Файл {uploaded.name} пуст."
                break
            if len(data) > MAX_MATERIAL_FILE_BYTES:
                error = f"Файл {uploaded.name} больше 5 МБ."
                break
            pending.append((uploaded.name, data))
        if not error and used + sum(len(data) for _, data in pending) > MAX_MATERIALS_TOTAL_BYTES:
            error = "Общий размер материалов превысит 20 МБ."
        if error:
            st.error(error)
        else:
            for filename, data in pending:
                code = Workspace.next_code("DOC", workspace.documents)
                workspace.documents.append(
                    DocumentLink(
                        code=code,
                        title=Path(filename).stem or filename,
                        filename=filename,
                        document_type=Path(filename).suffix.lstrip(".").upper(),
                        project_code=project,
                        added_at=utc_now_iso(),
                        content=data,
                    )
                )
            workspace.touch()
            st.session_state[UPLOAD_NONCE_KEY] = nonce + 1
            set_flash("success", f"Добавлено файлов: {len(pending)}.")
            st.rerun()

    st.subheader("Материалы в сеансе")
    if not workspace.documents:
        st.info("Материалов пока нет.")
        return

    for document in sorted(workspace.documents, key=lambda item: item.code):
        with st.container(border=True):
            st.markdown(f"**{document.code} · {document.title}**")
            project_name = project_names.get(document.project_code, "")
            project_label = (
                f"{document.project_code} · {project_name}"
                if document.project_code and project_name
                else document.project_code or "без проекта"
            )
            st.caption(
                f"{project_label} · {document.filename} · "
                f"{_size_text(len(document.content or b''))}"
            )
            if document.content:
                st.download_button(
                    "Скачать оригинал",
                    data=document.content,
                    file_name=document.filename,
                    mime=_mime(document.filename),
                    key=f"download_material_{document.code}",
                )
            else:
                st.caption("Оригинал недоступен.")
