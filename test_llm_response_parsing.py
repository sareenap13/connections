import pytest
from llm_response_parsing import (parse_first_json_object_from_model_text, remove_markdown_code_fences)
 
# ---------- Responses that should parse ----------
def test_plain_json_object_is_parsed():
    parsed = parse_first_json_object_from_model_text('{"chosen_word": "MOON"}')
    assert parsed == {"chosen_word": "MOON"}
 
def test_json_wrapped_in_markdown_fences_is_parsed():
    fenced_response = '```json\n{"chosen_word": "MOON"}\n```'
    parsed = parse_first_json_object_from_model_text(fenced_response)
    assert parsed == {"chosen_word": "MOON"}
 
def test_text_after_the_json_object_is_ignored():
    parsed = parse_first_json_object_from_model_text(
        '{"chosen_word": "MOON"} I picked this because the clue was NIGHT.'
    )
    assert parsed == {"chosen_word": "MOON"}
 
def test_text_without_fences_is_returned_unchanged_apart_from_whitespace():
    assert remove_markdown_code_fences('  {"a": 1}  ') == '{"a": 1}'
 
# ---------- Responses that should be rejected ----------
@pytest.mark.parametrize(
    "bad_response_text",
    [
        "",
        "   ",
        None,
        "I think the answer is MOON.",
        '["MOON", "STAR"]',
        '{"chosen_word": "MOON"',
    ],
    ids = [
        "empty_string",
        "only_whitespace",
        "none",
        "plain_sentence",
        "json_list_not_object",
        "unfinished_json",
    ]
)
def test_unusable_response_raises_value_error(bad_response_text):
    with pytest.raises(ValueError):
        parse_first_json_object_from_model_text(bad_response_text)