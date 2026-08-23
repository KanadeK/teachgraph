"""Immutable, boundary-validated TeachGraph models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Tier = Literal["core", "optional", "advanced"]
Profile = Literal["first-game", "standard", "complete"]


@dataclass(frozen=True, slots=True)
class PlayerRange:
    minimum: int
    maximum: int


@dataclass(frozen=True, slots=True)
class GameInfo:
    title: str
    tagline: str
    players: PlayerRange
    play_time_minutes: int


@dataclass(frozen=True, slots=True)
class Section:
    id: str
    title: str
    order: int


@dataclass(frozen=True, slots=True)
class Term:
    id: str
    label: str
    definition: str


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    title: str
    explanation: str
    section: str
    tier: Tier
    order: int
    requires: tuple[str, ...]
    introduces: tuple[str, ...]
    uses: tuple[str, ...]
    reminder: str | None


@dataclass(frozen=True, slots=True)
class WalkthroughStep:
    title: str
    instruction: str
    rules: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class GameSpec:
    schema_version: int
    game: GameInfo
    sections: tuple[Section, ...]
    terms: tuple[Term, ...]
    rules: tuple[Rule, ...]
    walkthrough: tuple[WalkthroughStep, ...]
