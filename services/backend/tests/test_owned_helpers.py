"""Not-found helpers of the TZ analysis and TZ creation routers."""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.api.tz_analysis import router as analysis_router
from backend.api.tz_creation import router as creation_router


async def _detail_404(coro) -> str:
    with pytest.raises(HTTPException) as exc:
        await coro
    assert exc.value.status_code == 404
    return exc.value.detail


@pytest.mark.asyncio
async def test_update_analysis_missing_row_is_404(monkeypatch):
    monkeypatch.setattr(
        analysis_router.TZAnalysisDAO,
        "update_fields",
        AsyncMock(return_value=None),
    )
    detail = await _detail_404(
        analysis_router._update_analysis(object(), uuid4(), status="active")
    )
    assert detail == "Analysis not found"


@pytest.mark.asyncio
async def test_update_analysis_returns_updated_row(monkeypatch):
    row = object()
    monkeypatch.setattr(
        analysis_router.TZAnalysisDAO,
        "update_fields",
        AsyncMock(return_value=row),
    )
    got = await analysis_router._update_analysis(object(), uuid4(), x=1)
    assert got is row


@pytest.mark.asyncio
async def test_get_analysis_supplier_missing_is_404(monkeypatch):
    monkeypatch.setattr(
        analysis_router.TZAnalysisSupplierDAO,
        "get_by_id_and_analysis",
        AsyncMock(return_value=None),
    )
    detail = await _detail_404(
        analysis_router._get_analysis_supplier(object(), uuid4(), uuid4())
    )
    assert detail == "Supplier not found"


@pytest.mark.asyncio
async def test_update_supplier_missing_is_404(monkeypatch):
    monkeypatch.setattr(
        analysis_router.TZAnalysisSupplierDAO,
        "update_fields",
        AsyncMock(return_value=None),
    )
    detail = await _detail_404(
        analysis_router._update_supplier(object(), uuid4(), name="x")
    )
    assert detail == "Supplier not found"


@pytest.mark.asyncio
async def test_update_owned_session_missing_is_404(monkeypatch):
    monkeypatch.setattr(
        creation_router.TZCreationSessionDAO,
        "update_fields",
        AsyncMock(return_value=None),
    )
    detail = await _detail_404(
        creation_router._update_owned_session(object(), uuid4(), status="x")
    )
    assert detail == "TZ creation session not found"
