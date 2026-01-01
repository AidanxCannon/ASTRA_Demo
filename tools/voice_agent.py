"""Optional voice interface for ASTRA."""

from __future__ import annotations

from typing import Optional

try:  # pragma: no cover
    import speech_recognition as sr
    import pyttsx3
except ImportError:  # pragma: no cover
    sr = None
    pyttsx3 = None


def listen_to_user(timeout: int = 5) -> Optional[str]:
    """Capture microphone input."""
    if sr is None:
        raise RuntimeError("speech_recognition not installed.")
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        audio = recognizer.listen(source, timeout=timeout)
    return recognizer.recognize_google(audio, show_all=False)


def speak_text(text: str) -> None:
    """Speak a response aloud."""
    if pyttsx3 is None:
        raise RuntimeError("pyttsx3 not installed.")
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()


def continuous_listen_mode(trigger: str = "hey astra"):
    """Loop until trigger word detected."""
    if sr is None:
        raise RuntimeError("speech_recognition not installed.")
    recognizer = sr.Recognizer()
    mic = sr.Microphone()
    with mic as source:
        recognizer.adjust_for_ambient_noise(source)
    while True:
        with mic as source:
            audio = recognizer.listen(source)
        try:
            text = recognizer.recognize_google(audio).lower()
            if trigger in text:
                yield text
        except sr.UnknownValueError:  # pragma: no cover
            continue


__all__ = ["listen_to_user", "speak_text", "continuous_listen_mode"]
