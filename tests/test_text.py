import pytest

from jobbot.text import contains_word, detect_language, html_to_text


@pytest.mark.parametrize("text, word, expected", [
    ("International Sales", "intern", False),
    ("Intern Sales", "intern", True),
    ("We maintain systems", "AI", False),
    ("AI-driven products", "AI", True),
    ("Werkstudent:in Data", "Werkstudent", True),
    ("Werkstudent_in Data", "Werkstudent", True),
    ("Working-Student Data", "working student", True),
    ("working_student", "working student", True),
    ("Mu\u0308nchen (81671)", "München", True),
    ("JavaScript", "Java", False),
])
def test_matches_whole_words_only(text, word, expected):
    assert contains_word(text, word) is expected


def test_html_becomes_readable_plain_text():
    html = "<h2>Tasks</h2><ul><li>Build&nbsp;<b>models</b></li><li>R&amp;D</li></ul><style>p{}</style>"
    assert html_to_text(html) == "Tasks\n- Build models\n- R&D"


@pytest.mark.parametrize("text, expected", [
    ("Du arbeitest mit uns und der Abteilung für die Kunden", "de"),
    ("You will work with the team and our customers for a year", "en"),
    ("Data Analytics", None),
])
def test_detects_language(text, expected):
    assert detect_language(text) == expected
