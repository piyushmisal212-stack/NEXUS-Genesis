
from voice.engine import (
    VoiceEngine,
    BRITISH_VOICES,
    clean_for_speech,
    speech_segments
)


# ==========================================
# TEST 1: ENGINE INITIALISATION
# ==========================================

def test_voice_initialisation():

    engine = VoiceEngine()

    assert engine.tts is None

    assert engine.stt is None


# ==========================================
# TEST 2: BRITISH VOICE LIBRARY
# ==========================================

def test_british_voices_available():

    assert len(BRITISH_VOICES) == 8

    assert "Lewis" in BRITISH_VOICES

    assert "George" in BRITISH_VOICES


# ==========================================
# TEST 3: PLAIN SPEECH
# ==========================================

def test_plain_speech_text():

    assert clean_for_speech(
        "Hello Piyush."
    ) == "Hello Piyush."


# ==========================================
# TEST 4: MARKDOWN CLEANING
# ==========================================

def test_remove_markdown():

    result = clean_for_speech(
        "**Hello** Piyush."
    )

    assert result == "Hello Piyush."


# ==========================================
# TEST 5: REMOVE CODE BLOCKS
# ==========================================

def test_remove_code_blocks():

    result = clean_for_speech(
        "Here is the code.\n"
        "```python\n"
        "print('hello')\n"
        "```\n"
        "That is all."
    )

    assert "print" not in result

    assert "Here is the code." in result

    assert "That is all." in result


# ==========================================
# TEST 6: REMOVE VISUAL INSTRUCTIONS
# ==========================================

def test_remove_visual_commands():

    result = clean_for_speech(
        'Before.\n'
        '[[VISUAL:{"type":"beam_bending"}]]\n'
        'After.'
    )

    assert "[[VISUAL:" not in result

    assert "Before." in result

    assert "After." in result


# ==========================================
# TEST 7: REMOVE URLS
# ==========================================

def test_remove_urls():

    result = clean_for_speech(
        "Visit https://example.com for details."
    )

    assert "https://" not in result


# ==========================================
# TEST 8: PRESERVE LINK LABELS
# ==========================================

def test_preserve_markdown_link_label():

    result = clean_for_speech(
        "Visit [Nexus](https://example.com)."
    )

    assert result == "Visit Nexus."


# ==========================================
# TEST 9: REMOVE TABLES
# ==========================================

def test_remove_markdown_tables():

    result = clean_for_speech(
        "Results:\n"
        "| Name | Value |\n"
        "| --- | --- |\n"
        "| A | 10 |\n"
        "Finished."
    )

    assert "|" not in result

    assert "Finished." in result


# ==========================================
# TEST 10: EMPTY SPEECH
# ==========================================

def test_empty_speech_segments():

    assert speech_segments("") == []


# ==========================================
# TEST 11: SHORT SPEECH
# ==========================================

def test_short_speech_segment():

    assert speech_segments(
        "Hello. How are you?"
    ) == [
        "Hello. How are you?"
    ]


# ==========================================
# TEST 12: LONG SPEECH SEGMENTATION
# ==========================================

def test_long_speech_segmentation():

    text = (
        "Nexus is ready to assist you. "
        * 30
    ).strip()

    segments = speech_segments(
        text,
        max_chars=100
    )

    assert len(segments) > 1

    assert all(
        len(segment) <= 100
        for segment in segments
    )

    assert " ".join(segments) == text
