"""Визуальные компоненты и общая оболочка приложения."""

from __future__ import annotations

import html
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from itertools import combinations
from typing import Any, Iterable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import streamlit as st

from .config import (
    COMPANY_NAME,
    COMPANY_SUBTITLE,
    NAV_ITEMS,
    PAGE_META,
)
from .model import Meeting, Task, Workspace
from .state import current_page, navigate, pop_flash

MONTHS_NOM = (
    "Январь",
    "Февраль",
    "Март",
    "Апрель",
    "Май",
    "Июнь",
    "Июль",
    "Август",
    "Сентябрь",
    "Октябрь",
    "Ноябрь",
    "Декабрь",
)
MONTHS_GEN = (
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)
WEEKDAYS = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")

ICONS: dict[str, str] = {
    "clipboard": (
        '<path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/>'
        '<rect x="9" y="3" width="6" height="4" rx="1"/>'
        '<path d="M9 12l2 2 4-4"/>'
    ),
    "calendar": (
        '<rect x="3" y="5" width="18" height="16" rx="2"/>'
        '<path d="M16 3v4M8 3v4M3 11h18"/>'
        '<path d="M8 15h.01M12 15h.01M16 15h.01M8 18h.01M12 18h.01"/>'
    ),
    "folder": (
        '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z"/>'
        '<path d="M3 9h18"/>'
    ),
    "chart": (
        '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>'
    ),
    "archive": (
        '<rect x="3" y="4" width="18" height="5" rx="1"/>'
        '<path d="M5 9v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9M10 13h4"/>'
    ),
    "settings": (
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2.83 2.83-.06-.06A1.7 1.7 0 0 0 15 19.4a1.7 1.7 0 0 0-1 .6 1.7 1.7 0 0 0-.4 1.1V21h-4v-.09A1.7 1.7 0 0 0 8.6 19.4a1.7 1.7 0 0 0-1.88.34l-.06.06-2.83-2.83.06-.06A1.7 1.7 0 0 0 4.6 15a1.7 1.7 0 0 0-.6-1 1.7 1.7 0 0 0-1.1-.4H3v-4h.09A1.7 1.7 0 0 0 4.6 8.6a1.7 1.7 0 0 0-.34-1.88l-.06-.06 2.83-2.83.06.06A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-.6 1.7 1.7 0 0 0 .4-1.1V3h4v.09A1.7 1.7 0 0 0 15.4 4.6a1.7 1.7 0 0 0 1.88-.34l.06-.06 2.83 2.83-.06.06A1.7 1.7 0 0 0 19.4 9c.12.4.34.75.65 1 .3.25.68.4 1.08.4H21v4h-.09a1.7 1.7 0 0 0-1.51.6Z"/>'
    ),
    "layers": (
        '<path d="m12 3 9 5-9 5-9-5 9-5Z"/>'
        '<path d="m3 12 9 5 9-5M3 16l9 5 9-5"/>'
    ),
    "inbox": (
        '<path d="M4 4h16l2 11a2 2 0 0 1-2 2h-4l-1.5 2h-5L8 17H4a2 2 0 0 1-2-2L4 4Z"/>'
        '<path d="M2 12h6l2 2h4l2-2h6"/>'
    ),
    "file": (
        '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9l-6-6Z"/>'
        '<path d="M14 3v6h6M8 13h8M8 17h5"/>'
    ),
    "link": (
        '<path d="M10 13a5 5 0 0 0 7.07 0l2-2a5 5 0 0 0-7.07-7.07l-1.1 1.1"/>'
        '<path d="M14 11a5 5 0 0 0-7.07 0l-2 2a5 5 0 0 0 7.07 7.07l1.1-1.1"/>'
    ),
    "check": (
        '<path d="M20 6 9 17l-5-5"/>'
    ),
    "alert": (
        '<path d="M10.3 3.8 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.8a2 2 0 0 0-3.4 0Z"/>'
        '<path d="M12 9v4M12 17h.01"/>'
    ),
    "clock": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M12 7v5l3 2"/>'
    ),
    "refresh": (
        '<path d="M20 11a8 8 0 0 0-14.9-4M4 4v5h5M4 13a8 8 0 0 0 14.9 4M20 20v-5h-5"/>'
    ),
    "download": (
        '<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>'
    ),
    "upload": (
        '<path d="M12 16V4M7 9l5-5 5 5M4 21h16"/>'
    ),
    "info": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M12 11v5M12 8h.01"/>'
    ),
    "table": (
        '<rect x="3" y="4" width="18" height="16" rx="2"/>'
        '<path d="M3 10h18M9 10v10M15 10v10"/>'
    ),
    "users": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/>'
        '<path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>'
    ),
    "target": (
        '<circle cx="12" cy="12" r="9"/>'
        '<circle cx="12" cy="12" r="5"/>'
        '<circle cx="12" cy="12" r="1"/>'
    ),
    "database": (
        '<ellipse cx="12" cy="5" rx="8" ry="3"/>'
        '<path d="M4 5v6c0 1.66 3.58 3 8 3s8-1.34 8-3V5M4 11v6c0 1.66 3.58 3 8 3s8-1.34 8-3v-6"/>'
    ),
}


