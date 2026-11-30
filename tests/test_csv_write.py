import csv

import pytest

from pgactivity import utils


@pytest.mark.parametrize(
    "key,column",
    [
        ("database", "database"),
        ("application_name", "appname"),
        ("user", "user"),
        ("query", "query"),
    ],
)
def test_csv_write_escapes_double_quotes(tmp_path, key, column):
    value = 'SELECT * FROM "Users";'
    path = tmp_path / "activities.csv"
    with path.open("w") as f:
        utils.csv_write(f, [{"pid": 1, key: value}])
    with path.open(newline="") as f:
        header, row = csv.reader(f, delimiter=";")
    assert len(row) == len(header)
    assert row[header.index(column)] == value
