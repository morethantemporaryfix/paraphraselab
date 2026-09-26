from engine.paraphraser import Paraphraser

ENGINE = Paraphraser()

def run(text, style="academic", strength="standard"):
    return ENGINE.paraphrase(
        text=text,
        style=style,
        strength=strength,
        preserve_citations=True,
        preserve_quotes=True,
    )

def test_core_academic_template():
    r = run("The findings indicate that organisational culture has a significant influence on employee performance.")
    assert r["paraphrase"] == "The results suggest that organisational culture has a substantial effect on employee performance."

def test_second_template():
    r = run("The company needs to improve its processes to get better results.")
    assert r["paraphrase"] == "The company needs to enhance its processes to achieve better outcomes."

def test_citation_preserved():
    text = "Smith (2024) argues that organisational resilience is becoming increasingly important for businesses."
    r = run(text)
    assert "Smith (2024)" in r["paraphrase"]
    assert "contends" in r["paraphrase"]
    assert "significant" in r["paraphrase"]

def test_quote_preserved():
    text = 'Smith argues that "organisations must adapt to survive" in highly uncertain markets.'
    r = run(text)
    assert '"organisations must adapt to survive"' in r["paraphrase"]
    assert "contends" in r["paraphrase"]

def test_concise_rules():
    text = "In order to improve organisational performance, managers are able to make use of effective systems and processes."
    r = run(text, style="concise")
    assert r["paraphrase"] == "To improve organisational performance, managers can use effective systems and processes."

def test_paragraph_processing():
    text = (
        "The company needs to improve its processes to get better results. "
        "The findings indicate that organisational culture has a significant influence on employee performance."
    )
    r = run(text)
    assert r["sentence_count"] == 2
    assert "enhance" in r["paraphrase"]
    assert "substantial effect" in r["paraphrase"]

def test_word_finder_academic():
    r = ENGINE.word_finder("important", style="academic", context="This is an important finding.")
    words = {item["word"].lower() for item in r["candidates"]}
    assert "significant" in words

def test_no_known_wordnet_regressions():
    bad = ["party", "finish", "groceries", "lines", "operation", "operations", "schemes", "unsure"]
    r = run("The company operates in uncertain markets and has a strong organisational culture.")
    lowered = r["paraphrase"].lower()
    assert not any(word in lowered for word in bad)


def test_context_safety_does_not_create_decisions():
    r = run("Managers use data to make decisions.")
    assert "employ" in r["paraphrase"]
    assert "make decisions" in r["paraphrase"]
    assert "create decisions" not in r["paraphrase"]


def test_context_safety_does_not_turn_results_into_proposals():
    r = run("The results suggest that the new policy improved retention.")
    lowered = r["paraphrase"].lower()
    assert "results propose" not in lowered
    assert "results suggest" in lowered


def test_verb_influence_is_not_rewritten_as_effect():
    r = run("The policy influences employee behaviour.")
    lowered = r["paraphrase"].lower()
    assert "effects employee" not in lowered
    assert "influences employee" in lowered


def test_numbers_and_urls_are_preserved():
    text = "The study found a 23% increase in retention in 2025. See https://example.com/report for details."
    r = run(text)
    assert "23%" in r["paraphrase"]
    assert "2025" in r["paraphrase"]
    assert "https://example.com/report" in r["paraphrase"]


def test_quoted_text_is_preserved_in_complex_sentence():
    text = 'The researchers argue that "the results require further analysis", particularly in large organisations.'
    r = run(text)
    assert '"the results require further analysis"' in r["paraphrase"]
    assert "contend" in r["paraphrase"]


def test_light_strength_is_conservative():
    text = "The company needs to improve its processes to get better results."
    r = run(text, strength="light")
    assert r["paraphrase"] == text


def test_clear_style_simplifies_without_academic_escalation():
    text = "The findings demonstrate that numerous organisations utilise complex systems."
    r = run(text, style="clear")
    lowered = r["paraphrase"].lower()
    assert "show" in lowered
    assert "many" in lowered
    assert "use" in lowered


def test_strong_mode_still_preserves_core_content_words():
    text = "The company operates in uncertain markets and has a strong organisational culture."
    r = run(text, strength="strong")
    lowered = r["paraphrase"].lower()
    assert "company" in lowered
    assert "uncertain" in lowered
    assert "markets" in lowered
    assert "organisational" in lowered
    assert "culture" in lowered
