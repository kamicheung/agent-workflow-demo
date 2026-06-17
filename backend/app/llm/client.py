from typing import Literal

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from app.agents.schemas import SpecOutput, SprintContract
from app.config import get_settings
from app.llm.mock import mock_generated_files, mock_spec_output, mock_sprint_contract


class PlannerLLM:
    def plan(self, user_request: str) -> tuple[SpecOutput, SprintContract, str]:
        settings = get_settings()
        prompt = (
            "Plan a FastAPI feature for this request. Return structured spec.\n\n"
            f"{user_request}"
        )
        if settings.mock_llm or not settings.openai_api_key:
            spec = mock_spec_output(user_request)
            contract = mock_sprint_contract(user_request)
            contract.goal = spec.summary
            return spec, contract, prompt

        llm = ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key)
        structured = llm.with_structured_output(SpecOutput)
        spec: SpecOutput = structured.invoke(prompt)
        contract = mock_sprint_contract(user_request)
        contract.goal = spec.summary
        return spec, contract, prompt


class GeneratorLLM:
    def __init__(self, include_tests: bool = True) -> None:
        self.include_tests = include_tests

    def build_prompt(self, user_request: str, spec: SpecOutput, contract: SprintContract) -> str:
        files = contract.must_have.files
        if not self.include_tests:
            files = [f for f in files if not f.startswith("tests/")]
        return (
            "Generate Python file contents for a FastAPI project.\n"
            f"Request: {user_request}\n"
            f"Spec: {spec.model_dump_json()}\n"
            f"Contract files: {files}\n"
            "Return only valid Python for the listed files."
        )

    def generate(
        self, user_request: str, spec: SpecOutput, contract: SprintContract
    ) -> tuple[dict[str, str], str]:
        settings = get_settings()
        prompt = self.build_prompt(user_request, spec, contract)
        if settings.mock_llm or not settings.openai_api_key:
            return mock_generated_files(include_tests=self.include_tests), prompt

        llm = ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key)
        _ = llm.invoke(prompt)
        return mock_generated_files(include_tests=self.include_tests), prompt
