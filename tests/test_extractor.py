from web_search.extractor import Extractor


def test_clean_removes_excess_whitespace():
    text = "这是   一段  \n\n   包含\n多余空白的内容。"
    result = Extractor.clean(text)
    assert "  " not in result
    assert "\n\n" not in result


def test_truncate_limits_length():
    text = "字" * 300
    result = Extractor.truncate(text, max_length=100)
    assert len(result) <= 100


def test_is_too_short():
    assert Extractor.is_too_short("", min_length=200) is True
    assert Extractor.is_too_short("短", min_length=200) is True
    assert Extractor.is_too_short("a" * 200, min_length=200) is False


def test_clean_preserves_chinese_content():
    text = "这是中文内容，包含标点符号，以及数字123和英文English。"
    result = Extractor.clean(text)
    assert "中文内容" in result
    assert "English" in result
