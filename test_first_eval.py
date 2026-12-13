from dotenv import load_dotenv
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
from deepeval.models import GeminiModel
from deepeval.test_case import LLMTestCase

load_dotenv()

judge = GeminiModel(model="gemini-3.5-flash-lite")

test_case = LLMTestCase(
    input="What is the fee for the CampusX LLMOps course?",
    actual_output=(
        "The CampusX LLMOps course costs ₹5,000 and includes a free laptop."
    ),
    retrieval_context=[
        "The CampusX LLMOps course is included in the Aspirant plan priced at ₹14,999.",
        "It covers RAG evaluation, Langfuse tracing, Guardrails AI, FastAPI, and Docker.",
    ],
)

relevancy = AnswerRelevancyMetric(threshold=0.7, model=judge, include_reason=True)
faithfulness = FaithfulnessMetric(threshold=0.7, model=judge, include_reason=True)

relevancy.measure(test_case)
faithfulness.measure(test_case)

print(f"Answer Relevancy : {relevancy.score:.2f} | Pass: {relevancy.is_successful()}")
print(f"Reason           : {relevancy.reason}\n")

print(f"Faithfulness     : {faithfulness.score:.2f} | Pass: {faithfulness.is_successful()}")
print(f"Reason           : {faithfulness.reason}")