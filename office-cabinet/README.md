# Рабочий кабинет · Северная линия

Локальное приложение на Streamlit. Данные хранятся только в сеансе браузера;
при первом открытии кабинет пуст. Перед выходом нужно скачать ZIP-архив.

## Запуск

Из папки `NC1vc3`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Приложение откроется по адресу `http://localhost:8501`.

Можно запускать через `run.bat`, если `.venv` уже создано.

## Публикация

Публикуйте только файлы приложения:

```text
app.py
requirements.txt
README.md
.gitignore
run.bat
.streamlit/config.toml
cabinet/__init__.py
cabinet/config.py
cabinet/state.py
cabinet/model.py
cabinet/importer.py
cabinet/archive.py
cabinet/filters.py
cabinet/ui.py
cabinet/pages/__init__.py
cabinet/pages/tasks.py
cabinet/pages/calendar_page.py
cabinet/pages/materials.py
cabinet/pages/overview.py
cabinet/pages/reports.py
cabinet/pages/backup.py
```

Не публикуйте `Рабочий_кабинет/`, `.venv/`, `__pycache__/`, `exports/`,
`backups/`, ZIP-архивы и `.streamlit/secrets.toml`. Эти пути перечислены в
`.gitignore`.

## Ограничения

- XLSX: четыре листа «Задачи», «Встречи», «Проекты», «Сотрудники».
- Материалы: DOCX/TXT, до 5 МБ на файл и до 20 МБ суммарно.
- Резервная копия: ZIP; восстановление проверяет структуру, коды, связи и
  размеры до замены данных.
