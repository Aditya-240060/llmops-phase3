from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from google import genai
from langfuse import get_client, observe
from pydantic import BaseModel

from guardrails import apply_output_guardrail, check_input_guardrail
import time

load_dotenv()

app = FastAPI(title="CampusX LLMOps RAG API")
langfuse = get_client()
gemini = genai.Client()

PROMPT_NAME = "campusx-rag-prompt"
MODEL_NAME = "gemini-3.5-flash-lite"


class QueryRequest(BaseModel):
    question: str


@observe(name="retrieve_chunks")
def retrieve(question: str) -> list[str]:
    # Demo ke liye ek chunk mein fake PII (email/phone) daala hai taaki output guardrail live test ho sake
    return [
        "The CampusX LLMOps course is included in the Aspirant plan priced at ₹14,999.",
        "It covers RAG evaluation, Langfuse tracing, Guardrails AI, FastAPI, and Docker.",
        "Transcript note: Student Rahul (rahul.test@gmail.com, 9876543210) asked about Docker setup.",
    ]


@observe(as_type="generation", name="gemini_generate")
def generate_answer(question: str, context: str) -> str:
    live_prompt = langfuse.get_prompt(PROMPT_NAME, label="production")
    compiled = live_prompt.compile(context=context, question=question)

    response = gemini.models.generate_content(model=MODEL_NAME, contents=compiled)
    answer = response.text or ""
    usage = response.usage_metadata

    langfuse.update_current_generation(
        model=MODEL_NAME,
        prompt=live_prompt,
        input=compiled,
        output=answer,
        usage_details={
            "input": getattr(usage, "prompt_token_count", 0) or 0,
            "output": getattr(usage, "candidates_token_count", 0) or 0,
        },
    )
    return answer


@observe(name="fastapi_rag_pipeline")
def run_rag(question: str) -> dict:
    # 1. Input Guardrail
    is_safe, refusal = check_input_guardrail(question)
    if not is_safe:
        return {"answer": refusal, "blocked_by_guardrail": True}

    # 2. Retrieve + Generate
    chunks = retrieve(question)
    raw_answer = generate_answer(question, "\n".join(chunks))

    # 3. Output Guardrail (PII masking)
    safe_answer = apply_output_guardrail(raw_answer)
    return {"answer": safe_answer, "blocked_by_guardrail": False}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(req: QueryRequest):
    result = run_rag(req.question)
    langfuse.flush()
    return result


@app.post("/ask/stream")
def ask_stream(req: QueryRequest):
    is_safe, refusal = check_input_guardrail(req.question)
    if not is_safe:
        return StreamingResponse(iter([refusal]), media_type="text/plain")

    chunks = retrieve(req.question)
    live_prompt = langfuse.get_prompt(PROMPT_NAME, label="production")
    compiled = live_prompt.compile(context="\n".join(chunks), question=req.question)

    def token_generator():
        try:
            stream = gemini.models.generate_content_stream(
                model=MODEL_NAME,
                contents=compiled,
            )
            for chunk in stream:
                if chunk.text:
                    yield apply_output_guardrail(chunk.text) # Demo ke liye halka pause taaki chunk-by-chunk streaming saaf dikhe
            yield "\n"
        except Exception as e:
            yield f"\n[STREAM ERROR]: {e}\n"

    return StreamingResponse(
        token_generator(),
        media_type="text/plain",
        headers={"Cache-Control": "no-cache"},
    )