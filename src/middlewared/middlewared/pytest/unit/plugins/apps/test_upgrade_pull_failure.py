from unittest.mock import MagicMock

import pytest

from middlewared.plugins.apps.upgrade import AppService
from middlewared.service import CallError


PULL_ERROR = "Failed 'pull' action for 'custom-app' app"
SUCCESS_PROGRESS = (100, 'App successfully upgraded and redeployed')


def app_entry(**overrides):
    app = {
        'name': 'custom-app',
        'state': 'RUNNING',
        'upgrade_available': True,
        'custom_app': True,
        'metadata': {'name': 'custom-app'},
    }
    app.update(overrides)
    return app


def service_with_pull(pull_error=None):
    middleware = MagicMock()

    def call_sync(method, *args):
        if method == 'app.get_instance':
            return app_entry()
        if method == 'app.pull_images_internal' and pull_error:
            raise pull_error
        return None

    middleware.call_sync.side_effect = call_sync
    return AppService(middleware), middleware


def test_custom_app_upgrade_surfaces_pull_failure():
    service, middleware = service_with_pull(CallError(PULL_ERROR))
    job = MagicMock()

    with pytest.raises(CallError, match="Failed 'pull' action"):
        service.upgrade_impl(job, 'custom-app', {})

    assert SUCCESS_PROGRESS not in [call.args for call in job.set_progress.call_args_list]
    middleware.send_event.assert_called_once()


def test_custom_app_upgrade_returns_app_on_success():
    service, middleware = service_with_pull()
    job = MagicMock()

    assert service.upgrade_impl(job, 'custom-app', {}) == app_entry()
    job.set_progress.assert_called_with(*SUCCESS_PROGRESS)
    middleware.send_event.assert_called_once()
