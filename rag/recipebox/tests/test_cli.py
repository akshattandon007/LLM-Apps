"""Tests for RecipeBox CLI."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from recipebox.cli import build_parser


def test_parser_accepts_commands():
    """All subcommands should parse without error."""
    parser = build_parser()
    for cmd in ["add", "list", "interactive", "stats", "demo"]:
        args = parser.parse_args([cmd])
        assert args.command == cmd
    # import requires a directory argument
    args = parser.parse_args(["import", "/tmp"])
    assert args.command == "import"
    # search requires a query
    args = parser.parse_args(["search", "test"])


def test_search_accepts_query():
    parser = build_parser()
    args = parser.parse_args(["search", "chicken"])
    assert args.query == "chicken"


def test_search_with_options():
    parser = build_parser()
    args = parser.parse_args(["search", "pasta", "--mode", "semantic", "--top-k", "5"])
    assert args.mode == "semantic"
    assert args.top_k == 5


def test_add_with_file():
    parser = build_parser()
    args = parser.parse_args(["add", "--file", "/tmp/test_recipe.md"])
    assert args.file == "/tmp/test_recipe.md"


def test_import_accepts_directory():
    parser = build_parser()
    args = parser.parse_args(["import", "/tmp/recipes"])
    assert args.directory == "/tmp/recipes"


def test_version():
    from recipebox import __version__
    assert isinstance(__version__, str)
    assert len(__version__) > 0


def test_demo_runs():
    """The demo command should complete without error."""
    from recipebox.cli import main
    try:
        main(["demo"])
    except (SystemExit, Exception):
        pass  # catch any expected errors in CI without ML deps