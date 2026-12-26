"""Microphone to text."""


def listen() -> str | None:
    """Return the spoken sentence, or None if nothing was understood."""
    import speech_recognition as sr

    recogniser = sr.Recognizer()
    with sr.Microphone() as source:
        recogniser.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recogniser.listen(source, timeout=8, phrase_time_limit=10)
        except sr.WaitTimeoutError:
            return None
    try:
        return recogniser.recognize_google(audio, language="en-IN")
    except sr.UnknownValueError:
        return None
