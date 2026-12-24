"""Catalog records are also used to build the offline visual index."""

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Asset:
    category: str
    name: str
    tags: str
    build: Callable
    elevation: float
    turn: float

    @property
    def id(self):
        return self.build.__name__


assets = {}


def category(label):
    def add(name, tags, elevation=24, turn=30):
        def register(fn):
            item = Asset(label, name, tags, fn, elevation, turn)
            if item.id in assets or any(a.name == name for a in assets.values()):
                raise ValueError(f"Duplicate asset {item.id} or {name}")
            assets[item.id] = item
            return fn

        return register

    return add
