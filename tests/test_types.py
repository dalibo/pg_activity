from io import StringIO

import pytest

from pgactivity.config import Configuration
from pgactivity.types import UI, Filters


def test_filters_from_options():
    f = Filters.from_options(["dbname:postgres"])
    assert f == Filters(dbname="postgres")


@pytest.mark.parametrize(
    "width, expected",
    [
        (3, "ana"),
        (9, "ana...ion"),
        (10, "anal...ion"),
        (20, "analytics_production"),
    ],
)
def test_database_column_width(width: int, expected: str) -> None:
    config = Configuration.parse(StringIO(f"[database]\nwidth = {width}"), "test.conf")
    column = UI.make(config=config).column("database")
    assert column.render("analytics_production") == expected
