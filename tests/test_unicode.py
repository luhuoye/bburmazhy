from core.characters import iter_main_characters, iter_radicals
from core.lang_split import char_type, split_token

def test_character_count():
    assert len(list(iter_main_characters())) == 1165
    assert len(list(iter_radicals())) == 64

def test_lang_split():
    assert char_type("ꆈ") == "yi"
    assert char_type("彝") == "zh"
    assert char_type("v") == "en"
    assert char_type("2") == "num"
    result = split_token("n.2024", [0,0,100,20], .9)
    assert [x["type"] for x in result] == ["en", "num"]
