import errno
import unittest
from unittest.mock import Mock, call

from middlewared.plugins.pool_.info import PoolService as PoolInfoService
from middlewared.plugins.pool_.pool import PoolService
from middlewared.service import ValidationError


def pool_row(oid=1, name='tank'):
    return {'id': oid, 'name': name, 'guid': str(oid), 'all_sed': False}


def normalized_pool(status):
    return {
        'status': status,
        'healthy': status == 'ONLINE',
        'warning': status == 'DEGRADED',
        'status_code': 'DEVICE_FAULTED' if status == 'DEGRADED' else None,
        'status_detail': 'One device is faulted' if status == 'DEGRADED' else None,
        'topology': None if status == 'OFFLINE' else {'data': []},
        'size': None if status == 'OFFLINE' else 1024,
    }


class PoolExtendTests(unittest.TestCase):
    def test_mixed_imported_and_offline_pool_query_keeps_all_rows(self):
        middleware = Mock()
        service = PoolService(middleware)
        rows = [pool_row(), pool_row(2, 'exported')]
        context = service.pool_extend_context(rows, {'is_upgraded': True})

        def call_sync(method, *args):
            if method == 'pool.pool_normalize_info':
                return normalized_pool('ONLINE' if args[0] == 'tank' else 'OFFLINE')
            if method == 'pool.is_upgraded':
                if args[0] == 2:
                    raise RuntimeError('pool is not imported')
                return True
            raise AssertionError(method)

        middleware.call_sync.side_effect = call_sync
        result = [service.pool_extend(row, context) for row in rows]

        self.assertEqual([row['name'] for row in result], ['tank', 'exported'])
        self.assertEqual(result[0]['status'], 'ONLINE')
        self.assertIs(result[0]['is_upgraded'], True)
        self.assertEqual(result[1]['status'], 'OFFLINE')
        self.assertIs(result[1]['is_upgraded'], False)
        self.assertIsNone(result[1]['topology'])

    def test_imported_pool_preserves_its_upgrade_result(self):
        for status in ['ONLINE', 'DEGRADED']:
            for is_upgraded in [True, False]:
                with self.subTest(status=status, is_upgraded=is_upgraded):
                    middleware = Mock()
                    service = PoolService(middleware)
                    context = service.pool_extend_context([], {'is_upgraded': True})
                    normalized = normalized_pool(status)
                    middleware.call_sync.side_effect = lambda method, *args: (
                        normalized.copy() if method == 'pool.pool_normalize_info' else is_upgraded
                    )

                    result = service.pool_extend(pool_row(), context)

                    self.assertEqual(result['status'], status)
                    self.assertIs(result['is_upgraded'], is_upgraded)
                    for field in ['healthy', 'warning', 'status_code', 'status_detail', 'size', 'topology']:
                        self.assertEqual(result[field], normalized[field])
                    self.assertEqual(middleware.call_sync.call_args_list, [
                        call('pool.is_upgraded', 1),
                        call('pool.pool_normalize_info', 'tank', context['sed_cache'], False),
                    ])

    def test_query_without_upgrade_extra_only_normalizes(self):
        for extra in [{}, {'is_upgraded': False}]:
            for status in ['ONLINE', 'OFFLINE']:
                with self.subTest(extra=extra, status=status):
                    middleware = Mock()
                    service = PoolService(middleware)
                    context = service.pool_extend_context([], extra)
                    middleware.call_sync.return_value = normalized_pool(status)

                    result = service.pool_extend(pool_row(), context)

                    self.assertEqual(result['status'], status)
                    middleware.call_sync.assert_called_once_with(
                        'pool.pool_normalize_info', 'tank', context['sed_cache'], False,
                    )

    def test_direct_is_upgraded_still_rejects_a_missing_pool(self):
        middleware = Mock()
        middleware.call_sync.return_value = []

        with self.assertRaises(ValidationError) as caught:
            PoolInfoService(middleware).is_upgraded(Mock(), 7)

        self.assertEqual(caught.exception.errno, errno.ENOENT)
        middleware.call_sync.assert_called_once_with('datastore.query', 'storage.volume', [['id', '=', 7]])


if __name__ == '__main__':
    unittest.main()
