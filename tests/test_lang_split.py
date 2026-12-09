from core.lang_split import split_text

def test_split_mixed_text():
    assert split_text("n.彝族2024") == [
        {"type": "en", "text": "n."},
        {"type": "zh", "text": "彝族"},
        {"type": "num", "text": "2024"},
    ]