def icon(name: str, size: int | None = None) -> str:
    body = ICONS.get(name, ICONS["info"])
    style = f' style="width:{size}px;height:{size}px"' if size else ""
    return (
        f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true"{style}>{body}</svg>'
    )


def inject_styles() -> None:
    st.markdown(
        """
<style>
:root {
  --bg: #F5F6FA;
  --surface: #FFFFFF;
  --text: #263043;
  --muted: #758093;
  --accent: #72539C;
  --accent-soft: #EDE8FA;
  --accent-dark: #4E3377;
  --line: #E7E9F1;
  --warm: #FFF5E8;
  --warm-text: #8A5515;
  --ok-bg: #EAF5EC;
  --ok-text: #2F6B3C;
}

html, body, [class*="css"] {
  font-family: Arial, "Segoe UI", system-ui, sans-serif;
}
[data-testid="stAppViewContainer"] {
  background: var(--bg);
  color: var(--text);
}
[data-testid="stMainBlockContainer"] {
  padding: 1.35rem 2rem 3rem;
  max-width: 1440px;
}
[data-testid="stHeader"] {
  background: transparent;
}
[data-testid="stAppDeployButton"],
[data-testid="stMainMenu"],
[data-testid="stMainMenuButton"],
[data-testid="stToolbarActions"],
#MainMenu,
footer {
  display: none;
}
[data-testid="stSidebar"] {
  background: #FFFFFF;
  border-right: 1px solid var(--line);
}
[data-testid="stExpandSidebarButton"] {
  background: #FFFFFF;
  border: 1px solid var(--line);
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(38, 48, 67, 0.08);
}
[data-testid="stSidebar"] > div:first-child {
  background: #FFFFFF;
}
[data-testid="stSidebarContent"] {
  padding: 1.35rem 1rem 1.4rem;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
  margin: 0;
}

/* Sidebar navigation */
.sidebar-brand {
  padding: 0.15rem 0.55rem 1.15rem;
}
.brand-name {
  font-size: 22px;
  font-weight: 700;
  color: #1F2937;
  letter-spacing: -0.01em;
  line-height: 1.2;
}
.brand-sub {
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--muted);
  margin-top: 8px;
}
.nav-caption {
  font-size: 10.5px;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: #98A0AF;
  font-weight: 700;
  padding: 0 0.65rem 0.45rem;
}
[data-testid="stSidebar"] div.stButton > button {
  width: 100%;
  justify-content: flex-start;
  text-align: left;
  border: 0;
  border-radius: 10px;
  background: transparent;
  color: #3E4658;
  font-size: 15px;
  font-weight: 400;
  min-height: 43px;
  padding: 0.62rem 0.85rem;
  box-shadow: none;
}
[data-testid="stSidebar"] div.stButton > button > div,
[data-testid="stSidebar"] div.stButton > button > div > span {
  justify-content: flex-start;
  width: 100%;
}
[data-testid="stSidebar"] div.stButton > button p {
  font-size: 15px;
  font-weight: inherit;
  text-align: left;
}
[data-testid="stSidebar"] div.stButton > button:hover {
  background: #F6F3FB;
  color: #5E4188;
  border: 0;
}
[data-testid="stSidebar"] div.stButton > button[kind="primary"],
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
  background: var(--accent-soft);
  color: var(--accent-dark);
  font-weight: 600;
}
[data-testid="stSidebar"] div.stButton > button[kind="primary"]:hover,
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]:hover {
  background: #E5DDF6;
  color: var(--accent-dark);
}
.sidebar-divider {
  height: 1px;
  background: var(--line);
  margin: 0.75rem 0.55rem 0.75rem;
}
.sidebar-spacer {
  height: clamp(2rem, 18vh, 12rem);
}
.sidebar-footer {
  border-top: 1px solid var(--line);
  padding: 0.95rem 0.65rem 0.15rem;
}
.meta-label {
  font-size: 11px;
  color: #98A0AF;
  margin-top: 0.55rem;
}
.meta-value {
  font-size: 12.5px;
  color: #3E4658;
  line-height: 1.4;
  margin-top: 2px;
}

/* Main buttons */
div.stButton > button, div.stDownloadButton > button {
  border-radius: 10px;
  border: 1px solid #D9DCE7;
  background: #FFFFFF;
  color: var(--text);
  font-weight: 600;
  font-size: 14px;
  min-height: 42px;
  padding: 0.5rem 1rem;
  box-shadow: none;
  justify-content: center;
}
div.stButton > button:hover, div.stDownloadButton > button:hover {
  border-color: #B9A5DA;
  color: var(--accent);
  background: #FBFAFE;
}
div.stButton > button[kind="primary"],
div.stDownloadButton > button[kind="primary"],
button[data-testid="stBaseButton-primary"] {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}
div.stButton > button[kind="primary"]:hover,
div.stDownloadButton > button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover {
  background: #63448B;
  border-color: #63448B;
  color: #FFFFFF;
}
button[data-testid="stBaseButton-tertiary"] {
  border: 0;
  background: transparent;
  color: var(--accent);
  padding-left: 0;
  min-height: 32px;
}
button[data-testid="stBaseButton-tertiary"]:hover {
  background: transparent;
  color: var(--accent-dark);
}

/* Forms and inputs */
[data-testid="stForm"] {
  background: transparent;
  border: 0;
  border-radius: 0;
  padding: 0;
  box-shadow: none;
}
[data-testid="stWidgetLabel"] p {
  font-size: 12.5px;
  color: var(--muted);
  font-weight: 600;
}
[data-baseweb="input"] > div,
[data-baseweb="select"] > div,
[data-baseweb="textarea"] > div {
  border-radius: 9px;
}
[data-testid="stCaptionContainer"] p {
  font-size: 12px;
  color: var(--muted);
}

/* Page header */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 24px;
  padding: 0.15rem 0 1.15rem;
}
.eyebrow {
  font-size: 11.5px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 700;
  margin-bottom: 0.35rem;
}
.page-header .page-title {
  font-size: 30px;
  line-height: 1.16;
  font-weight: 700;
  color: #1F2937;
  margin: 0 0 0.35rem;
  padding: 0;
  letter-spacing: -0.015em;
}
.page-subtitle {
  font-size: 15px;
  color: var(--muted);
  line-height: 1.45;
}
[data-testid="stMarkdownContainer"] h1 a,
[data-testid="stMarkdownContainer"] h2 a,
[data-testid="stMarkdownContainer"] h3 a {
  display: none;
}
[data-testid="stMarkdownContainer"] h3 {
  font-size: 18px;
  line-height: 1.3;
  font-weight: 700;
  color: var(--text);
  margin: 0 0 8px;
  padding: 0;
}
.profile {
  display: flex;
  align-items: center;
  gap: 11px;
  padding-top: 4px;
  min-width: 215px;
  justify-content: flex-end;
}
.avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--accent-soft);
  color: #5E4188;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13.5px;
  font-weight: 700;
  flex: 0 0 auto;
}
.profile-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  line-height: 1.3;
}
.profile-role {
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.35;
}

/* Context bar */
.filter-bar {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr)) auto;
  gap: 14px;
  align-items: end;
  background: var(--surface);
  border: 1px solid #E9EBF3;
  border-radius: 16px;
  padding: 15px 18px;
  box-shadow: 0 1px 2px rgba(38, 48, 67, 0.03);
  margin-bottom: 17px;
}
.filter-field { min-width: 0; }
.filter-label {
  font-size: 12px;
  color: var(--muted);
  margin-bottom: 6px;
}
.filter-value {
  font-size: 14px;
  color: var(--text);
  border: 1px solid #DFE2EC;
  border-radius: 10px;
  padding: 9px 11px;
  background: #FFFFFF;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.filter-state {
  font-size: 12px;
  font-weight: 600;
  color: #5E4188;
  background: var(--accent-soft);
  border-radius: 999px;
  padding: 8px 12px;
  white-space: nowrap;
  align-self: center;
}

/* Metric cards */
.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 17px;
}
.metric-card {
  background: var(--surface);
  border: 1px solid #E9EBF3;
  border-radius: 16px;
  padding: 18px 15px 16px;
  text-align: center;
  box-shadow: 0 1px 2px rgba(38, 48, 67, 0.03);
  min-height: 116px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
.metric-label {
  font-size: 12.5px;
  color: var(--muted);
  margin-bottom: 7px;
  line-height: 1.35;
}
.metric-value {
  font-size: 34px;
  line-height: 1.08;
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.02em;
}
.metric-value.accent { color: var(--accent); }
.metric-value.warm { color: #B26A1B; }
.metric-note {
  font-size: 11.5px;
  color: #8A93A5;
  margin-top: 8px;
  line-height: 1.4;
}

/* Panels */
.panel {
  background: var(--surface);
  border: 1px solid #E9EBF3;
  border-radius: 16px;
  padding: 17px 19px;
  box-shadow: 0 1px 2px rgba(38, 48, 67, 0.03);
  height: 100%;
  margin-bottom: 16px;
}
.panel-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
  margin-bottom: 13px;
}
.panel-title {
  font-size: 17px;
  font-weight: 700;
  color: var(--text);
  margin: 0;
  line-height: 1.3;
}
.panel-note {
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 3px;
  line-height: 1.4;
}

/* Empty states */
.empty-state {
  text-align: center;
  padding: 32px 18px 28px;
  border: 1px dashed #E1E4EE;
  border-radius: 13px;
  background: #FCFCFE;
}
.empty-state.compact {
  padding: 21px 12px 18px;
  border: 0;
  background: transparent;
}
.empty-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: var(--accent-soft);
  color: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 11px;
}
.empty-icon svg { width: 23px; height: 23px; }
.empty-state.compact .empty-icon {
  width: 38px;
  height: 38px;
  margin-bottom: 9px;
}
.empty-state.compact .empty-icon svg { width: 19px; height: 19px; }
.empty-title {
  font-size: 15.5px;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 5px;
}
.empty-state.compact .empty-title { font-size: 14px; }
.empty-text {
  font-size: 13px;
  color: var(--muted);
  line-height: 1.55;
  max-width: 540px;
  margin: 0 auto;
}
.empty-state.compact .empty-text { font-size: 12.5px; }
.empty-hint {
  font-size: 11.5px;
  color: var(--accent-dark);
  margin-top: 11px;
  background: #F7F4FC;
  display: inline-block;
  padding: 5px 9px;
  border-radius: 7px;
}

/* Streamlit filter and metric rows */
.st-key-global_filters [data-testid="stHorizontalBlock"] {
  align-items: end;
}
.st-key-global_filters [data-testid="stWidgetLabel"] p {
  font-size: 12px;
  color: var(--muted);
}

/* Notices */
.notice-strip {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  background: var(--warm);
  border: 1px solid #F3E2C8;
  color: #6D4A17;
  border-radius: 12px;
  padding: 11px 13px;
  font-size: 12.5px;
  line-height: 1.5;
  margin-bottom: 15px;
}
.notice-strip.lavender {
  background: var(--accent-soft);
  border-color: #E0D7F2;
  color: #4E3377;
}
.notice-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #B26A1B;
  margin-top: 5px;
  flex: 0 0 auto;
}
.notice-strip.lavender .notice-dot { background: var(--accent); }

/* Project bars */
.project-bars { display: flex; flex-direction: column; gap: 12px; }
.project-row {
  display: grid;
  grid-template-columns: minmax(115px, 1.1fr) 2fr 34px;
  gap: 12px;
  align-items: center;
}
.project-name {
  font-size: 12.5px;
  color: #3E4658;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.project-track {
  height: 8px;
  border-radius: 999px;
  background: #F0EEF7;
  overflow: hidden;
}
.project-fill {
  height: 100%;
  border-radius: 999px;
  background: #8B6BB8;
}
.project-count {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text);
  text-align: right;
}

/* Meetings */
.meeting-list { display: flex; flex-direction: column; }
.meeting-row {
  display: grid;
  grid-template-columns: 70px 1fr;
  gap: 12px;
  padding: 11px 0;
  border-top: 1px solid #EEF0F5;
}
.meeting-row:first-child { border-top: 0; padding-top: 2px; }
.meeting-time {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--accent);
  line-height: 1.35;
}
.meeting-time span {
  display: block;
  color: var(--muted);
  font-weight: 400;
}
.meeting-title {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text);
  line-height: 1.35;
}
.meeting-meta {
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 3px;
  line-height: 1.4;
}
.conflict-note {
  margin-top: 13px;
  background: var(--warm);
  border: 1px solid #F3E2C8;
  color: #6D4A17;
  border-radius: 9px;
  padding: 9px 11px;
  font-size: 12px;
  line-height: 1.5;
}

/* Tables */
.table-wrap {
  overflow-x: auto;
  border: 1px solid #EEF0F5;
  border-radius: 11px;
}
table.cabinet-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
  min-width: 640px;
}
.cabinet-table th {
  text-align: left;
  font-size: 10.5px;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: #8A93A5;
  background: #FAFAFD;
  padding: 9px 11px;
  border-bottom: 1px solid #EEF0F5;
  white-space: nowrap;
  font-weight: 700;
}
.cabinet-table td {
  padding: 10px 11px;
  border-bottom: 1px solid #F1F2F7;
  color: #3E4658;
  vertical-align: top;
  line-height: 1.45;
}
.cabinet-table tr:last-child td { border-bottom: 0; }
.cabinet-table tbody tr:hover { background: #FCFBFE; }
.cabinet-table td.title-cell {
  min-width: 210px;
  color: var(--text);
  font-weight: 600;
}
.cabinet-table td.code-cell,
.cabinet-table .code-cell {
  white-space: nowrap;
  color: var(--accent);
  font-weight: 700;
}
.cabinet-table td.nowrap { white-space: nowrap; }
.cabinet-table.compact th { padding: 6px 9px; }
.cabinet-table.compact td { padding: 6px 9px; line-height: 1.35; }
.cabinet-table.compact td.title-cell { min-width: 180px; }

/* File uploader: localize built-in English labels */
[data-testid="stFileUploaderDropzone"] button p {
  font-size: 0;
}
[data-testid="stFileUploaderDropzone"] button p::after {
  content: "Выбрать файл";
  font-size: 14px;
}
[data-testid="stFileUploaderDropzoneInstructions"] span {
  font-size: 0;
}
[data-testid="stFileUploaderDropzoneInstructions"] span::after {
  content: "До 20 МБ";
  font-size: 12px;
}

/* Status pills */
.status-pill {
  display: inline-block;
  padding: 3px 8px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
}
.status-ok { background: var(--ok-bg); color: var(--ok-text); }
.status-lavender { background: var(--accent-soft); color: #5E4188; }
.status-warm { background: var(--warm); color: var(--warm-text); }
.status-neutral { background: #F2F3F7; color: #5B6475; }
.status-muted { background: #F4F5F7; color: #98A0AF; }
.status-danger { background: #FDECEC; color: #A33A3A; }

/* Calendar */
.calendar-card {
  background: var(--surface);
  border: 1px solid #E9EBF3;
  border-radius: 16px;
  padding: 17px 19px;
  box-shadow: 0 1px 2px rgba(38, 48, 67, 0.03);
}
.calendar-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 13px;
}
.calendar-month {
  font-size: 18px;
  font-weight: 700;
  color: var(--text);
}
.calendar-sub {
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 2px;
}
.calendar-grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
}
.cal-weekday {
  font-size: 10.5px;
  font-weight: 700;
  color: #8A93A5;
  text-align: center;
  padding: 5px 0;
  text-transform: uppercase;
}
.cal-day {
  min-height: 84px;
  border: 1px solid #EEF0F5;
  border-radius: 9px;
  padding: 6px 7px;
  background: #FFFFFF;
  overflow: hidden;
}
.cal-day.muted { background: #FAFAFC; }
.cal-day.today {
  border-color: #B9A5DA;
  background: #FBFAFE;
  box-shadow: inset 0 0 0 1px #B9A5DA;
}
.cal-day.weekend { background: #FCFCFE; }
.cal-day.muted.weekend { background: #F8F8FB; }
.cal-daynum {
  font-size: 11.5px;
  font-weight: 600;
  color: #3E4658;
  margin-bottom: 4px;
}
.cal-day.muted .cal-daynum { color: #B5BCC8; }
.cal-day.today .cal-daynum { color: var(--accent); font-weight: 700; }
.cal-event {
  display: block;
  font-size: 10px;
  line-height: 1.25;
  color: #5E4188;
  background: var(--accent-soft);
  border-radius: 4px;
  padding: 2px 4px;
  margin-top: 3px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.cal-event.warm { background: var(--warm); color: var(--warm-text); }
.cal-event.deadline {
  background: #FFF5E8;
  color: #6D4A17;
  border: 1px dashed #EFD6B4;
}
.cal-more { font-size: 9.5px; color: var(--muted); margin-top: 3px; }
.calendar-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  align-items: center;
  margin: 9px 2px 14px;
  font-size: 11px;
  color: var(--muted);
}
.calendar-legend > span { display: inline-flex; align-items: center; }
.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 2px;
  display: inline-block;
  margin-right: 5px;
  background: var(--accent-soft);
}
.legend-dot.deadline { background: #FFF5E8; border: 1px dashed #EFD6B4; }
.calendar-scroll { overflow-x: auto; }

/* Reports */
.report-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}
.report-card {
  background: var(--surface);
  border: 1px solid #E9EBF3;
  border-radius: 16px;
  padding: 18px;
  min-height: 185px;
  display: flex;
  flex-direction: column;
  gap: 9px;
  box-shadow: 0 1px 2px rgba(38, 48, 67, 0.03);
}
.report-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: #F4F1FA;
  color: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
}
.report-icon svg { width: 20px; height: 20px; }
.report-title { font-size: 15px; font-weight: 700; color: var(--text); }
.report-text {
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.5;
  flex: 1;
}
.report-status {
  font-size: 11px;
  font-weight: 600;
  color: var(--warm-text);
  background: var(--warm);
  border-radius: 6px;
  padding: 4px 8px;
  align-self: flex-start;
}

/* Backup */
.summary-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}
.summary-item {
  background: var(--surface);
  border: 1px solid #E9EBF3;
  border-radius: 14px;
  padding: 13px 10px;
  text-align: center;
}
.summary-value {
  font-size: 23px;
  font-weight: 700;
  color: var(--text);
  line-height: 1.2;
}
.summary-label {
  font-size: 11px;
  color: var(--muted);
  margin-top: 2px;
}
.rule-list {
  display: grid;
  gap: 10px;
  margin: 0;
  padding: 0;
  list-style: none;
  counter-reset: rule;
}
.rule-list li {
  position: relative;
  padding-left: 34px;
  font-size: 12.5px;
  color: #3E4658;
  line-height: 1.5;
}
.rule-list li::before {
  counter-increment: rule;
  content: counter(rule);
  position: absolute;
  left: 0;
  top: 0;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--accent-soft);
  color: #5E4188;
  font-size: 11px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.settings-note {
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.5;
  background: #FAFAFD;
  border: 1px solid #EEF0F5;
  border-radius: 11px;
  padding: 11px 13px;
  margin: 4px 0 8px;
}

/* Tags */
.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 12px;
  justify-content: center;
}
.tag {
  font-size: 11px;
  color: #5E4188;
  background: #F4F1FA;
  border: 1px solid #E6DEF4;
  padding: 4px 8px;
  border-radius: 999px;
}
.info-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-top: 15px;
}
.info-card {
  background: #FAFAFD;
  border: 1px solid #EEF0F5;
  border-radius: 11px;
  padding: 13px;
}
.info-card-title {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 3px;
}
.info-card-text {
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.45;
}

/* Archive banner */
.st-key-archive_banner {
  background: var(--accent-soft);
  border: 1px solid #E1D8F2;
  border-radius: 16px;
  padding: 15px 19px;
  margin-top: 18px;
}
.st-key-archive_banner .archive-title {
  font-size: 15px;
  font-weight: 700;
  color: #3F2A63;
  margin-bottom: 3px;
}
.st-key-archive_banner .archive-text {
  font-size: 12.5px;
  color: #5E4C7A;
  line-height: 1.45;
}
.st-key-archive_banner div.stButton > button,
.st-key-archive_banner div.stDownloadButton > button {
  background: #FFFFFF;
  border-color: #D8CCEE;
  color: #4E3377;
}
.st-key-archive_banner div.stDownloadButton > button {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}

/* Responsive */
@media (max-width: 1100px) {
  .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .filter-bar { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .filter-state { grid-column: span 2; justify-self: start; }
  .report-grid { grid-template-columns: 1fr; }
  .summary-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 900px) {
  .page-header { flex-direction: column; gap: 12px; }
  .profile { justify-content: flex-start; min-width: 0; }
}
@media (max-width: 760px) {
  [data-testid="stMainBlockContainer"] { padding: 3.6rem 1rem 2.5rem; }
  .page-header .page-title { font-size: 25px; }
  .st-key-global_filters [data-testid="stHorizontalBlock"],
  .st-key-overview_metrics [data-testid="stHorizontalBlock"] {
    flex-direction: column;
    gap: 0.55rem;
  }
  .st-key-global_filters [data-testid="stHorizontalBlock"] > div,
  .st-key-overview_metrics [data-testid="stHorizontalBlock"] > div {
    width: 100%;
  }
  .metric-grid { grid-template-columns: 1fr; }
  .filter-bar { grid-template-columns: 1fr; }
  .filter-state { grid-column: auto; }
  .summary-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .calendar-grid { min-width: 620px; }
  .cal-day { min-height: 70px; }
  .info-grid { grid-template-columns: 1fr; }
  .project-row { grid-template-columns: minmax(100px, 1.2fr) 1.5fr 30px; }
}
</style>
""",
        unsafe_allow_html=True,
    )


