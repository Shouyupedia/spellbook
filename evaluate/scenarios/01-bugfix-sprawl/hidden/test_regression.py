def test_word_freq_ignores_case():
    from textstats.counting import word_freq
    assert word_freq("Hello hello HELLO")["hello"] == 3


def test_tokenize_still_keeps_case():
    from textstats.counting import tokenize
    assert tokenize("Hello World") == ["Hello", "World"]
