import pytest

from pgactivity.types import Filters, LockType, locktype


def test_filters_from_options():
    f = Filters.from_options(["dbname:postgres"])
    assert f == Filters(dbname="postgres")


@pytest.mark.parametrize(
    "name",
    [
        "relation",
        "extend",
        "frozenid",
        "page",
        "tuple",
        "transactionid",
        "virtualxid",
        "spectoken",
        "object",
        "userlock",
        "advisory",
        "applytransaction",
    ],
)
def test_locktype(name):
    lt = locktype(name)
    assert isinstance(lt, LockType)
    assert str(lt) == name


def test_locktype_invalid():
    with pytest.raises(ValueError, match="invalid lock type"):
        locktype("unknown")
