"""Tests for the spoken hold phrase that suppresses auto-send."""

from fluidvoice_linux.input.injector import strip_hold_prefix

PREFIXES = ["review", "draft", "hold", "just paste", "no send"]


def test_plain_text_sends():
    text, send = strip_hold_prefix("Meeting at four", PREFIXES)
    assert send is True
    assert text == "Meeting at four"


def test_review_prefix_holds_and_strips():
    text, send = strip_hold_prefix("Review: meeting at four", PREFIXES)
    assert send is False
    assert text == "meeting at four"


def test_prefix_without_punctuation():
    text, send = strip_hold_prefix("review meeting at four", PREFIXES)
    assert send is False
    assert text == "meeting at four"


def test_case_insensitive():
    text, send = strip_hold_prefix("DRAFT the email to Annette", PREFIXES)
    assert send is False
    assert text == "the email to Annette"


def test_longest_phrase_wins():
    text, send = strip_hold_prefix("just paste this one", PREFIXES)
    assert send is False
    assert text == "this one"


def test_word_boundary_respected():
    text, send = strip_hold_prefix("drafts are saved", PREFIXES)
    assert send is True
    assert text == "drafts are saved"


def test_leading_whitespace_tolerated():
    text, send = strip_hold_prefix("  hold on, one more thing", PREFIXES)
    assert send is False
    assert text == "on, one more thing"


def test_only_the_cue_means_nothing_to_paste():
    text, send = strip_hold_prefix("review", PREFIXES)
    assert send is False
    assert text == ""
