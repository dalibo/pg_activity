from unittest.mock import MagicMock

import pytest
from blessed.keyboard import Keystroke

from pgactivity import cli, data, pg, types, ui


def _make_data(monkeypatch, exc: Exception) -> data.Data:
    monkeypatch.setattr(
        pg, "fetchone", MagicMock(side_effect=exc)
    )
    return data.Data(
        pg_conn=MagicMock(),
        pg_version="PostgreSQL 16.0",
        pg_num_version=160000,
        min_duration=0.0,
        filters=types.Filters(),
        dsn_parameters={},
        server_encoding="utf8",
        failed_queries=types.FailedQueriesInfo(),
    )


def test_pg_cancel_backend_insufficient_privilege(monkeypatch):
    d = _make_data(monkeypatch, pg.InsufficientPrivilege("permission denied"))
    assert d.pg_cancel_backend(42) is False


def test_pg_terminate_backend_insufficient_privilege(monkeypatch):
    d = _make_data(monkeypatch, pg.InsufficientPrivilege("permission denied"))
    assert d.pg_terminate_backend(42) is False


def _make_process(pid: int) -> types.RunningProcess:
    return types.RunningProcess(
        pid=pid,
        application_name="psql",
        database="postgres",
        user="alice",
        client="local",
        duration=1.0,
        wait=False,
        state="active",
        query="SELECT 1",
        is_parallel_worker=False,
        encoding="utf8",
        xmin=None,
        query_leader_pid=None,
    )


@pytest.mark.parametrize(
    ("key", "method", "expected_msg"),
    [
        ("C", "pg_cancel_backend", "Could not cancel process 42"),
        ("K", "pg_terminate_backend", "Could not terminate process 42"),
    ],
)
def test_ui_reports_failed_backend_action(monkeypatch, key, method, expected_msg):
    mock_data = MagicMock()
    mock_data.pg_is_local.return_value = False
    mock_data.filters = types.Filters()
    mock_data.pg_version = "PostgreSQL 16.0"
    mock_data.pg_get_server_information.return_value.max_dbname_length = 8
    mock_data.pg_get_activities.return_value = [_make_process(42)]
    getattr(mock_data, method).return_value = False

    term = MagicMock()
    term.height = 40
    term.width = 120
    term.yellow.side_effect = lambda s: s
    term.red.side_effect = lambda s: s
    term.inkey.side_effect = [
        Keystroke("j"),
        Keystroke(key),
        Keystroke("y"),
        Keystroke("q"),
    ]

    messages: list[str | None] = []

    def screen(term, state, **kwargs):
        messages.append(kwargs.get("message"))

    monkeypatch.setattr(ui.views, "screen", screen)
    monkeypatch.setattr(ui.widgets, "boxed", lambda *a, **kw: "")

    options = cli.get_parser().parse_args([])
    host = types.Host("localhost", "bob", "localhost", 5432, "postgres")
    ui.main(term, None, mock_data, host, options)

    assert expected_msg in messages


def test_ui_reports_partial_backend_action(monkeypatch):
    mock_data = MagicMock()
    mock_data.pg_is_local.return_value = False
    mock_data.filters = types.Filters()
    mock_data.pg_version = "PostgreSQL 16.0"
    mock_data.pg_get_server_information.return_value.max_dbname_length = 8
    mock_data.pg_get_activities.return_value = [_make_process(42), _make_process(43)]
    mock_data.pg_cancel_backend.side_effect = [True, False]

    term = MagicMock()
    term.height = 40
    term.width = 120
    term.yellow.side_effect = lambda s: s
    term.inkey.side_effect = [
        Keystroke("j"),
        Keystroke(" "),
        Keystroke("j"),
        Keystroke(" "),
        Keystroke("C"),
        Keystroke("y"),
        Keystroke("q"),
    ]

    messages: list[str | None] = []

    def screen(term, state, **kwargs):
        messages.append(kwargs.get("message"))

    monkeypatch.setattr(ui.views, "screen", screen)
    monkeypatch.setattr(ui.widgets, "boxed", lambda *a, **kw: "")

    options = cli.get_parser().parse_args([])
    host = types.Host("localhost", "bob", "localhost", 5432, "postgres")
    ui.main(term, None, mock_data, host, options)

    assert "Process 42 cancelled; could not cancel process 43" in messages
