from inspect import unwrap
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from middlewared.plugins.pool_.export import PoolService


async def drive_export(status, destroy, topology, calls):
    pool = {'name': 'tank', 'path': '/mnt/tank', 'status': status, 'topology': topology}
    job = SimpleNamespace(error=None, wait=AsyncMock())

    async def call(method, *args):
        calls.append((method, args))
        if method == 'pool.get_instance':
            return pool
        if method == 'pool.query':
            return 2
        if method == 'pool.flatten_topology':
            if isinstance(topology, Exception):
                raise topology
            return topology
        if method in ('disk.wipe', 'disk.sync_all', 'service.control'):
            return job
        return []

    mw = Mock(call=AsyncMock(side_effect=call), call_hook=AsyncMock(), run_in_thread=AsyncMock(return_value=False))
    service = SimpleNamespace(
        middleware=mw,
        s=Mock(),
        call2=AsyncMock(),
        context=Mock(),
        logger=Mock(),
        cleanup_after_export=Mock(),
        _destroy_pool_attachments=AsyncMock(),
    )
    await unwrap(PoolService.export)(service, Mock(), Mock(), 9, {'cascade': True, 'destroy': destroy})


@pytest.mark.asyncio
async def test_destroy_wipes_only_resolved_member_disks_once():
    calls = []
    topology = [
        {'type': 'DISK', 'disk': 'sda'}, {'type': 'DISK', 'disk': 'sdb'}, {'type': 'DISK', 'disk': 'sdb'},
        {'type': 'DISK', 'path': '/dev/sdc', 'guid': '500', 'unavail_disk': {'name': 'sde'}},
        {'type': 'DISK', 'disk': None},
        {'type': 'MIRROR', 'disk': 'sdd'},
    ]
    await drive_export('DEGRADED', True, topology, calls)
    methods = [name for name, _ in calls]
    assert methods.index('pool.flatten_topology') < methods.index('zfs.pool.delete')
    assert sorted(args for name, args in calls if name == 'disk.wipe') == [
        ('sda', 'QUICK', False), ('sdb', 'QUICK', False)
    ]
    assert methods.index('zfs.pool.delete') < methods.index('disk.wipe') < methods.index('datastore.delete')


@pytest.mark.asyncio
async def test_topology_error_stops_before_pool_destruction():
    calls = []
    with pytest.raises(RuntimeError, match='unable to read topology'):
        await drive_export('DEGRADED', True, RuntimeError('unable to read topology'), calls)
    assert not {name for name, _ in calls}.intersection({'zfs.pool.delete', 'disk.wipe', 'datastore.delete'})


@pytest.mark.asyncio
@pytest.mark.parametrize('status,destroy', [('OFFLINE', True), ('OFFLINE', False), ('ONLINE', False)])
async def test_metadata_only_or_nondestructive_export_never_resolves_or_wipes_disks(status, destroy):
    calls = []
    await drive_export(status, destroy, None, calls)
    methods = {name for name, _ in calls}
    assert not methods.intersection({'pool.get_disks', 'pool.flatten_topology', 'zfs.pool.delete', 'disk.wipe'})
    assert ('zfs.pool.export' in methods) == (status == 'ONLINE')
    assert ('datastore.delete', ('storage.volume', 9)) in calls
