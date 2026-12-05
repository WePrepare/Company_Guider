"""Which origins CORS grants: loopback, plus what the setting names."""

from fastapi.testclient import TestClient

from backend_M15_Company_Guider.app import app
from backend_M15_Company_Guider.cors import cors_options

from .test_clearance_cors import PREFLIGHT


def test_ipv6_loopback_is_granted():
    response = TestClient(app).options(
        "/health", headers={"Origin": "http://[::1]:5173", **PREFLIGHT}
    )
    assert response.headers.get("access-control-allow-origin") == "http://[::1]:5173"


def test_extra_origins_are_cleaned():
    options = cors_options({"M15_CORS_ORIGINS": " https://a.example/ , *, null,"})
    assert options["allow_origins"] == ["https://a.example"]


def test_no_setting_means_no_extra_origins():
    assert cors_options({})["allow_origins"] == []
