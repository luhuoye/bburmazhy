def test_count():
    assert len([chr(i) for i in range(0xA000, 0xA48D)]) == 1165
