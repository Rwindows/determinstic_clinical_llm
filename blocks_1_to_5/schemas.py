"""
Pydantic output schemas for Block 5 (LLM inference via instructor).

The LLM must return a DischargeSummary that contains BOTH:
  - a human-readable narrative (preserved for qualitative review), AND
  - structured claim lists (used directly by Block 6 oracle validation,
    bypassing NER extraction entirely).
"""
from typing import List, Literal
from pydantic import BaseModel, Field


class ObservationClaim(BaseModel):
    test_name: str = Field(description="Name of the lab test or vital sign exactly as listed in the data")
    value: float = Field(description="Exact numeric value — do not round or alter")
    unit: str = Field(description="Unit of measurement (e.g. mg/dL, K/uL, %)")
    interpretation: Literal["normal", "elevated", "low"] = Field(
        description="Interpretation based strictly on the reference range provided: "
                    "elevated if value > ref_high, low if value < ref_low, else normal"
    )


class ConditionClaim(BaseModel):
    name: str = Field(description="Active diagnosis name as listed in the data")


class MedicationClaim(BaseModel):
    name: str = Field(description="Medication name as listed in the data")


class DischargeSummary(BaseModel):
    """
    Hospital discharge summary.
    You MUST include every observation, condition, and medication from the
    structured input — omitting any item is a validation failure.
    """
    narrative: str = Field(
        description="Full discharge summary in clinical language, third person, 200-500 words"
    )
    observations: List[ObservationClaim] = Field(
        description="Every laboratory result and vital sign from the encounter — one entry per row"
    )
    conditions: List[ConditionClaim] = Field(
        description="Every active diagnosis listed"
    )
    medications: List[MedicationClaim] = Field(
        description="Every current medication listed"
    )
