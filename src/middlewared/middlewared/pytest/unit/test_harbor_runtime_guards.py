import socket
from types import SimpleNamespace

import pytest

from middlewared.main import Middleware


def _origin(**kwargs):
    defaults = {
        'family': socket.AF_INET,
        'loc_addr': '127.0.0.1',
        'loc_port': 6000,
        'rem_addr': '127.0.0.1',
        'rem_port': 45678,
        'ssl': False,
        'is_tcp_ip_family': True,
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


@pytest.mark.parametrize('method,params,origin,expected', [
    (
        'auth.login_ex',
        [{'mechanism': 'TOKEN_PLAIN', 'token': 'x' * 64}],
        _origin(),
        True,
    ),
    (
        'auth.login_ex',
        [{'mechanism': 'TOKEN_PLAIN', 'token': 'x' * 64}],
        _origin(family=socket.AF_INET6, loc_addr='::1', rem_addr='::1'),
        True,
    ),
    (
        'auth.login_ex',
        [{'mechanism': 'PASSWORD_PLAIN', 'username': 'harboros_admin', 'password': 'x'}],
        _origin(),
        False,
    ),
    (
        'auth.login_ex',
        [{'mechanism': 'OTP_TOKEN', 'otp_token': '123456'}],
        _origin(),
        False,
    ),
    (
        'auth.login_ex',
        [{'mechanism': 'TOKEN_PLAIN', 'token': 'x' * 64}],
        _origin(loc_addr='192.168.3.10', loc_port=443, rem_addr='192.168.3.50', ssl=True),
        False,
    ),
    (
        'auth.login_ex',
        [{'mechanism': 'TOKEN_PLAIN', 'token': 'x' * 64}],
        _origin(ssl=True),
        False,
    ),
    (
        'auth.login_ex',
        [{'mechanism': 'TOKEN_PLAIN', 'token': 'x' * 64}],
        _origin(loc_port=443),
        False,
    ),
    (
        'auth.login',
        ['harboros_admin', 'x'],
        _origin(),
        False,
    ),
    (
        'auth.login_ex',
        [{'mechanism': 'TOKEN_PLAIN', 'token': 'x' * 64}],
        None,
        False,
    ),
])
def test_is_loopback_token_plain_auth(method, params, origin, expected):
    assert Middleware._is_loopback_token_plain_auth(method, params, origin) is expected
