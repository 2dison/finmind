from rank_bm25 import BM25Okapi


class FinancialSituationMemory:
    def __init__(self):
        self._situations: list[dict] = []
        self._corpus: list[list[str]] = []
        self._bm25: BM25Okapi | None = None

    def add_situation(self, situation: str, outcome: str):
        self._situations.append({"situation": situation, "outcome": outcome})
        self._corpus.append(situation.lower().split())
        self._bm25 = BM25Okapi(self._corpus)

    def get_memories(self, query: str, top_k: int = 3) -> list[dict]:
        if not self._bm25 or not self._situations:
            return []
        tokenized_query = query.lower().split()
        scores = self._bm25.get_scores(tokenized_query)
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [self._situations[i] for i in top_indices if scores[i] > 0]

    def clear(self):
        self._situations = []
        self._corpus = []
        self._bm25 = None

    def __len__(self) -> int:
        return len(self._situations)
