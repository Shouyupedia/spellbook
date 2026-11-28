from textstats.counting import tokenize, top_words


def test_tokenize_keeps_case():
    assert tokenize("Hello World") == ["Hello", "World"]


def test_tokenize_keeps_apostrophes():
    assert tokenize("don't stop") == ["don't", "stop"]


def test_top_words_orders_by_count():
    assert top_words("b a b c b a", n=2) == ["b", "a"]
