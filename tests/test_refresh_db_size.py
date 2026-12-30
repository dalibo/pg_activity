from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from blessed.keyboard import Keystroke

from pgactivity import cli, data, types, ui


@pytest.mark.parametrize("args", [[], ["--no-db-size"]])
def test_force_refresh_db_size(postgresql, monkeypatch, args):
    """Key 'D' computes the size of databases once, when --db-size is not set."""
    get_server_information = data.Data.pg_get_server_information
    skipped, displayed = [], []

    def spy(self, *, skip_db_size, **kwargs):
        skipped.append(skip_db_size)
        return get_server_information(self, skip_db_size=skip_db_size, **kwargs)

    def screen(*args, server_information, **kwargs):
        displayed.append(server_information)

    monkeypatch.setattr(data.Data, "pg_get_server_information", spy)
    monkeypatch.setattr(ui.views, "screen", screen)

    term = MagicMock(height=40, width=120)
    term.inkey.side_effect = ["", Keystroke("D"), "", Keystroke("D"), Keystroke("q")]

    info = postgresql.info
    dataobj = data.Data.pg_connect(
        host=info.host, port=info.port, user=info.user, database=info.dbname
    )
    options = cli.get_parser().parse_args(args)
    host = types.Host("test", info.user, info.host, info.port, info.dbname)
    try:
        ui.main(term, None, dataobj, host, options)
    finally:
        dataobj.pg_conn.close()

    assert [s.total_size > 0 for s in displayed] == [False, False, True, True, True]
    assert [s.size_evolution for s in displayed] == [0, 0, 0, 0, 0]
    # The first query is done before entering the main loop.
    assert skipped == [True, True, True, False, True, False]
