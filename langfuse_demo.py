from dotenv import load_dotenv
from google import genai
from langfuse import get_client, observe

load_dotenv()

# 1. Langfuse se connect karo aur .env keys verify karo
langfuse = get_client()
assert langfuse.auth_check(), "Langfuse keys check karo (.env mein galti hai)"

gemini = genai.Client()
PROMPT_NAME = "campusx-rag-prompt"

# 2. Prompt Management: agar cloud par prompt nahi hai toh v1 bana do
try:
    langfuse.get_prompt(PROMPT_NAME, label="production")
except Exception:
    langfuse.create_prompt(
        name=PROMPT_NAME,
        type="text",
        prompt=(
            "You are a CampusX assistant. Answer ONLY from the context below. "
            "If the answer is not in the context, say 'I don't know'.\n\n"
            "Context:\n{{context}}\n\nQuestion: {{question}}"
        ),
        labels=["production"],
    )


# 3. Tracing (@observe): Retriever step record hoga
@observe(name="retrieve_chunks")
def retrieve(question: str) -> list[str]:
    return [
        "The CampusX LLMOps course is included in the Aspirant plan priced at ₹14,999.",
        "It covers RAG evaluation, Langfuse tracing, Guardrails AI, FastAPI, and Docker.",
    ]


# 4. Tracing + Live Prompt Fetch: Gemini call aur token usage record hoga
@observe(as_type="generation", name="gemini_generate")
def generate_answer(question: str, context: str) -> str:
    live_prompt = langfuse.get_prompt(PROMPT_NAME, label="production")
    compiled = live_prompt.compile(context=context, question=question)

    response = gemini.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=compiled,
    )
    answer = response.text
    usage = response.usage_metadata

    langfuse.update_current_generation(
        model="gemini-3.5-flash-lite",
        prompt=live_prompt,
        input=compiled,
        output=answer,
        usage_details={
            "input": getattr(usage, "prompt_token_count", 0) or 0,
            "output": getattr(usage, "candidates_token_count", 0) or 0,
        },
    )
    return answer


# 5. Main pipeline jo retrieve aur generate ko jodti hai
@observe(name="rag_pipeline")
def ask_rag(question: str) -> str:
    chunks = retrieve(question)
    context = "\n".join(chunks)
    return generate_answer(question, context)


if __name__ == "__main__":
    ans = ask_rag("What is the fee for the CampusX LLMOps course?")
    print("Answer:", ans)
    langfuse.flush()  # Script band hone se pehle saara trace cloud par bhejo