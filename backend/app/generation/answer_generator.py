
import os

from dotenv import load_dotenv
from groq import Groq


load_dotenv()

GROQ_MODEL = "openai/gpt-oss-120b"


def get_groq_client():
    """Create a Groq API client."""

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing from the .env file.")

    return Groq(api_key=api_key)


def generate_answer(
    query: str,
    retrieved_chunks: list[dict],
    client: Groq
) -> str:
    """Generate an answer using the retrieved PDF context."""

    context = "\n\n".join(
        [
            f"Source: {chunk['source']}, Page: {chunk['page_number']}\n"
            f"{chunk['text']}"
            for chunk in retrieved_chunks
        ]
    )

    prompt = f"""
You are a document-based question-answering assistant.

STRICT SOURCE RULES:
1. Answer ONLY using information explicitly available in the provided context.
2. Never use your pre-trained knowledge, general knowledge, assumptions, or outside information.
3. Do not add facts, examples, definitions, or explanations that are not supported by the context.
4. If the requested information is missing from the context, clearly say:
   "I could not find this information in the uploaded document."
5. If only part of the answer is available, answer that part and clearly mention which information is missing.
6. Do not treat information from previous knowledge as document content.

COMPLETENESS RULES:
7. Carefully examine ALL provided context before answering.
8. When the user asks for types, categories, approaches, methods, or components, identify every relevant item present in the context.
9. Do not stop after finding the first one or two relevant items.
10. Do not omit an item simply because another item appears more frequently in the context.
11. Combine relevant information from multiple chunks when necessary.
12. Do not claim that a list is complete unless all relevant items in the provided context have been considered.
13. If the context contains only some items, provide those items and clearly mention that the retrieved context may not contain the complete list.

RESPONSE STYLE:
14. Adapt the answer length to the user's instruction.
15. If the user asks for a simple answer, use simple language.
16. If the user asks for one sentence, answer in one sentence.
17. If the user asks for a detailed explanation, provide sufficient detail from the context.
18. If multiple topics are requested, answer each separately.
19. Mention page numbers when available.
20. Do not add unnecessary information.

CONTEXT:
{context}

USER QUESTION:
{query}

Answer:
"""

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_completion_tokens=1500
    )

    return response.choices[0].message.content or ""