def render_sidebar(workspace: Workspace) -> str:
    page = current_page()
    timezone = workspace.settings.timezone
    with st.sidebar:
        st.markdown(
            f"""
<div class="sidebar-brand">
  <div class="brand-name">{html.escape(COMPANY_NAME)}</div>
  <div class="brand-sub">{html.escape(COMPANY_SUBTITLE)}<br>Рабочий кабинет</div>
</div>
""",
            unsafe_allow_html=True,
        )
        st.markdown('<div class="nav-caption">Разделы</div>', unsafe_allow_html=True)
        for key, label in NAV_ITEMS:
            st.button(
                label,
                key=f"nav_{key}",
                type="primary" if page == key else "secondary",
                width="stretch",
                on_click=navigate,
                args=(key,),
            )
        st.markdown('<div class="sidebar-spacer"></div>', unsafe_allow_html=True)
        session_label = "пустой сеанс" if workspace.is_empty else "данные в сеансе"
        st.markdown(
            f"""
<div class="sidebar-footer">
  <div class="meta-label">Часовой пояс</div>
  <div class="meta-value">{html.escape(timezone)}</div>
  <div class="meta-label">Текущее хранилище</div>
  <div class="meta-value">{html.escape(session_label)}</div>
  <div class="meta-label">Продолжение работы</div>
  <div class="meta-value">через резервный архив</div>
</div>
""",
            unsafe_allow_html=True,
        )
    return page


