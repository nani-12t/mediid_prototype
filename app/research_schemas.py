
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .research_fixtures import CATEGORIES

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=5000)]


class ProfileInput(BaseModel):
    organization: ShortText
    bio: str = Field(default="", max_length=1000)


class RequirementInput(BaseModel):
    title: ShortText
    organization: ShortText
    objective: LongText
    description: LongText
    categories: list[str] = Field(min_length=1, max_length=len(CATEGORIES))
    sample_quantity: int = Field(ge=1, le=10000)
    eligibility: LongText
    purpose: LongText
    retention_days: int = Field(ge=1, le=365)
    deadline: AwareDatetime
    amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    currency: Literal["INR", "USD", "EUR", "GBP"]
    budget: Decimal = Field(ge=0, max_digits=14, decimal_places=2)

    @model_validator(mode="after")
    def validate_scope(self):
        if len(set(self.categories)) != len(self.categories) or not set(self.categories) <= set(CATEGORIES):
            raise ValueError("Use unique supported document categories")
        if self.budget < self.amount * self.sample_quantity:
            raise ValueError("Budget must cover compensation for the target quantity")
        return self


class RequirementView(RequirementInput):
    model_config = ConfigDict(from_attributes=True)
    id: str
    state: str


class Transition(BaseModel):
    state: Literal["draft", "pending_review", "active", "closed", "completed"]


class Participation(BaseModel):
    fixture_key: str = Field(max_length=60)
    consent: Literal[True]


class Review(BaseModel):
    decision: Literal["approve", "reject"]


class EvaluationInput(BaseModel):
    save: bool = False
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)]
    model: Literal["flan", "qwen", "both"] = "both"
    retrieval: Literal["no_context", "bm25", "dense", "hybrid"] = "hybrid"
    pipeline: Literal["raw", "validated"] = "raw"
    top_k: int = Field(default=4, ge=1, le=5)
    expected_answer: str | None = Field(default=None, max_length=400)
    expected_sources: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def require_context_for_validation(self):
        if self.pipeline == "validated" and self.retrieval == "no_context":
            raise ValueError("Validated answers require retrieved evidence; use raw for no-context")
        return self


class BenchmarkInput(BaseModel):
    model: Literal["flan", "qwen", "both"] = "both"
    retrieval: Literal["no_context", "bm25", "dense", "hybrid"] = "hybrid"
    pipeline: Literal["raw", "validated"] = "raw"
    top_k: int = Field(default=4, ge=1, le=5)
