from base64 import b64encode
from io import BytesIO
from threading import Lock
import re
import unicodedata
import wave

from piper_tts import PiperVoice

from settings import BACKEND_DIR


MODEL_PATH = BACKEND_DIR / "models" / "piper" / "en_US-lessac-medium.onnx"
voice = None
voice_lock = Lock()


def clean_text_for_tts(text: str) -> str:
    """
    Convert Markdown/LLM output into plain text for Piper.
    """

    if not text:
        return ""

    # Normalize unicode
    text = unicodedata.normalize("NFKC", text)

    # Remove invisible/control characters
    text = "".join(
        ch for ch in text
        if unicodedata.category(ch)[0] != "C"
    )

    # Replace headings with a pause
    text = re.sub(
        r"^\s*#{1,6}\s*(.+)$",
        r". \1. ",
        text,
        flags=re.MULTILINE,
    )

    # Remove bold
    text = re.sub(
        r"\*\*(.*?)\*\*",
        r"\1",
        text,
    )

    # Remove italics
    text = re.sub(
        r"\*(.*?)\*",
        r"\1",
        text,
    )

    # Remove underscores
    text = re.sub(
        r"__(.*?)__",
        r"\1",
        text,
    )

    text = re.sub(
        r"_(.*?)_",
        r"\1",
        text,
    )

    # Remove inline code
    text = re.sub(
        r"`(.*?)`",
        r"\1",
        text,
    )

    # Convert markdown links
    text = re.sub(
        r"\[(.*?)\]\(.*?\)",
        r"\1",
        text,
    )

    # Remove bullet points
    text = re.sub(
        r"^\s*[-*+]\s*",
        "",
        text,
        flags=re.MULTILINE,
    )

    # Remove blockquotes
    text = re.sub(
        r"^\>\s*",
        "",
        text,
        flags=re.MULTILINE,
    )

    # Convert newlines into pauses
    text = re.sub(
        r"\n+",
        ". ",
        text,
    )

    # Remove extra spaces
    text = re.sub(
        r"\s+",
        " ",
        text,
    )
    # Remove repeated punctuation
    text = re.sub(r"\.{2,}", ".", text)

    # Space after punctuation
    text = re.sub(r"([.:!?])([A-Za-z])", r"\1 \2", text)

    # Collapse whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def text_to_speech(text: str) -> str | None:
    global voice

    clean_text = clean_text_for_tts(text)
    if not clean_text:
        return None

    wav_data = BytesIO()
    with voice_lock:
        if voice is None:
            voice = PiperVoice.load(MODEL_PATH)
        with wave.open(wav_data, "wb") as wav_file:
            voice.synthesize_wav(clean_text, wav_file)

    return "data:audio/wav;base64," + b64encode(wav_data.getvalue()).decode("ascii")
