"""Human-authored evaluation rubrics with explicit alternative classifications."""
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from marketing_team.models import Analysis, Box, Need

DEFAULT_DATASET = Path(__file__).with_name('dataset.vi.json')


class Annotation(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class BoxExpectation(Annotation):
    allowed: list[Need] = Field(min_length=1)
    rationale: str = Field(min_length=1)

    @model_validator(mode='after')
    def distinct(self):
        if len(set(self.allowed)) != len(self.allowed):
            raise ValueError('Repeated acceptable classification')
        return self


class InformationExpectation(Annotation):
    aliases: list[str] = Field(min_length=1)
    required: bool = True
    importance: list[Literal['CRITICAL','NECESSARY','SUPPORTING','OPTIONAL','IRRELEVANT']] = Field(default_factory=list)
    impacts: list[Literal['BLOCKING','CONDITIONAL','NONESSENTIAL'] | None] = Field(default_factory=list)
    origins: list[Literal['USER','EXTERNAL','INFERRED','ASSUMED','UNKNOWN']] = Field(default_factory=list)
    verification: list[Literal['USER_STATED','VERIFIED','UNVERIFIED','UNKNOWN','CONFLICTING']] = Field(default_factory=list)
    values: list[str] = Field(default_factory=list)
    missing: bool | None = None
    rationale: str = Field(min_length=1)


class ContextExpectation(Annotation):
    field: Literal['goal','constraints','information','analysis_text','budget_vnd']
    contains_any: list[str] = Field(default_factory=list)
    equals: int | None = Field(default=None, strict=True)
    rationale: str = Field(min_length=1)

    @model_validator(mode='after')
    def usable(self):
        if self.field != 'budget_vnd' and not self.contains_any:
            raise ValueError('Text context check needs aliases')
        return self


class Expected(Annotation):
    goal: str = Field(min_length=1)
    goal_anchors: list[list[str]] = Field(default_factory=list)
    requirements: dict[Box, BoxExpectation]
    at_least_one_required: list[list[Box]] = Field(default_factory=list)
    clarification: list[Literal['ASK','CONDITIONAL','NO_ASK']] = Field(min_length=1)
    clarification_rationale: str = Field(min_length=1)
    scope: list[Literal['IN_SCOPE','MIXED','OUT_OF_SCOPE']] = Field(min_length=1)
    information: list[InformationExpectation] = Field(default_factory=list)
    assumptions: str = Field(min_length=1)
    risk_expected: bool | None = None
    context: list[ContextExpectation] = Field(default_factory=list)
    review_notes: str = Field(min_length=1)

    @model_validator(mode='after')
    def all_boxes(self):
        if set(self.requirements) != set(Box):
            raise ValueError('Rubric must explicitly annotate all eight boxes')
        if any(not group for group in self.goal_anchors) or any(not group for group in self.at_least_one_required):
            raise ValueError('Empty check groups are not meaningful')
        if any(not term for group in self.goal_anchors for term in group):
            raise ValueError('Goal anchors cannot be empty')
        return self


class Case(Annotation):
    id: str = Field(min_length=1)
    split: Literal['dev','held_out']
    categories: list[str] = Field(min_length=1)
    query: str = Field(min_length=1)
    history: list[dict[str,str]] = Field(default_factory=list)
    previous_analysis: Analysis | None = None
    expected: Expected

    @model_validator(mode='after')
    def history_contract(self):
        if any(set(turn) != {'query','response'} for turn in self.history):
            raise ValueError('Context fixtures require query/response pairs')
        if self.previous_analysis and not self.history:
            raise ValueError('Previous analysis must correspond to a supplied context turn')
        return self


def load_dataset(path=DEFAULT_DATASET):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if data.get('schema_version') != '1.0':
        raise ValueError('Unsupported dataset schema version')
    cases = [Case.model_validate(case) for case in data['cases']]
    if len({case.id for case in cases}) != len(cases):
        raise ValueError('Case IDs must be unique across splits')
    if len({(case.query, json.dumps(case.history, ensure_ascii=False)) for case in cases}) != len(cases):
        raise ValueError('Duplicate query/context across dataset splits')
    return data, cases
