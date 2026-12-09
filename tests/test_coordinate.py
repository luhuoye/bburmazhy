from core.coordinate import clamp_bbox, pixel_to_pdf_bbox

def test_clamp():
    assert clamp_bbox([-2, 3, 20, 40], 10, 30) == [0, 3, 10, 30]

def test_convert():
    assert pixel_to_pdf_bbox([100, 200, 300, 400], 2, 2) == [50, 100, 150, 200]
