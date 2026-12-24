"""Immutable contracts for the delay-sensitive research monitor."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, model_validator

class ProtocolConfig(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True,allow_inf_nan=False)
    schema_version: Literal[1]=1
    arrival_model_enabled: StrictBool=True
    delay_correction_enabled: StrictBool=True
    anytime_enabled: StrictBool=True
    decision_allocation_enabled: StrictBool=True
    alpha: float=Field(default=.05,gt=0,lt=1)
    family_budget: StrictInt=Field(default=1000,ge=0,le=10000000)
    review_budget: StrictInt=Field(default=20,ge=0,le=1000)
    threshold: float=Field(default=.3,ge=0,le=1)
    seed: StrictInt=0
    look_seconds: StrictInt=Field(default=5,ge=1,le=86400)
    single_look_index: StrictInt=Field(default=1,ge=1,le=1000000)
    response_contract: Literal['arbitrary','conditionally_independent']='arbitrary'
    gamma: float|None=Field(default=4.,ge=1) # None means unbounded imbalance.
    completion_rates: dict[str,tuple[float,float]]=Field(default_factory=dict)
    frontier_cap: float=Field(default=64.,ge=1,le=1000000)
    forecast_bins: StrictInt=Field(default=4,ge=1,le=16)
    allocation_replicates: StrictInt=Field(default=8,ge=1,le=64)
    allocation_search_limit: StrictInt=Field(default=64,ge=1,le=256)

    @model_validator(mode='after')
    def rates_are_assumptions(self):
        import math
        for key,rates in self.completion_rates.items():
            if key not in ('all','predicted_class=0','predicted_class=1','*'):
                raise ValueError('Unknown rate-model stratum')
            if any(not math.isfinite(x) or x<0 for x in rates):
                raise ValueError('Completion rates must be finite and nonnegative')
        return self
