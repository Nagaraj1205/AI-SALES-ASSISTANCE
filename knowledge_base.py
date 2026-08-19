"""
knowledge_base.py
Lightweight stand-in for Salesforce "Knowledge Article grounding".

Loads .txt articles from a directory and retrieves the most relevant
ones for a query using simple keyword overlap scoring. This keeps the
project dependency-free (no vector DB required) while demonstrating
the same grounding concept Agentforce uses to keep responses factual.
"""

import os
import re
from dataclasses import dataclass
from typing import List


@dataclass
class Article:
    title: str
    content: str


class KnowledgeBase:
    def __init__(self, directory: str):
        self.directory = directory
        self.articles: List[Article] = []
        self._load()

    def _load(self):
        if not os.path.isdir(self.directory):
            return
        for fname in sorted(os.listdir(self.directory)):
            if fname.endswith(".txt"):
                path = os.path.join(self.directory, fname)
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                title = fname.replace(".txt", "").replace("_", " ").title()
                self.articles.append(Article(title=title, content=content))

    @staticmethod
    def _tokenize(text: str):
        return set(re.findall(r"[a-z0-9]+", text.lower()))

    def retrieve(self, query: str, top_k: int = 2) -> List[Article]:
        """Rank articles by keyword overlap with the query. This is a
        deliberately simple stand-in for vector-similarity retrieval --
        swap in an embeddings index for production use."""
        q_tokens = self._tokenize(query)
        scored = []
        for article in self.articles:
            a_tokens = self._tokenize(article.title + " " + article.content)
            overlap = len(q_tokens & a_tokens)
            if overlap:
                scored.append((overlap, article))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [a for _, a in scored[:top_k]]

    def as_context(self, query: str, top_k: int = 2) -> str:
        hits = self.retrieve(query, top_k)
        if not hits:
            return "No grounded knowledge articles matched this query."
        return "\n\n".join(f"[{a.title}]\n{a.content}" for a in hits)
