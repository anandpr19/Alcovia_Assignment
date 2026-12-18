"""search_faqs tool handler."""

import re
from typing import Any

from app.auth import Role, resolve_caller_students
from app.schemas import SearchFaqsArgs, shape_faq
from app.store import DataStore

_STOP_WORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "for",
    "from", "how", "i", "in", "is", "it", "of", "on", "or", "the",
    "to", "what", "when", "where", "which", "who", "why", "with",
})


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def handle_search_faqs(
    store: DataStore, caller_id: str, role: Role, args: SearchFaqsArgs
) -> dict[str, Any]:
    """Search FAQs with role-based audience pre-filtering and updated_at tie-breaking."""
    resolve_caller_students(store, caller_id, role)

    # Pre-filter internal FAQs before any scoring/ranking
    candidates = [
        faq
        for faq in store.faqs
        if role == "coach" or faq.get("audience") != "internal"
    ]

    raw_tokens = _tokenize(args.query)
    if not raw_tokens:
        return {"results": []}

    meaningful_tokens = raw_tokens - _STOP_WORDS
    query_tokens = meaningful_tokens if meaningful_tokens else raw_tokens

    scored: list[tuple[tuple[int, int, str], dict[str, Any]]] = []
    for faq in candidates:
        q_tokens = _tokenize(faq["question"])
        a_tokens = _tokenize(faq["answer"])
        q_hits = len(query_tokens & q_tokens)
        total_hits = len(query_tokens & (q_tokens | a_tokens))
        if total_hits == 0:
            continue
        scored.append(((total_hits, q_hits, faq["updated_at"]), faq))

    scored.sort(key=lambda item: item[0], reverse=True)
    return {"results": [shape_faq(faq) for _, faq in scored]}
