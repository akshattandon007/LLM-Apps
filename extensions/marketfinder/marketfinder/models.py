"""Pydantic models for MarketFinder data types."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Program(StrEnum):
    """Federal food assistance programs for market filtering."""

    SNAP = "SNAP"
    WIC = "WIC"
    WICcash = "WICcash"
    SFMNP = "SFMNP"
    all = "all"


class Market(BaseModel):
    """A farmers market, on-farm market, or food hub."""

    id: str = ""
    market_name: str = ""
    address: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    distance: str | None = None
    accepts_snap: bool = False
    accepts_wic: bool = False
    accepts_wic_cash: bool = False
    accepts_sfmnp: bool = False
    organic: bool = False
    products: str | None = None
    season_dates: str | None = None
    season_hours: str | None = None
    website: str | None = None
    facebook: str | None = None
    twitter: str | None = None
    youtube: str | None = None
    contact_name: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None


class MarketDetails(Market):
    """Extended market info including schedule, directions, and links."""

    schedule: str | None = None
    directions: str | None = None
    market_link: str | None = None


class CSALocation(BaseModel):
    """A Community Supported Agriculture pickup or farm location."""

    id: str = ""
    operation_name: str = ""
    address: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None
    distance: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    website: str | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None


class MarketSearchResult(BaseModel):
    """Result wrapper for a ZIP-based market search."""

    count: int = 0
    zip: str = ""
    radius_miles: int = 10
    markets: list[Market] = Field(default_factory=list)


class CSASearchResult(BaseModel):
    """Result wrapper for a CSA location search."""

    count: int = 0
    zip: str = ""
    csa_locations: list[CSALocation] = Field(default_factory=list)
