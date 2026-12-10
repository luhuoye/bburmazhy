import numpy as np
from core.mask_builder import build_masked_image

def test_mask_shape():
    image = np.full((40, 40, 3), 255, dtype=np.uint8)
    result, mask = build_masked_image(image, [[10,10,20,20]])
    assert result.shape == image.shape
    assert mask[15,15] > 0
