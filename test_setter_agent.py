import json
import pytest
import setter_agent

example_board_words = [
    "APPLE", "MOON", "COURT", "TURKEY", "PIZZA", "BAT", "RAIN", "PARIS",
    "GLASS", "BASKETBALL", "ROSE", "SHARK", "DESERT", "PIANO", "TIGER", "DRAGON",
]

valid_chain_reply = json.dumps({
    "starting_clue": "sports",
    "chain_words": ["basketball", "court", "paris", "dragon"],
    "reason_for_each_link": [
        "Basketball is a sport.",
        "Basketball is played on a court.",
        "Paris has a famous tennis court.",
        "Paris has dragon statues.",
    ]
})

@pytest.fixture
def make_setter_reply_in_order(monkeypatch):
    """Replace the setter's model call with replies given in order.
    Returns the list of prompts the setter sent, so tests can check
    what feedback it received between attempts.
    """
    sent_user_prompts = []

    def set_replies(*reply_texts):
        remaining_replies = iter(reply_texts)
        def fake_get_text_response(setter_model, system_prompt, user_prompt,
                                   max_output_tokens, use_thinking = False):
            sent_user_prompts.append(user_prompt)
            return next(remaining_replies)
        
        monkeypatch.setattr(
            setter_agent,
            "get_text_response_from_setter_model",
            fake_get_text_response
        )
        return sent_user_prompts
    return set_replies

# ---------- Building a chain ----------
def test_valid_reply_returns_uppercase_chain_with_reasons(make_setter_reply_in_order):
    make_setter_reply_in_order(valid_chain_reply)
    hidden_chain, reasons = setter_agent.create_hidden_chain_with_llm(example_board_words)
    assert hidden_chain == ["SPORTS", "BASKETBALL", "COURT", "PARIS", "DRAGON"]
    assert len(reasons) == 4

def test_setter_retries_after_bad_reply_and_is_told_why(make_setter_reply_in_order):
    sent_user_prompts = make_setter_reply_in_order("not json at all", valid_chain_reply)
    hidden_chain, _ = setter_agent.create_hidden_chain_with_llm(example_board_words)
    assert hidden_chain is not None
    assert len(sent_user_prompts) == 2
    assert "previous attempt was rejected" in sent_user_prompts[1]

def test_chain_word_not_on_board_is_rejected_with_its_name(make_setter_reply_in_order):
    chain_with_off_board_word = json.dumps({
        "starting_clue": "SPORTS",
        "chain_words": ["BASKETBALL", "COURT", "PARIS", "EIFFEL"],
        "reason_for_each_link": ["a", "b", "c", "d"]
    })
    sent_user_prompts = make_setter_reply_in_order(chain_with_off_board_word, valid_chain_reply)
    setter_agent.create_hidden_chain_with_llm(example_board_words)
    assert "EIFFEL is not on the board" in sent_user_prompts[1]

def test_starting_clue_on_board_is_rejected(make_setter_reply_in_order):
    clue_on_board = json.dumps({
        "starting_clue": "APPLE",
        "chain_words": ["BASKETBALL", "COURT", "PARIS", "DRAGON"],
        "reason_for_each_link": ["a", "b", "c", "d"]
    })
    make_setter_reply_in_order(clue_on_board, clue_on_board, clue_on_board)
    hidden_chain, failure_reason = setter_agent.create_hidden_chain_with_llm(example_board_words)
    assert hidden_chain is None
    assert "starting clue must not be on the board" in failure_reason

def test_setter_gives_up_after_three_bad_replies(make_setter_reply_in_order):
    sent_user_prompts = make_setter_reply_in_order("bad", "still bad", "bad again")
    hidden_chain, failure_reason = setter_agent.create_hidden_chain_with_llm(example_board_words)
    assert hidden_chain is None
    assert failure_reason
    assert len(sent_user_prompts) == 3

@pytest.mark.parametrize(
    "chain_words, reasons",
    [
        (["BASKETBALL", "COURT", "PARIS"], ["a", "b", "c"]),
        (["BASKETBALL", "COURT", "PARIS", "DRAGON"], ["a", "b", "c"]),
        (["BASKETBALL", "COURT", "PARIS", "DRAGON"], ["a", "b", "c", ""]),
    ],
    ids = ["too_few_chain_words", "too_few_reasons", "empty_reason"]
)
def test_malformed_chain_is_never_returned(make_setter_reply_in_order, chain_words, reasons):
    malformed_reply = json.dumps({
        "starting_clue": "SPORTS",
        "chain_words": chain_words,
        "reason_for_each_link": reasons,
    })
    make_setter_reply_in_order(malformed_reply, malformed_reply, malformed_reply)
    hidden_chain, _ = setter_agent.create_hidden_chain_with_llm(example_board_words)
    assert hidden_chain is None

# ---------- Updating the strategy notes ----------
def test_valid_reflection_replaces_the_notes(make_setter_reply_in_order):
    make_setter_reply_in_order('{"updated_strategy_notes": "Prefer direct, common links."}')
    updated_notes = setter_agent.update_setter_strategy_notes("old notes", [])
    assert updated_notes == "Prefer direct, common links."

@pytest.mark.parametrize(
    "bad_reflection_reply",
    [
        "not json",
        '{"updated_strategy_notes": ""}',
        '{"something_else": "notes"}',
        json.dumps({"updated_strategy_notes": "word " * 151})
    ],
    ids = ["not_json", "empty_notes", "missing_field", "over_150_words"],
)
def test_bad_reflection_keeps_the_old_notes(make_setter_reply_in_order, bad_reflection_reply):
    make_setter_reply_in_order(bad_reflection_reply)
    updated_notes = setter_agent.update_setter_strategy_notes("old notes", [])
    assert updated_notes == "old notes"