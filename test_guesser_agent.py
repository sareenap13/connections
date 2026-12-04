import pytest
import guesser_agent

example_board_words = ["APPLE", "MOON", "COURT", "PIZZA"]

class FakeClaudeTextBlock:
    def __init__(self, text):
        self.type = "text"
        self.text = text

class FakeClaudeResponse:
    def __init__(self, text):
        self.content = [FakeClaudeTextBlock(text)]

class FakeGptResponse:
    def __init__(self, text):
        self.output_text = text

@pytest.fixture
def make_claude_reply_with(monkeypatch):
    """Replace the Claude API call with one that returns fixed text.
    Record every prompt the guesser sends, so tests can check it.
    """
    sent_requests = []

    def set_reply(reply_text):
        def fake_messages_create(**request):
            sent_requests.append(request)
            return FakeClaudeResponse(reply_text)

        monkeypatch.setattr(
            guesser_agent.client.messages, "create", fake_messages_create
        )
        return sent_requests
    return set_reply

# ---------- Good responses ----------
def test_valid_reply_returns_word_and_reason(make_claude_reply_with):
    make_claude_reply_with(
        '{"chosen_word": "MOON", "reason_for_connection": "The moon comes out at night."}'
    )

    result = guesser_agent.choose_next_word_with_llm(
        example_board_words, "NIGHT", [], [], 3
    )

    assert result == {
        "chosen_word": "MOON",
        "reason_for_connection": "The moon comes out at night.",
    }

def test_lowercase_word_in_fenced_reply_is_accepted(make_claude_reply_with):
    make_claude_reply_with(
        '```json\n{"chosen_word": "moon", "reason_for_connection": "night sky"}\n```'
    )

    result = guesser_agent.choose_next_word_with_llm(
        example_board_words, "NIGHT", [], [], 3
    )

    assert result["chosen_word"] == "MOON"

def test_gpt_guesser_uses_openai_client(monkeypatch):
    monkeypatch.setattr(
        guesser_agent.openai_client.responses,
        "create",
        lambda **request: FakeGptResponse(
            '{"chosen_word": "COURT", "reason_for_connection": "basketball court"}'
        )
    )

    result = guesser_agent.choose_next_word_with_llm(
        example_board_words, "BASKETBALL", [], [], 3, guesser_model="gpt-5-mini"
    )
    assert result["chosen_word"] == "COURT"

# ---------- Bad responses become a failed move, not a crash ----------
@pytest.mark.parametrize(
    "bad_reply_text",
    [
        "I would pick MOON.",
        '{"reason_for_connection": "no word given"}',
        '{"chosen_word": "MOON"}',
        '{"chosen_word": 42, "reason_for_connection": "a number"}',
        '{"chosen_word": "ELEPHANT", "reason_for_connection": "not on board"}',
        '{"chosen_word": "MOON", "reason_for_connection": 7}',
    ],
    ids = [
        "not_json",
        "missing_chosen_word",
        "missing_reason",
        "word_is_not_a_string",
        "word_not_on_board",
        "reason_is_not_a_string",
    ]
)
def test_unusable_reply_returns_no_word(make_claude_reply_with, bad_reply_text):
    make_claude_reply_with(bad_reply_text)
    result = guesser_agent.choose_next_word_with_llm(
        example_board_words, "NIGHT", [], [], 3
    )
    assert result["chosen_word"] is None
    assert result["reason_for_connection"]

def test_word_already_guessed_wrong_is_rejected(make_claude_reply_with):
    make_claude_reply_with(
        '{"chosen_word": "MOON", "reason_for_connection": "night"}'
    )
    result = guesser_agent.choose_next_word_with_llm(
        example_board_words, "NIGHT", [], ["MOON"], 2
    )
    assert result["chosen_word"] is None

# ---------- What the guesser is shown ----------
def test_used_and_wrong_words_are_left_out_of_the_prompt(make_claude_reply_with):
    sent_requests = make_claude_reply_with(
        '{"chosen_word": "PIZZA", "reason_for_connection": "food"}'
    )
    guesser_agent.choose_next_word_with_llm(
        example_board_words, "DINNER", ["APPLE"], ["MOON"], 2
    )
    user_prompt = sent_requests[0]["messages"][0]["content"]
    assert "COURT" in user_prompt and "PIZZA" in user_prompt
    assert "APPLE" not in user_prompt
    assert "MOON" not in user_prompt

def test_unsupported_model_name_raises_error():
    with pytest.raises(ValueError):
        guesser_agent.choose_next_word_with_llm(
            example_board_words, "NIGHT", [], [], 3, guesser_model="llama-3"
        )