from types import SimpleNamespace

import psutil

from pgactivity.activities import process_memory_bytes
from pgactivity.utils import naturalsize


def test_process_memory_uses_pss():
    proc = SimpleNamespace(
        memory_full_info=lambda: SimpleNamespace(pss=4096, rss=8192),
        memory_info=lambda: SimpleNamespace(rss=8192),
    )
    assert process_memory_bytes(proc) == 4096


def test_process_memory_falls_back_to_rss():
    proc = SimpleNamespace(
        memory_full_info=lambda: (_ for _ in ()).throw(psutil.AccessDenied(1)),
        memory_info=lambda: SimpleNamespace(rss=8192),
    )
    assert process_memory_bytes(proc) == 8192


def test_process_memory_without_pss():
    proc = SimpleNamespace(
        memory_full_info=lambda: SimpleNamespace(rss=2048),
        memory_info=lambda: SimpleNamespace(rss=2048),
    )
    assert process_memory_bytes(proc) == 2048


def test_naturalsize():
    assert naturalsize(0) == "0B"
    assert naturalsize(1536) == "1.5K"
    assert naturalsize(5 * 1024 * 1024) == "5.0M"


def test_memory_column_is_opt_in():
    from pgactivity.config import Flag

    flag = Flag.load(
        None,
        is_local=True,
        appname=None,
        client=None,
        cpu=None,
        database=None,
        mem=None,
        pid=None,
        queryid=None,
        read=None,
        time=None,
        user=None,
        wait=None,
        write=None,
        xmin=None,
    )
    assert Flag.MEM in flag
    assert Flag.MEMBYTES not in flag
    enabled = Flag.load(
        None,
        is_local=True,
        appname=None,
        client=None,
        cpu=None,
        database=None,
        mem=None,
        pid=None,
        queryid=None,
        read=None,
        time=None,
        user=None,
        wait=None,
        write=None,
        xmin=None,
        mem_bytes=True,
    )
    assert Flag.MEMBYTES in enabled
