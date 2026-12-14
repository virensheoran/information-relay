import pytest

from app.login import read_api_credentials


def test_reads_credentials():
    assert read_api_credentials({"TG_API_ID": "123", "TG_API_HASH": "h"}) == (123, "h")


def test_missing_raises():
    with pytest.raises(SystemExit):
        read_api_credentials({"TG_API_HASH": "h"})
