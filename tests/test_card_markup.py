from card_markup import to_html


def test_code_bold_italic_math_and_line_breaks():
    assert to_html("`x: (5,)`. Write **k**, *by hand*.\nUse $k = 1/\\sqrt{n}$.") == (
        "<code>x: (5,)</code>. Write <b>k</b>, <i>by hand</i>.<br>Use \\(k = 1/\\sqrt{n}\\).")


def test_stars_in_code_math_and_arithmetic_are_not_emphasis():
    assert to_html("`784 * 100 + 100 * 1`") == "<code>784 * 100 + 100 * 1</code>"
    assert to_html("$a * b * c$") == "\\(a * b * c\\)"
    assert to_html("3 * 4 and 5 * 6") == "3 * 4 and 5 * 6"
    assert to_html("a 2*3*4 product") == "a 2*3*4 product"


def test_html_characters_are_escaped_everywhere():
    assert to_html('`"c h w -> c"` & a < b, $x < y$') == '<code>"c h w -&gt; c"</code> &amp; a &lt; b, \\(x &lt; y\\)'


def test_plain_text_is_unchanged():
    assert to_html("Accuracy.") == "Accuracy."
