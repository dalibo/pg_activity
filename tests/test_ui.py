from unittest.mock import MagicMock

from blessed.keyboard import Keystroke

from pgactivity import cli, types, ui


def test_max_iops_persists_across_refreshes(monkeypatch):
    """max_iops in SystemInfo should keep the session maximum across refreshes."""
    parser = cli.get_parser()
    options = parser.parse_args([])

    data = MagicMock()
    data.pg_is_local.return_value = True
    data.pg_is_local_access.return_value = True
    data.filters = types.Filters()
    data.pg_get_server_information.return_value.max_dbname_length = 8
    data.pg_get_activities.return_value = []
    data.pg_version = "PostgreSQL 16.0"

    io_samples = iter(
        [
            ([], types.IOCounter(900, 0), types.IOCounter(0, 0)),
            ([], types.IOCounter(100, 0), types.IOCounter(0, 0)),
            ([], types.IOCounter(5, 0), types.IOCounter(0, 0)),
        ]
    )
    monkeypatch.setattr(ui.activities, "ps_complete", lambda *a, **kw: next(io_samples))
    monkeypatch.setattr(
        ui.activities,
        "mem_swap_load",
        lambda: (
            types.MemoryInfo.default(),
            types.SwapInfo.default(),
            types.LoadAverage.default(),
        ),
    )

    term = MagicMock()
    term.clear = term.home = ""
    term.inkey.side_effect = [None, None, Keystroke("q")]

    seen_max_iops: list[int] = []

    def screen(term, state, **kwargs):
        _, system_info = kwargs["activity_stats"]
        seen_max_iops.append(system_info.max_iops)

    monkeypatch.setattr(ui.views, "screen", screen)

    host = types.Host("localhost", "postgres", "localhost", 5432, "postgres")
    ui.main(term, None, data, host, options)

    assert seen_max_iops == [900, 900, 900]


def test_waiting_mode_resets_io_counters_and_keeps_max_iops(monkeypatch):
    """Switching to waiting mode should reset io_read/io_write while keeping max_iops."""
    parser = cli.get_parser()
    options = parser.parse_args([])

    data = MagicMock()
    data.pg_is_local.return_value = True
    data.pg_is_local_access.return_value = True
    data.filters = types.Filters()
    data.pg_get_server_information.return_value.max_dbname_length = 8
    data.pg_get_activities.return_value = []
    data.pg_get_waiting.return_value = []
    data.pg_version = "PostgreSQL 16.0"

    monkeypatch.setattr(
        ui.activities,
        "ps_complete",
        lambda *a, **kw: ([], types.IOCounter(900, 0), types.IOCounter(0, 0)),
    )
    monkeypatch.setattr(
        ui.activities,
        "mem_swap_load",
        lambda: (
            types.MemoryInfo.default(),
            types.SwapInfo.default(),
            types.LoadAverage.default(),
        ),
    )

    term = MagicMock()
    term.clear = term.home = ""
    term.inkey.side_effect = [Keystroke("2"), None, Keystroke("q")]

    seen: list[tuple[str, int, int]] = []

    def screen(term, state, **kwargs):
        _, system_info = kwargs["activity_stats"]
        seen.append(
            (state.query_mode.value, system_info.io_read.count, system_info.max_iops)
        )

    monkeypatch.setattr(ui.views, "screen", screen)

    host = types.Host("localhost", "postgres", "localhost", 5432, "postgres")
    ui.main(term, None, data, host, options)

    assert seen[-1] == ("waiting queries", 0, 900)
