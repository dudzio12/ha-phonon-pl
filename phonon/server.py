"""Wyoming speech server for Home Assistant: Phonon 40M in Polish, with text normalization.

The model is read from /model: https://huggingface.co/gradium/phonon-40m-pl, CC BY-NC 4.0.
Voices (Apache 2.0) are downloaded on the first start.
"""

import asyncio
from functools import partial
import logging
import os
import re
import threading
import time

import numpy as np
import ptts
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.event import Event
from wyoming.info import Attribution, Describe, Info, TtsProgram, TtsVoice
from wyoming.server import AsyncEventHandler, AsyncServer
from wyoming.tts import Synthesize, SynthesizeChunk, SynthesizeStart, SynthesizeStop, SynthesizeStopped

from normalize import normalize

LOG = logging.getLogger("phonon")
VOICES = ["Karolina", "Marta", "Natalia", "Paweł", "Łukasz", "Michał"]
VOICE = os.environ.get("VOICE", "Karolina")
THREADS = int(os.environ.get("THREADS", "2"))
LEVEL = float(os.environ.get("LEVEL", "0.16"))  # target RMS of speech
# Speech duration: negative is faster. Karolina: -0.05 = 2%, -0.13 = 5%, -0.27 = 10%, -0.5 = 16%; other voices are similar.
DURATION = float(os.environ.get("DURATION", "-0.05"))
TEMPERATURE = float(os.environ.get("TEMPERATURE", "0.3"))  # higher: more varied speech
PORT = int(os.environ.get("PORT", "10220"))
AUTHOR = Attribution(name="Gradium", url="https://gradium.ai/phonon")
SAMPLE = "Dzień dobry, w salonie jest dwadzieścia jeden stopni, a mleko jest w lodówce."

# Sentence end: punctuation, whitespace and the start of the next one; skips common abbreviations.
SENTENCE_END = re.compile(r"(?<!\bnp)(?<!\bok)(?<!\bul)(?<!\bdr)(?<!\btzw)(?<!\btzn)(?<!\bgodz)(?<!m\.in)[.!?…]+[\"”)]*\s+(?=\S)|\n+")


