from datetime import date
from typing import Literal
from pydantic import BaseModel


class Quantity(BaseModel):
    ticker: str
    tag: str
    value: float          # in base units (full USD, not thousands)
    unit: str = 'USD'
    scale: int = 0        # power of ten shown in the source (0 = base units)
    period_start: date
    period_end: date
    basis: Literal['GAAP', 'non-GAAP'] = 'GAAP'
    standard: str = 'US-GAAP'
    status: Literal['as_reported', 'restated', 'latest'] = 'latest'
    source: str = ''      # accession number + tag, for provenance


class Trace(BaseModel):
    steps: list[dict] = []  # every calculation appends one step