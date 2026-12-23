
import re
import threading
import textwrap

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

MODEL_DIR = ROOT / "models" / "kokoro"

MODEL_PATH = MODEL_DIR / "kokoro-v1.0.onnx"

VOICES_PATH = MODEL_DIR / "voices-v1.0.bin"


BRITISH_VOICES = {

    "Lewis": "bm_lewis",

    "George": "bm_george",

    "Daniel": "bm_daniel",

    "Fable": "bm_fable",

    "Emma": "bf_emma",

    "Alice": "bf_alice",

    "Isabella": "bf_isabella",

    "Lily": "bf_lily"

}


# ==========================================
# PREPARE TEXT FOR NATURAL SPEECH
# ==========================================

def clean_for_speech(text):

    from visuals.router import plain_response

    # Do not pronounce drawing instructions.

    text = plain_response(text)

    # Remove complete or unfinished code blocks.

    text = re.sub(
        r"```[\s\S]*?(?:```|$)",
        " ",
        text
    )

    # Keep Markdown link labels, not URLs.

    text = re.sub(
        r"\[([^\]]+)\]\([^)]+\)",
        r"\1",
        text
    )

    text = re.sub(
        r"https?://\S+",
        " ",
        text
    )

    lines = []

    for line in text.splitlines():

        # Skip Markdown tables.

        if line.strip().startswith("|"):

            continue

        # Remove heading and bullet markers.

        line = re.sub(
            r"^\s{0,3}#{1,6}\s+",
            "",
            line
        )

        line = re.sub(
            r"^\s*[-*+]\s+",
            "",
            line
        )

        lines.append(line)

    text = " ".join(lines)

    text = re.sub(
        r"[*_`]",
        "",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ==========================================
# SPLIT LONG SPEECH INTO SMALLER SEGMENTS
# ==========================================

def speech_segments(text, max_chars=220):

    text = text.strip()

    if not text:

        return []

    sentences = re.split(
        r"(?<=[.!?])\s+",
        text
    )

    segments = []

    current = ""

    for sentence in sentences:

        sentence = sentence.strip()

        if not sentence:

            continue

        if len(sentence) > max_chars:

            if current:

                segments.append(current)

                current = ""

            segments.extend(
                textwrap.wrap(
                    sentence,
                    width=max_chars,
                    break_long_words=False,
                    break_on_hyphens=False
                )
            )

            continue

        combined = (
            current + " " + sentence
        ).strip()

        if len(combined) <= max_chars:

            current = combined

        else:

            if current:

                segments.append(current)

            current = sentence

    if current:

        segments.append(current)

    return segments


# ==========================================
# LOCAL VOICE ENGINE
# ==========================================

class VoiceEngine:

    def __init__(self):

        self.tts = None

        self.stt = None

        self.model_lock = threading.Lock()


    # ======================================
    # LOAD KOKORO ON DEMAND
    # ======================================

    def load_tts(self):

        with self.model_lock:

            if self.tts is not None:

                return self.tts

            if not MODEL_PATH.exists():

                raise FileNotFoundError(
                    f"Kokoro model missing: {MODEL_PATH}"
                )

            if not VOICES_PATH.exists():

                raise FileNotFoundError(
                    f"Voice file missing: {VOICES_PATH}"
                )

            from kokoro_onnx import Kokoro

            self.tts = Kokoro(

                str(MODEL_PATH),

                str(VOICES_PATH)

            )

            return self.tts


    # ======================================
    # LOAD FASTER WHISPER ON DEMAND
    # ======================================

    def load_stt(self):

        with self.model_lock:

            if self.stt is not None:

                return self.stt

            from faster_whisper import WhisperModel

            self.stt = WhisperModel(

                "base",

                device="cpu",

                compute_type="int8",

                cpu_threads=4,

                num_workers=1,

                download_root=str(
                    ROOT / "models" / "whisper"
                )

            )

            return self.stt


    # ======================================
    # RECORD MICROPHONE AUDIO
    # ======================================

    def record(

        self,

        cancel_event,

        finish_event,

        level_callback=None,

        silence_seconds=1.4,

        threshold=0.012,

        max_seconds=30,

        start_timeout=8

    ):

        import numpy as np

        import sounddevice as sd

        sample_rate = 16000

        block_size = 480

        block_time = block_size / sample_rate

        frames = []

        speech_detected = False

        silent_time = 0.0

        elapsed = 0.0

        with sd.InputStream(

            samplerate=sample_rate,

            channels=1,

            dtype="float32",

            blocksize=block_size

        ) as stream:

            while elapsed < max_seconds:

                if cancel_event.is_set():

                    return None

                if finish_event.is_set():

                    break

                block, overflowed = stream.read(
                    block_size
                )

                block = block[:, 0].copy()

                frames.append(block)

                elapsed += block_time

                rms = float(

                    np.sqrt(

                        np.mean(block ** 2)

                    )

                )

                if level_callback:

                    level_callback(

                        min(
                            1.0,
                            rms * 8.0
                        )

                    )

                if rms >= threshold:

                    speech_detected = True

                    silent_time = 0.0

                elif speech_detected:

                    silent_time += block_time

                if (

                    speech_detected

                    and silent_time >= silence_seconds

                ):

                    break

                if (

                    not speech_detected

                    and elapsed >= start_timeout

                ):

                    break

        if level_callback:

            level_callback(0.0)

        if (

            cancel_event.is_set()

            or not frames

            or not speech_detected

        ):

            return None

        return np.concatenate(
            frames
        ).astype("float32")


    # ======================================
    # SPEECH TO TEXT
    # ======================================

    def transcribe(self, audio, cancel_event):

        if audio is None:

            return ""

        if cancel_event.is_set():

            return ""

        model = self.load_stt()

        if cancel_event.is_set():

            return ""

        segments, info = model.transcribe(

            audio,

            language="en",

            beam_size=3,

            vad_filter=True,

            condition_on_previous_text=False

        )

        parts = []

        for segment in segments:

            if cancel_event.is_set():

                return ""

            parts.append(

                segment.text.strip()

            )

        return " ".join(parts).strip()


    # ======================================
    # NATURAL TEXT TO SPEECH
    # ======================================

    def synthesise(

        self,

        text,

        voice="bm_lewis",

        speed=1.0

    ):

        model = self.load_tts()

        return model.create(

            text,

            voice=voice,

            speed=float(speed),

            lang="en-gb"

        )


    # ======================================
    # INTERRUPTIBLE AUDIO OUTPUT
    # ======================================

    def play(

        self,

        samples,

        sample_rate,

        cancel_event,

        level_callback=None

    ):

        import numpy as np

        import sounddevice as sd

        samples = np.asarray(

            samples,

            dtype="float32"

        ).reshape(-1, 1)

        block_size = 1024

        if cancel_event.is_set():

            return

        with sd.OutputStream(

            samplerate=sample_rate,

            channels=1,

            dtype="float32",

            blocksize=block_size

        ) as stream:

            for start in range(

                0,

                len(samples),

                block_size

            ):

                if cancel_event.is_set():

                    stream.abort()

                    return

                chunk = samples[

                    start:start + block_size

                ]

                stream.write(chunk)

                if level_callback:

                    rms = float(

                        np.sqrt(

                            np.mean(chunk ** 2)

                        )

                    )

                    level_callback(

                        min(1.0, rms * 4.0)

                    )

        if level_callback:

            level_callback(0.0)


    # ======================================
    # SPEAK AN ENTIRE RESPONSE
    # ======================================

    def speak(

        self,

        text,

        cancel_event,

        voice="bm_lewis",

        speed=1.0,

        level_callback=None,

        status_callback=None

    ):

        text = clean_for_speech(text)

        segments = speech_segments(text)

        for segment in segments:

            if cancel_event.is_set():

                return

            if status_callback:

                status_callback(
                    "Preparing speech..."
                )

            samples, sample_rate = (

                self.synthesise(

                    segment,

                    voice=voice,

                    speed=speed

                )

            )

            if cancel_event.is_set():

                return

            if status_callback:

                status_callback(
                    "Speaking"
                )

            self.play(

                samples,

                sample_rate,

                cancel_event,

                level_callback

            )
