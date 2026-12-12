from __future__ import annotations

from pathlib import Path

import pytest

from pgactivity import cli, pg, types


def test_parser() -> None:
    parser = cli.get_parser()
    ns = parser.parse_args(
        ["--no-db-size", "-w", "-p", "5433", "--no-pid", "--no-app-name"]
    )
    assert vars(ns) == {
        "profile": None,
        "blocksize": 4096,
        "rds": False,
        "output": None,
        "dbsize": False,
        "tempfiles": None,
        "walreceiver": None,
        "wrap_query": True,
        "strip_comments": False,
        "durationmode": "1",
        "minduration": 0,
        "filters": [],
        "debug_file": None,
        "help": False,
        "connection_string": "",
        "host": None,
        "port": "5433",
        "username": None,
        "dbname": None,
        "pid": False,
        "queryid": False,
        "database": None,
        "user": None,
        "client": None,
        "cpu": None,
        "mem": None,
        "read": None,
        "write": None,
        "time": None,
        "wait": None,
        "xmin": None,
        "appname": False,
        "header_show_instance": None,
        "header_show_system": None,
        "header_show_workers": None,
        "hide_queries_in_logs": False,
        "refresh": 2,
    }


def test_parser_flag_on() -> None:
    parser = cli.get_parser()
    ns = parser.parse_args(["--pid", "--query-id", "--no-app-name"])
    assert ns.pid is True
    assert ns.queryid is True
    assert ns.appname is False
    assert ns.wait is None


def test_parser_strip_comments() -> None:
    parser = cli.get_parser()
    ns = parser.parse_args(["--strip-comments"])
    assert ns.strip_comments is True


@pytest.mark.parametrize("option", ["--output", "--debug-file"])
def test_file_option_rejects_a_missing_directory(
    option: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """These paths are opened while the interface runs; reject them before starting."""
    parser = cli.get_parser()
    path = tmp_path / "missing" / "file.csv"
    with pytest.raises(SystemExit) as excinfo:
        parser.parse_args([option, str(path)])
    assert excinfo.value.code == 2
    assert (
        f"cannot write '{path}': No such file or directory" in capsys.readouterr().err
    )


@pytest.mark.parametrize("option", ["--output", "--debug-file"])
def test_file_option_rejects_a_directory(
    option: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    parser = cli.get_parser()
    with pytest.raises(SystemExit) as excinfo:
        parser.parse_args([option, str(tmp_path)])
    assert excinfo.value.code == 2
    assert f"cannot write '{tmp_path}': Is a directory" in capsys.readouterr().err


def test_filters_validate_accepts_a_valid_expression(postgresql) -> None:
    with pg.connect(postgresql.info.dsn) as conn:
        types.Filters(dbname="^template[01]$").validate(conn)


def test_filters_validate_rejects_an_invalid_expression(postgresql) -> None:
    """The expression is compiled by the server, the dialect the queries use."""
    with pg.connect(postgresql.info.dsn) as conn:
        with pytest.raises(types.InvalidFilterExpression) as excinfo:
            types.Filters(dbname="[").validate(conn)
    assert "for filter 'dbname'" in str(excinfo.value)
    assert "brackets [] not balanced" in str(excinfo.value)
