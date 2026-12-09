from PIL import Image
from core.mask_builder import build_masked_page

def test_mask_creates_output(tmp_path):
    src, out = tmp_path / "src.png", tmp_path / "out.png"
    Image.new("RGB", (100, 100), "white").save(src)
    build_masked_page(src, [[10,10,30,30]], out, dilation=0, method="white")
    assert out.exists()
