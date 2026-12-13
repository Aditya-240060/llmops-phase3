import pytest
from dotenv import load_dotenv
from deepeval import assert_test
from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualRelevancyMetric,
    FaithfulnessMetric,
)
from deepeval.models import GeminiModel
from deepeval.test_case import LLMTestCase

load_dotenv()

judge = GeminiModel(model="gemini-3.5-flash-lite")


def test_grounded_campusx_answer():
    test_case = LLMTestCase(
        input="What is the fee for the CampusX LLMOps course?",
        actual_output=(
            "The CampusX LLMOps course is included in the Aspirant plan, "
            "which costs ₹14,999."
        ),
        retrieval_context=[
            "The CampusX LLMOps course is included in the Aspirant plan priced at ₹14,999.",
            "It covers RAG evaluation, Langfuse tracing, Guardrails AI, FastAPI, and Docker.",
        ],
    )

    metrics = [
        ContextualRelevancyMetric(threshold=0.5, model=judge),
        AnswerRelevancyMetric(threshold=0.7, model=judge),
        FaithfulnessMetric(threshold=0.7, model=judge),
    ]

    assert_test(test_case, metrics)