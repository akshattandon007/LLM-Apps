"""TV episode data models."""

from dataclasses import dataclass, field


@dataclass
class Episode:
    """A single TV episode from TVmaze."""

    id: int
    show_name: str
    show_id: int
    season: int
    number: int
    name: str
    summary: str
    air_date: str | None = None
    runtime: int | None = None

    @property
    def label(self) -> str:
        """Human-readable episode label."""
        return f"{self.show_name} S{self.season:02d}E{self.number:02d} — {self.name}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "show_name": self.show_name,
            "show_id": self.show_id,
            "season": self.season,
            "number": self.number,
            "name": self.name,
            "summary": self.summary,
            "air_date": self.air_date,
            "runtime": self.runtime,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Episode":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class Show:
    """A TV show from TVmaze search results."""

    id: int
    name: str
    summary: str | None = None
    premiered: str | None = None
    status: str | None = None
    genres: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "summary": self.summary,
            "premiered": self.premiered,
            "status": self.status,
            "genres": self.genres,
        }
