from finmind.data.news import BaseNewsSearcher


def test_base_news_searcher_is_abstract():
    import pytest
    with pytest.raises(TypeError):
        BaseNewsSearcher()
