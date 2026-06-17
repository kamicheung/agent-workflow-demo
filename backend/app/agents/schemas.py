from pydantic import BaseModel, Field


class EndpointSpec(BaseModel):
    method: str
    path: str
    description: str = ""


class SpecOutput(BaseModel):
    summary: str
    endpoints: list[EndpointSpec]
    models: list[str]
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class MustHave(BaseModel):
    endpoints: list[str] = Field(default_factory=list)
    models: list[str] = Field(default_factory=list)
    files: list[str] = Field(default_factory=list)


class EvaluatorContract(BaseModel):
    commands: list[str] = Field(default_factory=lambda: ["ruff check .", "pytest -q"])
    required_artifacts: list[str] = Field(
        default_factory=lambda: ["artifacts/validation_report.json"]
    )


class SprintContract(BaseModel):
    goal: str
    must_have: MustHave
    evaluator: EvaluatorContract = Field(default_factory=EvaluatorContract)


class CheckResult(BaseModel):
    id: str
    status: str
    detail: str | None = None
    exit_code: int | None = None
    reason: str | None = None


class ValidationReport(BaseModel):
    verdict: str
    checks: list[CheckResult]
    retry_recommended: bool = False
    evaluated_at: str = ""


class RunRequest(BaseModel):
    request: str = Field(min_length=10, max_length=4000)
