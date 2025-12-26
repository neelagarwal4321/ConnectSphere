from dataclasses import dataclass
from typing import List, Dict, Any, Protocol, Optional


class Retriever(Protocol):
    """
    Generic retriever interface over your vector store + graph.
    """

    def retrieve(
        self, user_id: str, contact_id: Optional[str], query: str, top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Each item: { 'text': str, 'score': float, 'source': str, ... }
        """
        ...


class LLMClient(Protocol):
    def generate(self, prompt: str, max_tokens: int = 512) -> str:
        ...


@dataclass
class AssistantAnswer:
    answer: str
    supporting_snippets: List[Dict[str, Any]]
    raw_prompt: str
    raw_model_output: str


class AssistantQueryAgent:
    """
    General-purpose assistant over the user's relationship graph and documents.
    Implements the `/assistant/query` behavior in your spec.
    """

    def __init__(self, retriever: Retriever, llm_client: LLMClient):
        self.retriever = retriever
        self.llm = llm_client

    def _build_prompt(
        self,
        user_id: str,
        contact_id: Optional[str],
        query: str,
        snippets: List[Dict[str, Any]],
    ) -> str:
        context_blocks = []
        for i, s in enumerate(snippets, start=1):
            text = s.get("text", "")
            source = s.get("source", "")
            context_blocks.append(f"[{i}] ({source}) {text}")

        context_text = "\n".join(context_blocks) if context_blocks else "No context found."

        return f"""
You are a relationship intelligence assistant for user {user_id}.
You have access to context about their contacts, interactions, and events.

User query:
{query}

Relevant context:
{context_text}

Instructions:
- Use the context above when helpful, but do not hallucinate.
- If something is unclear, say that it is unknown.
- Keep the answer concise and focused on networking / relationship reasoning.
- At the end, briefly mention which numbered snippets were most relevant.
        """.strip()

    def answer(
        self,
        user_id: str,
        query: str,
        contact_id: Optional[str] = None,
        top_k: int = 5,
    ) -> AssistantAnswer:
        snippets = self.retriever.retrieve(
            user_id=user_id, contact_id=contact_id, query=query, top_k=top_k
        )

        prompt = self._build_prompt(user_id, contact_id, query, snippets)
        raw_output = self.llm.generate(prompt, max_tokens=700)

        return AssistantAnswer(
            answer=raw_output.strip(),
            supporting_snippets=snippets,
            raw_prompt=prompt,
            raw_model_output=raw_output,
        )
