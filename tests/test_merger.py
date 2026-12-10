from core.merger import merge_tokens

def test_merge_order():
    yi = [{"line_id":1,"yi_text":"ꆈ","bbox_px":[0,0,10,10],"score":.9}]
    other = [{"line_id":1,"text":"n.2024","bbox_px":[11,0,50,10],"score":.8}]
    result = merge_tokens(yi, other)
    assert result[0]["line_text"] == "ꆈn.2024"
