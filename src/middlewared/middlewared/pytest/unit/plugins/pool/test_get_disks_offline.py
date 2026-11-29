import errno
from inspect import unwrap
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from middlewared.plugins.pool_ import info
from middlewared.service import ValidationError


class ZpoolError(Exception):
    def __init__(self, code):
        self.code = code


def get_disks(monkeypatch, oid, names, outcomes):
    rows = [{'vol_name': name} for name in names]
    middleware = Mock()
    middleware.call_sync.return_value = rows
    service = SimpleNamespace(middleware=middleware)
    scan = Mock(side_effect=outcomes)
    monkeypatch.setattr(info, 'ZFSException', ZpoolError)
    monkeypatch.setattr(info, 'get_zpool_disks_impl', scan)
    tls = SimpleNamespace(lzh=object())
    try:
        return unwrap(info.PoolService.get_disks)(service, tls, oid)
    finally:
        filters = [] if oid is None else [['id', '=', oid]]
        middleware.call_sync.assert_called_once_with('datastore.query', 'storage.volume', filters)


def test_aggregate_skips_missing_pool_and_continues(monkeypatch):
    missing = ZpoolError(info.ZFSError.EZFS_NOENT)
    assert get_disks(monkeypatch, None, ['first', 'offline', 'last'], [['sda'], missing, ['sdb']]) == ['sda', 'sdb']


def test_explicit_offline_pool_is_still_an_error(monkeypatch):
    with pytest.raises(ValidationError) as exc:
        get_disks(monkeypatch, 4, ['offline'], [ZpoolError(info.ZFSError.EZFS_NOENT)])
    assert exc.value.errno == errno.ENOENT


@pytest.mark.parametrize('oid', [0, 4])
def test_explicit_unknown_pool_is_still_an_error(monkeypatch, oid):
    with pytest.raises(ValidationError) as exc:
        get_disks(monkeypatch, oid, [], [])
    assert exc.value.errno == errno.ENOENT


def test_aggregate_propagates_other_libzfs_errors(monkeypatch):
    failed = ZpoolError(object())
    with pytest.raises(ZpoolError) as exc:
        get_disks(monkeypatch, None, ['imported', 'failed'], [['sda'], failed])
    assert exc.value is failed
