import pytest

from insertion_formatting import CaretContext, choose_plan, format_insertion


@pytest.mark.parametrize("bullet", [False, True])
def test_casual_output(bullet):
    text = 'VISIT Example.COM. Version 3.14. "Done." Ready?'
    prefix, suffix = ("- ", "\n") if bullet else ("", " ")
    result = format_insertion(
        text, choose_plan("casual", None, bullet=bullet), prefix + text + suffix
    )
    assert result == prefix + 'visit example.com version 3.14 "done" ready?' + suffix


def test_casual_mid_sentence():
    plan = choose_plan("casual", CaretContext("Try", " next"))
    assert format_insertion("NASA.", plan, "NASA. ") == " nasa"


@pytest.mark.parametrize(
    "before,after,text,replacing,wanted",
    [
        ("\u200d", "\n", "This works.", False, "This works. "),
        ("\x00", "", "That works.", False, "That works. "),
        ("a\u200db", "", "That works.", False, " that works. "),
        ("  - ", "", "This works.", False, "This works. "),
        ("  2) ", "", "This works.", False, "This works. "),
        ("Use ", " here", '"Better words."', True, '"better words"'),
        ("Use ", " here", '"Dr."', False, '"Dr."'),
        ("She said.", "", '"That works."', False, ' "That works." '),
        ("Finished!}", "", "This works.", False, " This works. "),
        ("Change ", " here", "!", False, ""),
        ("Ask ", ". Next", "Dr.", False, "Dr"),
        ("In the ", ". Next", "U.S.", False, "U.S"),
    ],
)
def test_auto_boundaries(before, after, text, replacing, wanted):
    plan = choose_plan("auto", CaretContext(before, after, selected_lowercase_word=replacing))
    assert format_insertion(text, plan, text + " ") == wanted
