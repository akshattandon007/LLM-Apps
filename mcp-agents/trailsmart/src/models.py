"""Pydantic models for National Park Service data."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ParkActivity(BaseModel):
    """An activity available at a park."""

    id: str
    name: str


class ParkTopic(BaseModel):
    """A topic associated with a park."""

    id: str
    name: str


class ParkAddress(BaseModel):
    """A physical or mailing address for a park."""

    type: str = ""
    line1: str = ""
    line2: str = ""
    line3: str = ""
    city: str = ""
    state_code: str = ""
    postal_code: str = ""
    country_code: str = ""


class ParkPhone(BaseModel):
    """A phone number for a park."""

    phone_number: str = ""
    description: str = ""


class ParkEmail(BaseModel):
    """An email address for a park."""

    email_address: str = ""
    description: str = ""


class OperatingHour(BaseModel):
    """Operating hours for a park or facility."""

    name: str = ""
    description: str = ""
    standard_hours: dict[str, Any] = {}
    exceptions: list[dict[str, Any]] = []


class Park(BaseModel):
    """A national park or NPS-managed site."""

    id: str
    park_code: str = Field(alias="parkCode")
    full_name: str = Field(alias="fullName")
    url: str = ""
    description: str = ""
    latitude: str = ""
    longitude: str = ""
    lat_long: str = Field(default="", alias="latLong")
    activities: list[ParkActivity] = []
    topics: list[ParkTopic] = []
    states: str = ""
    designation: str = ""
    weather_info: str = Field(default="", alias="weatherInfo")
    directions_info: str = Field(default="", alias="directionsInfo")
    directions_url: str = Field(default="", alias="directionsUrl")
    addresses: list[ParkAddress] = []
    contacts: dict[str, Any] = {}
    entrance_fees: list[dict[str, Any]] = Field(default=[], alias="entranceFees")
    operating_hours: list[OperatingHour] = Field(default=[], alias="operatingHours")
    images: list[dict[str, Any]] = []

    model_config = {"populate_by_name": True}


class ParkAlert(BaseModel):
    """A safety alert or closure notice for a park."""

    id: str
    title: str
    description: str = ""
    category: str = ""
    park_code: str = Field(alias="parkCode")
    url: str = ""
    last_indexed_date: str = Field(default="", alias="lastIndexedDate")

    model_config = {"populate_by_name": True}


class CampgroundAmenities(BaseModel):
    """Amenities available at a campground."""

    toilets: list[str] = []
    showers: list[str] = []
    potable_water: list[str] = Field(default=[], alias="potableWater")
    dump_station: str = Field(default="", alias="dumpStation")
    camp_store: str = Field(default="", alias="campStore")
    firewood_for_sale: str = Field(default="", alias="firewoodForSale")
    ice_available_for_sale: str = Field(default="", alias="iceAvailableForSale")
    staff_or_volunteer_host_onsite: str = Field(
        default="", alias="staffOrVolunteerHostOnsite"
    )

    model_config = {"populate_by_name": True}


class CampgroundFee(BaseModel):
    """Fee for using a campground."""

    cost: str = ""
    description: str = ""
    title: str = ""


class Campground(BaseModel):
    """A campground within a park."""

    id: str
    name: str = ""
    park_code: str = Field(alias="parkCode")
    description: str = ""
    latitude: str = ""
    longitude: str = ""
    reservation_url: str = Field(default="", alias="reservationUrl")
    reservation_info: str = Field(default="", alias="reservationInfo")
    fees: list[CampgroundFee] = []
    amenities: CampgroundAmenities = Field(default_factory=CampgroundAmenities)
    operating_hours: list[OperatingHour] = Field(default=[], alias="operatingHours")
    directions_overview: str = Field(default="", alias="directionsOverview")
    number_of_sites_reservable: str = Field(default="", alias="numberOfSitesReservable")
    campsites: dict[str, Any] = {}

    class Config:
        populate_by_name = True


class ParkEvent(BaseModel):
    """An event happening at a park."""

    id: str
    title: str = ""
    description: str = ""
    park_code: str = Field(default="", alias="parkCode")
    start_date: str = Field(default="", alias="startDate")
    end_date: str = Field(default="", alias="endDate")
    times: str | list = ""
    is_free: str = Field(default="", alias="isFree")
    fee_info: str = Field(default="", alias="feeInfo")
    location: str = ""
    url: str = ""
    age_groups: str = Field(default="", alias="ageGroups")
    tags: str | list = ""
    reg_res_url: str = Field(default="", alias="regResUrl")

    model_config = {"populate_by_name": True}


class NPSResponse(BaseModel):
    """Generic wrapper for NPS API paginated responses."""

    total: str
    limit: str
    start: str
    data: list[dict[str, Any]]
