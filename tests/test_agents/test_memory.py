from finmind.agents.common.memory import FinancialSituationMemory


def test_add_and_retrieve():
    mem = FinancialSituationMemory()
    mem.add_situation("NVDA showed strong earnings with 200% YoY growth", "BUY resulted in +15%")
    mem.add_situation("AAPL had weak guidance and declining margins", "SELL resulted in -5%")
    results = mem.get_memories("strong earnings growth semiconductor", top_k=1)
    assert len(results) == 1
    assert "NVDA" in results[0]["situation"]


def test_empty_memory_returns_empty():
    mem = FinancialSituationMemory()
    results = mem.get_memories("anything", top_k=5)
    assert len(results) == 0


def test_memory_len():
    mem = FinancialSituationMemory()
    assert len(mem) == 0
    mem.add_situation("situation 1", "outcome 1")
    assert len(mem) == 1


def test_memory_clear():
    mem = FinancialSituationMemory()
    mem.add_situation("test", "test")
    mem.clear()
    assert len(mem) == 0
    assert mem.get_memories("test") == []
