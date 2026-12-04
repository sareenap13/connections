import pytest
from connection_rules import create_new_game_state, get_current_clue, submit_guess

# starting clue is deliberately not on the board
example_board_words = [
    "APPLE", "MOON", "COURT", "TURKEY", "PIZZA", "BAT", "RAIN", "PARIS",
    "GLASS", "BASKETBALL", "ROSE", "SHARK", "DESERT", "PIANO", "TIGER", "DRAGON",
]
example_hidden_chain = ["SPORTS", "BASKETBALL", "COURT", "PARIS", "DRAGON"]

@pytest.fixture
def new_game_state():
    return create_new_game_state(example_board_words, example_hidden_chain)

# play setup guesses that a test depends on but is not checking
def play_correct_guesses(game_state, words_to_guess):
    for word in words_to_guess:
        submit_guess(game_state, word)

def test_wrong_guess_returns_wrong_and_costs_a_life(new_game_state):
    outcome = submit_guess(new_game_state, "PIANO")
    assert outcome == "wrong"
    assert new_game_state["lives_remaining"] == 2

# ----------------------- starting the game -----------------------
def test_current_clue_starts_as_starting_clue(new_game_state):
    assert get_current_clue(new_game_state) == "SPORTS"

# ----------------------- correct guess -----------------------
def test_correct_guess_moves_clue_forward(new_game_state):
    outcome = submit_guess(new_game_state, "BASKETBALL")
    assert outcome == "correct"
    assert get_current_clue(new_game_state) == "BASKETBALL"

def test_lowercase_guess_is_accepted(new_game_state):
    outcome = submit_guess(new_game_state, "basketball")
    assert outcome == "correct"

def test_last_link_completes_chain(new_game_state):
    play_correct_guesses(new_game_state, ["BASKETBALL", "COURT", "PARIS"])
    outcome = submit_guess(new_game_state, "DRAGON")
    assert outcome == "chain_complete"
    assert new_game_state["is_game_over"] is True

def test_used_words_are_recorded_in_order(new_game_state):
    play_correct_guesses(new_game_state, ["BASKETBALL", "COURT", "PARIS", "DRAGON"])
    assert new_game_state["used_words"] == ["BASKETBALL", "COURT", "PARIS", "DRAGON"]

def test_guess_after_chain_complete_returns_game_over(new_game_state):
    play_correct_guesses(new_game_state, ["BASKETBALL", "COURT", "PARIS", "DRAGON"])
    outcome = submit_guess(new_game_state, "APPLE")
    assert outcome == "game_over"

# ----------------------- guesses that should not cost a life -----------------------
def test_word_not_on_board_does_not_cost_a_life(new_game_state):
    outcome = submit_guess(new_game_state, "ELEPHANT")
    assert outcome == "not_on_board"
    assert new_game_state["lives_remaining"] == 3

def test_already_used_word_does_not_cost_a_life(new_game_state):
    play_correct_guesses(new_game_state, ["BASKETBALL"])
    outcome = submit_guess(new_game_state, "BASKETBALL")
    assert outcome == "already_used"
    assert new_game_state["lives_remaining"] == 3

# ----------------------- wrong guesses & losing -----------------------
def test_wrong_guess_returns_wrong_and_costs_a_life(new_game_state):
    outcome = submit_guess(new_game_state, "PIANO")
    assert outcome == "wrong"
    assert new_game_state["lives_remaining"] == 2

def test_third_wrong_guess_ends_game(new_game_state):
    submit_guess(new_game_state, "APPLE")
    submit_guess(new_game_state, "MOON")
    outcome = submit_guess(new_game_state, "RAIN")
    assert outcome == "out_of_lives"
    assert new_game_state["lives_remaining"] == 0
    assert new_game_state["is_game_over"] is True

def test_correct_guess_after_losing_returns_game_over(new_game_state):
    for wrong_word in ["APPLE", "MOON", "RAIN"]:
        submit_guess(new_game_state, wrong_word)
    outcome = submit_guess(new_game_state, "BASKETBALL")
    assert outcome == "game_over"

# ----------------------- game is keeping copies of board and chain -----------------------
def test_game_state_is_not_affected_by_changes_to_original_lists():
    caller_board_words = list(example_board_words)
    caller_hidden_chain = list(example_hidden_chain)
    game_state = create_new_game_state(caller_board_words, caller_hidden_chain)
 
    # Change the caller's lists after the game has been created
    caller_board_words.append("ELEPHANT")
    caller_hidden_chain[1] = "ELEPHANT"
    assert game_state["board_words"] == example_board_words
    assert game_state["hidden_chain"] == example_hidden_chain