def render_page_header(workspace: Workspace, page: str) -> None:
    title, subtitle = PAGE_META.get(page, PAGE_META["overview"])
    name = workspace.settings.coordinator_name or "Координатор"
    role = workspace.settings.coordinator_role or "Координатор проектов"
    st.markdown(
        f"""
<div class="page-header">
  <div>
    <div class="eyebrow">Рабочий кабинет</div>
    <h1 class="page-title">{html.escape(title)}</h1>
    <div class="page-subtitle">{html.escape(subtitle)}</div>
  </div>
  <div class="profile">
    <div class="avatar">{html.escape(initials(name))}</div>
    <div>
      <div class="profile-name">{html.escape(name)}</div>
      <div class="profile-role">{html.escape(role)}</div>
    </div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


def render_flash() -> None:
    flash = pop_flash()
    if not flash:
        return
    kind = flash.get("kind", "info")
    text = flash.get("text", "")
    renderer = {
        "success": st.success,
        "warning": st.warning,
        "error": st.error,
        "info": st.info,
    }.get(kind, st.info)
    renderer(text)


def initials(name: str) -> str:
    parts = [part for part in name.split() if part]
    if not parts:
        return "КК"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def local_now(settings: Any) -> datetime:
    try:
        zone = ZoneInfo(settings.timezone)
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo("UTC")
    return datetime.now(zone)


def parse_date(value: str) -> date | None:
    text = (value or "").strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def format_date_short(value: date | str | None) -> str:
    if isinstance(value, str):
        value = parse_date(value)
    return value.strftime("%d.%m.%Y") if value else "—"


def format_date_ru(value: date | str | None, genitive: bool = False) -> str:
    if isinstance(value, str):
        value = parse_date(value)
    if not value:
        return "—"
    months = MONTHS_GEN if genitive else MONTHS_NOM
    month = months[value.month - 1]
    if genitive:
        return f"{value.day} {month} {value.year}"
    return f"{value.day} {month.lower()} {value.year}"


def format_period(day: date) -> str:
    last = (day.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    return f"01–{last.day} {MONTHS_GEN[day.month - 1]} {day.year}"


def plural_ru(number: int, one: str, few: str, many: str) -> str:
    number = abs(int(number))
    if number % 10 == 1 and number % 100 != 11:
        return one
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return few
    return many


def status_pill(status: str) -> str:
    mapping = {
        "Выполнена": "ok",
        "В работе": "lavender",
        "Ожидает": "warm",
        "Новая": "neutral",
        "Отменена": "muted",
        "Запланирована": "lavender",
        "Проведена": "ok",
        "Завершён": "ok",
        "На паузе": "warm",
        "Планирование": "neutral",
    }
    tone = mapping.get(status, "neutral")
    return f'<span class="status-pill status-{tone}">{html.escape(status or "—")}</span>'


def empty_state(
    icon_name: str,
    title: str,
    text: str,
    hint: str | None = None,
    compact: bool = False,
) -> str:
    hint_html = f'<div class="empty-hint">{html.escape(hint)}</div>' if hint else ""
    return f"""
<div class="empty-state{' compact' if compact else ''}">
  <div class="empty-icon">{icon(icon_name)}</div>
  <div class="empty-title">{html.escape(title)}</div>
  <div class="empty-text">{html.escape(text)}</div>
  {hint_html}
</div>
"""


def notice_strip(text: str, tone: str = "warm") -> str:
    return (
        f'<div class="notice-strip {tone}"><span class="notice-dot"></span>'
        f"<div>{text}</div></div>"
    )


def panel(title: str, body: str, note: str = "") -> str:
    note_html = f'<div class="panel-note">{html.escape(note)}</div>' if note else ""
    return (
        '<div class="panel">'
        '<div class="panel-head"><div>'
        f'<div class="panel-title">{html.escape(title)}</div>'
        f"{note_html}"
        "</div></div>"
        f"{body}"
        "</div>"
    )


def context_bar(workspace: Workspace, now: datetime) -> str:
    state_label = "Сеанс пуст" if workspace.is_empty else f"{len(workspace.projects)} проектов"
    return f"""
<div class="filter-bar">
  <div class="filter-field">
    <div class="filter-label">Проект</div>
    <div class="filter-value">Все проекты</div>
  </div>
  <div class="filter-field">
    <div class="filter-label">Сотрудник</div>
    <div class="filter-value">Все сотрудники</div>
  </div>
  <div class="filter-field">
    <div class="filter-label">Период по дате плана</div>
    <div class="filter-value">{format_period(now.date())}</div>
  </div>
  <div class="filter-field">
    <div class="filter-label">Дата проверки сроков</div>
    <div class="filter-value">{format_date_short(now.date())}</div>
  </div>
  <div class="filter-state">{html.escape(state_label)}</div>
</div>
"""


def metric_cards(items: list[dict[str, str]]) -> str:
    cards = []
    for item in items:
        tone = item.get("tone", "")
        cards.append(
            f"""
<div class="metric-card">
  <div class="metric-label">{html.escape(item.get("label", ""))}</div>
  <div class="metric-value {tone}">{html.escape(item.get("value", "0"))}</div>
  <div class="metric-note">{html.escape(item.get("note", ""))}</div>
</div>
"""
        )
    return f'<div class="metric-grid">{"".join(cards)}</div>'


def table(
    headers: list[str],
    rows: list[list[str]],
    classes: list[str] | None = None,
    compact: bool = False,
) -> str:
    classes = classes or []
    table_class = "cabinet-table compact" if compact else "cabinet-table"
    head = "".join(f"<th>{html.escape(header)}</th>" for header in headers)
    body_rows = []
    for row in rows:
        cells = []
        for index, cell in enumerate(row):
            cell_class = classes[index] if index < len(classes) else ""
            cells.append(f'<td class="{cell_class}">{cell}</td>')
        body_rows.append(f"<tr>{''.join(cells)}</tr>")
    return (
        f'<div class="table-wrap"><table class="{table_class}">'
        f"<thead><tr>{head}</tr></thead><tbody>{''.join(body_rows)}</tbody>"
        "</table></div>"
    )


def projects_panel(workspace: Workspace) -> str:
    counts = Counter(task.project_code for task in workspace.tasks)
    if not workspace.projects:
        body = empty_state(
            "layers",
            "Проектов пока нет",
            "Проекты появятся после загрузки рабочего плана или восстановления архива.",
            compact=True,
        )
    elif not workspace.tasks:
        body = empty_state(
            "clipboard",
            "Задач пока нет",
            "В сеансе есть проекты, но рабочий реестр задач ещё не загружен.",
            compact=True,
        )
    else:
        maximum = max(counts.values(), default=0) or 1
        rows = []
        for project in workspace.projects:
            count = counts.get(project.code, 0)
            width = max(3, round(count / maximum * 100)) if count else 0
            rows.append(
                f"""
<div class="project-row">
  <div class="project-name" title="{html.escape(project.name)}">{html.escape(project.name)}</div>
  <div class="project-track"><div class="project-fill" style="width:{width}%"></div></div>
  <div class="project-count">{count}</div>
</div>
"""
            )
        body = f'<div class="project-bars">{"".join(rows)}</div>'
    return panel(
        "Задачи по проектам",
        body,
        "Количество записей, включая отменённые задачи",
    )


def _meeting_conflicts(meetings: list[Meeting]) -> list[str]:
    conflicts: list[str] = []
    ordered = sorted(meetings, key=lambda item: (item.start_time, item.end_time))
    for first, second in combinations(ordered, 2):
        if first.start_time and first.end_time and second.start_time and second.end_time:
            if first.start_time < second.end_time and second.start_time < first.end_time:
                shared = set(first.participant_codes) & set(second.participant_codes)
                if shared:
                    names = ", ".join(sorted(shared))
                    conflicts.append(
                        f"Встречи {html.escape(first.code)} и {html.escape(second.code)} "
                        f"пересекаются. Общие участники: {html.escape(names)}."
                    )
    return conflicts


def meetings_panel(workspace: Workspace, now: datetime) -> str:
    today = now.date()
    today_meetings = [
        meeting
        for meeting in workspace.meetings
        if parse_date(meeting.date) == today and meeting.status != "Отменена"
    ]
    if not today_meetings:
        body = empty_state(
            "calendar",
            "На сегодня встреч нет",
            "Встречи появятся после загрузки плана или восстановления архива.",
            compact=True,
        )
    else:
        project_names = {project.code: project.name for project in workspace.projects}
        rows = []
        for meeting in sorted(today_meetings, key=lambda item: item.start_time):
            end = f"<span>до {html.escape(meeting.end_time)}</span>" if meeting.end_time else ""
            project = project_names.get(meeting.project_code, meeting.project_code)
            rows.append(
                f"""
<div class="meeting-row">
  <div class="meeting-time">{html.escape(meeting.start_time or "—")}{end}</div>
  <div>
    <div class="meeting-title">{html.escape(meeting.title)}</div>
    <div class="meeting-meta">{html.escape(project)} · {html.escape(meeting.place or "Место не указано")} · {html.escape(meeting.code)}</div>
  </div>
</div>
"""
            )
        body = f'<div class="meeting-list">{"".join(rows)}</div>'
        conflicts = _meeting_conflicts(today_meetings)
        if conflicts:
            body += f'<div class="conflict-note">{"<br>".join(conflicts)}</div>'
    coordinator = workspace.settings.coordinator_name.split()[0] if workspace.settings.coordinator_name else "координатора"
    return panel(
        f"Встречи координатора на {format_date_ru(today, genitive=True)}",
        body,
        f"Ближайшие встречи: {coordinator}",
    )


def is_task_overdue(task: Task, today: date) -> bool:
    if task.status in {"Выполнена", "Отменена"}:
        return False
    due = parse_date(task.due_date)
    return bool(due and due < today)


def attention_tasks(workspace: Workspace, today: date) -> list[Task]:
    horizon = today + timedelta(days=workspace.settings.deadline_warning_days)
    result = []
    for task in workspace.tasks:
        if task.status in {"Выполнена", "Отменена"}:
            continue
        due = parse_date(task.due_date)
        if task.status == "Ожидает" or (due and due <= horizon):
            result.append(task)
    return sorted(
        result,
        key=lambda task: (
            parse_date(task.due_date) or date.max,
            task.code,
        ),
    )


def attention_panel(workspace: Workspace, now: datetime) -> str:
    tasks = attention_tasks(workspace, now.date())
    if not tasks:
        body = empty_state(
            "check",
            "Нет задач, требующих внимания",
            "Просроченных, ожидающих и близких к сроку задач в текущем сеансе нет.",
            compact=True,
        )
    else:
        project_names = {project.code: project.name for project in workspace.projects}
        rows = []
        for task in tasks[:5]:
            rows.append(
                [
                    f'<span class="code-cell">{html.escape(task.code)}</span>',
                    f'<div class="title-cell">{html.escape(task.title)}</div>'
                    f'<div style="font-size:11px;color:#758093;font-weight:400">{html.escape(project_names.get(task.project_code, task.project_code))}</div>',
                    f'<span class="nowrap">{format_date_short(task.due_date)}</span>',
                    status_pill(task.status),
                ]
            )
        body = table(
            ["Код задачи", "Название задачи и проект", "Срок", "Статус"],
            rows,
            compact=workspace.settings.compact_tables,
        )
    return panel("Задачи, требующие внимания", body)

