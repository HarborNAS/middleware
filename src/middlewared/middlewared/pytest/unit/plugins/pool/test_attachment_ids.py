from dataclasses import dataclass
from inspect import unwrap
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from middlewared.plugins.pool_.export import PoolService as ExportService
from middlewared.plugins.pool_.import_pool import PoolService as ImportService


@dataclass(frozen=True)
class TaskEntry:
    id: int


POOL = {'name': 'tank', 'path': '/mnt/tank'}
KEY = 'pool:tank:enable_on_import'


class StopBeforeStorage(Exception):
    pass


def setup_service(records):
    delegate = SimpleNamespace(
        name='test', title='Test', query=AsyncMock(return_value=records),
        disable=AsyncMock(), delete=AsyncMock(), toggle=AsyncMock(),
    )
    keys = SimpleNamespace(has_key='has', get='get', set='set', delete='delete')
    saved = {'test': [2, 3]}

    async def keyvalue(method, key, *args):
        assert key == KEY
        if method == 'has':
            return True
        if method == 'get':
            return saved.copy()
        if method == 'set':
            saved.update(args[0])
        elif method == 'delete':
            saved.clear()

    async def call(method, *args):
        if method == 'pool.get_instance':
            return POOL
        if method == 'pool.query':
            return 2 if args[-1].get('count') else POOL
        if method.startswith('pool.dataset.get_attachment_delegates_for_'):
            return [delegate]
        if method == 'pool.dataset.kill_processes':
            raise StopBeforeStorage
        return []

    service = SimpleNamespace(
        middleware=SimpleNamespace(call=AsyncMock(side_effect=call), run_in_thread=AsyncMock(return_value={})),
        s=SimpleNamespace(keyvalue=keys), call2=AsyncMock(side_effect=keyvalue),
        logger=Mock(),
        handle_unencrypted_datasets_on_import=AsyncMock(), reset_mountpoint_recursively=AsyncMock(),
        _post_import_actions=AsyncMock(),
    )
    return service, delegate, saved


@pytest.mark.asyncio
async def test_export_remembers_typed_and_dict_ids_before_disabling():
    records = [TaskEntry(1), {'id': 2}]
    service, delegate, saved = setup_service(records)
    with pytest.raises(StopBeforeStorage):
        await unwrap(ExportService.export)(service, Mock(), Mock(), 1, {'cascade': False})
    delegate.disable.assert_awaited_once_with(records)
    assert sorted(saved['test']) == [1, 2, 3]


@pytest.mark.asyncio
async def test_export_rejects_missing_id_before_disabling_any_in_batch():
    records = [{'id': 1}, {}]
    service, delegate, saved = setup_service(records)
    with pytest.raises(KeyError):
        await unwrap(ExportService.export)(service, Mock(), Mock(), 1, {'cascade': False})
    delegate.disable.assert_not_awaited()
    assert saved == {'test': [2, 3]}


@pytest.mark.asyncio
async def test_cascade_uses_delegate_delete_without_requiring_ids():
    records = [object()]
    service, delegate, saved = setup_service(records)
    with pytest.raises(StopBeforeStorage):
        await unwrap(ExportService.export)(service, Mock(), Mock(), 1, {'cascade': True})
    delegate.delete.assert_awaited_once_with(records)
    assert not saved


@pytest.mark.asyncio
async def test_import_reenables_only_saved_typed_and_dict_records():
    records = [TaskEntry(1), {'id': 2}, TaskEntry(3), {'id': 4}]
    service, delegate, saved = setup_service(records)
    await unwrap(ImportService.import_pool)(service, Mock(), {'guid': '1234', 'name': 'tank'})
    delegate.toggle.assert_awaited_once_with([records[1], records[2]], True)
    assert not saved