def level_of(wave: np.ndarray, hz: int) -> float:
    """RMS of the speech alone, without pauses."""
    window = hz // 20
    power = np.mean(wave[: wave.size // window * window].reshape(-1, window).astype(np.float64) ** 2, axis=1)
    speech = power[power > 1e-4]
    return float(np.sqrt(speech.mean())) if speech.size else LEVEL


def limit(wave: np.ndarray) -> np.ndarray:
    """Soft peak limiter; works per sample, so chunks join without clicks."""
    threshold, headroom = 0.7, 0.25
    excess = np.abs(wave) - threshold
    return np.where(excess > 0, np.sign(wave) * (threshold + headroom * np.tanh(excess / headroom)), wave)


class Speech:
    def __init__(self) -> None:
        ptts.set_num_threads(THREADS)
        self.tts = ptts.TTS("/model", lang="none", quant="q8", temperature=TEMPERATURE)
        self.tts.set_conditions({"duration_delta": DURATION})
        self.hz = self.tts.sample_rate
        self.lock = asyncio.Lock()
        # Fixed gain per voice: chunks go out at once, without waiting for the whole sentence.
        self.gain = {}
        for g in VOICES:
            self.gain[g] = float(np.clip(LEVEL / level_of(np.asarray(self.tts.synth(SAMPLE, voice=g)), self.hz), 0.5, 5))
        LOG.info("Gain: %s", {g: round(w, 2) for g, w in self.gain.items()})

    async def speak(self, text: str, voice: str):
        """Yields PCM chunks as they are generated."""
        loop, queue, stop = asyncio.get_running_loop(), asyncio.Queue(), threading.Event()

        def generate() -> None:
            error = None
            try:
                with self.tts.stream(text, voice=voice) as audio_stream:
                    for k in audio_stream:
                        if stop.is_set():
                            break
                        wave = limit(np.asarray(k) * self.gain[voice])
                        loop.call_soon_threadsafe(queue.put_nowait, (np.clip(wave, -1, 1) * 32767).astype("<i2").tobytes())
            except Exception as e:
                error = e
            loop.call_soon_threadsafe(queue.put_nowait, error)

        worker = asyncio.ensure_future(asyncio.to_thread(generate))
        try:
            while isinstance(k := await queue.get(), bytes):
                yield k
            if k is not None:
                raise k
        finally:
            stop.set()
            await worker


class Handler(AsyncEventHandler):
    def __init__(self, info: Info, speech: Speech, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.info, self.speech = info, speech
        self.streaming = self.started = False
        self.buffer, self.voice = "", VOICE

    async def handle_event(self, event: Event) -> bool:
        if Describe.is_type(event.type):
            await self.write_event(self.info.event())
        elif SynthesizeStart.is_type(event.type):
            self._begin(SynthesizeStart.from_event(event).voice)
            self.streaming = True
        elif SynthesizeChunk.is_type(event.type) and self.streaming:
            self.buffer += SynthesizeChunk.from_event(event).text
            await self._complete_sentences()
        elif SynthesizeStop.is_type(event.type) and self.streaming:
            await self._flush()
            await self.write_event(SynthesizeStopped().event())
            self.streaming = False
        elif Synthesize.is_type(event.type) and not self.streaming:
            # When streaming, HA also sends the full text for older servers.
            s = Synthesize.from_event(event)
            self._begin(s.voice)
            self.buffer = s.text
            await self._complete_sentences()
            await self._flush()
        return True

    def _begin(self, voice) -> None:
        self.buffer, self.started = "", False
        self.voice = voice.name if voice and voice.name in VOICES else VOICE

    async def _complete_sentences(self) -> None:
        while m := SENTENCE_END.search(self.buffer):
            sentence, self.buffer = self.buffer[:m.end()], self.buffer[m.end():]
            await self._say(sentence)

    async def _flush(self) -> None:
        sentence, self.buffer = self.buffer, ""
        await self._say(sentence)
        if not self.started:
            await self._start()
        await self.write_event(AudioStop().event())

    async def _start(self) -> None:
        self.started = True
        await self.write_event(AudioStart(rate=self.speech.hz, width=2, channels=1).event())

    async def _say(self, sentence: str) -> None:
        text = normalize(sentence)
        if not re.search(r"\w", text):
            return
        a, first, size_bytes = time.monotonic(), None, 0
        async with self.speech.lock:
            try:
                async for pcm in self.speech.speak(text, self.voice):
                    if first is None:
                        first = time.monotonic() - a
                    if not self.started:
                        await self._start()
                    size_bytes += len(pcm)
                    await self.write_event(AudioChunk(rate=self.speech.hz, width=2, channels=1, audio=pcm).event())
            except ConnectionError:
                raise
            except Exception:  # one bad sentence must not silence the whole reply
                LOG.exception("Could not speak: %r", text)
                return
        LOG.info("%s: first audio after %.2f s, %.2f s for %.1f s of speech, characters: %d", self.voice, first or 0,
                 time.monotonic() - a, size_bytes / 2 / self.speech.hz, len(text))


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    speech = Speech()
    info = Info(tts=[TtsProgram(
        name="phonon", attribution=AUTHOR, installed=True, description="Phonon 40M in Polish", version="40m-pl",
        supports_synthesize_streaming=True,
        voices=[TtsVoice(name=g, attribution=AUTHOR, installed=True, description=g, version="40m-pl", languages=["pl"])
                for g in VOICES],
    )])
    LOG.info("Ready, port %d", PORT)
    await AsyncServer.from_uri(f"tcp://0.0.0.0:{PORT}").run(partial(Handler, info, speech))


if __name__ == "__main__":
    asyncio.run(main())
