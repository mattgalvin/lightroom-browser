"""Every call to Adobe verifies the server certificate (no network)."""

import pytest
import requests

CALLS = {
    'api_json': lambda client: client.get_catalog('T'),
    'api_image': lambda client: client.get_asset_rendition('T', 'asset1'),
    'token_exchange': lambda client: client.oauth_handler.get_access_token('code'),
    'token_refresh': lambda client: client.oauth_handler.refresh_access_token('R'),
}


@pytest.fixture
def verify_seen(monkeypatch):
    """Record the `verify` value requests ends up using at the transport layer.

    Patching the adapter rather than requests.request means the CA bundle variables are
    resolved by requests itself, exactly as they are in a real call.
    """
    monkeypatch.delenv('REQUESTS_CA_BUNDLE', raising=False)
    monkeypatch.delenv('CURL_CA_BUNDLE', raising=False)
    seen = []

    def fake_send(self, request, verify=None, **kwargs):
        seen.append(verify)
        response = requests.Response()
        response.status_code = 200
        response.url = request.url
        response.request = request
        response._content = b'{"id": "cat"}'
        return response

    monkeypatch.setattr(requests.adapters.HTTPAdapter, 'send', fake_send)
    return seen


@pytest.mark.parametrize('call', CALLS.values(), ids=CALLS.keys())
def test_certificates_are_verified_by_default(lr_client, verify_seen, call):
    call(lr_client)
    assert verify_seen
    assert all(verify is True for verify in verify_seen)


@pytest.mark.parametrize('call', CALLS.values(), ids=CALLS.keys())
def test_custom_ca_bundle_is_used_for_verification(lr_client, verify_seen, monkeypatch, call):
    monkeypatch.setenv('REQUESTS_CA_BUNDLE', '/path/to/ca-bundle.pem')
    call(lr_client)
    assert verify_seen
    assert all(verify == '/path/to/ca-bundle.pem' for verify in verify_seen)
