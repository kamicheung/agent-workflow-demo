"""Mock LLM responses for tests and offline demo."""

from app.agents.schemas import EndpointSpec, MustHave, SpecOutput, SprintContract

MOCK_MAIN_PY = '''from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()


class FeedbackCreate(BaseModel):
    name: str
    email: EmailStr
    message: str


class FeedbackRecord(FeedbackCreate):
    id: int


@app.post("/feedback", response_model=FeedbackRecord)
def create_feedback(feedback: FeedbackCreate) -> FeedbackRecord:
    return FeedbackRecord(id=1, **feedback.model_dump())
'''

MOCK_MODELS_PY = '''from pydantic import BaseModel, EmailStr


class FeedbackCreate(BaseModel):
    name: str
    email: EmailStr
    message: str


class FeedbackRecord(FeedbackCreate):
    id: int
'''

MOCK_TEST_PY = '''from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_feedback():
    response = client.post(
        "/feedback",
        json={"name": "Ada", "email": "ada@example.com", "message": "Great product"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 1
    assert body["name"] == "Ada"
'''

MOCK_MAIN_PY_INCOMPLETE = MOCK_MAIN_PY  # missing tests file scenario uses skip write


def mock_spec_output(user_request: str) -> SpecOutput:
    return SpecOutput(
        summary="FastAPI feedback endpoint with Postgres-oriented models",
        endpoints=[
            EndpointSpec(
                method="POST",
                path="/feedback",
                description="Accept customer feedback",
            )
        ],
        models=["FeedbackCreate", "FeedbackRecord"],
        assumptions=["SQLAlchemy/Postgres mentioned in request; demo uses in-memory response"],
        risks=["Database persistence stubbed in demo"],
    )


def mock_sprint_contract(user_request: str) -> SprintContract:
    return SprintContract(
        goal=user_request[:200],
        must_have=MustHave(
            endpoints=["POST /feedback"],
            models=["FeedbackCreate"],
            files=["app/main.py", "app/models.py", "tests/test_feedback.py"],
        ),
    )


def mock_generated_files(include_tests: bool = True) -> dict[str, str]:
    files = {
        "app/main.py": MOCK_MAIN_PY,
        "app/models.py": MOCK_MODELS_PY,
    }
    if include_tests:
        files["tests/test_feedback.py"] = MOCK_TEST_PY
    return files
