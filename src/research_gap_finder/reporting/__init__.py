"""Markdown and JSON report renderers plus collaborative gap-validation templates."""

from .json_report import load_gap_report_json, save_cross_topic_json, save_gap_report_json, save_novelty_audit_json
from .markdown_report import render_cross_topic_markdown, render_gap_report_markdown, render_novelty_audit_markdown
from .templates import render_validation_notes_template

__all__ = [
    "load_gap_report_json",
    "render_cross_topic_markdown",
    "render_gap_report_markdown",
    "render_novelty_audit_markdown",
    "render_validation_notes_template",
    "save_cross_topic_json",
    "save_gap_report_json",
    "save_novelty_audit_json",
]
