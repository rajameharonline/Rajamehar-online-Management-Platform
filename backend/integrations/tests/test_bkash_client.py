import json
from unittest import mock

import pytest
import requests
from django.core.cache import cache

from integrations.bkash.client import BkashClient, BkashError, BkashTimeout


@pytest.fixture(autouse=True)
def creds(monkeypatch):
    cache.clear()
    monkeypatch.setenv(
        "VAULT_BKASH",
        json.dumps({"app_key": "ak", "app_secret": "as", "username": "u", "password": "p"}),
    )


def resp(data, code=200):
    r = mock.Mock(status_code=code)
    r.json.return_value = data
    return r


def test_token_cached_and_headers():
    calls = [
        resp({"id_token": "TOK", "expires_in": 3600, "statusCode": "0000"}),
        resp({"paymentID": "P", "statusCode": "0000"}),
        resp({"paymentID": "P", "transactionStatus": "Completed", "statusCode": "0000"}),
    ]
    with mock.patch("integrations.bkash.client.requests.post", side_effect=calls) as post:
        c = BkashClient()
        c.create_payment("500.00", "INV", "C1", "https://cb")
        c.query_payment("P")
    assert post.call_count == 3  # one grant only
    assert post.call_args_list[0].kwargs["headers"] == {"username": "u", "password": "p"}
    assert post.call_args_list[1].kwargs["headers"] == {"Authorization": "TOK", "X-APP-Key": "ak"}
    assert post.call_args_list[1].kwargs["json"]["mode"] == "0011"


def test_error_code_and_timeout():
    cache.set("bkash:id_token", "TOK")
    with mock.patch(
        "integrations.bkash.client.requests.post",
        return_value=resp({"statusCode": "2023", "statusMessage": "Insufficient"}),
    ):
        with pytest.raises(BkashError, match="2023"):
            BkashClient().execute_payment("P")
    with mock.patch("integrations.bkash.client.requests.post", side_effect=requests.Timeout()):
        with pytest.raises(BkashTimeout):
            BkashClient().execute_payment("P")
    with mock.patch("integrations.bkash.client.requests.post", return_value=resp({}, 503)):
        with pytest.raises(BkashTimeout):
            BkashClient().execute_payment("P")
