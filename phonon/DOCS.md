# Phonon PL

Polish speech for Assist: Gradium's Phonon 40M model, with numbers, dates, times, amounts and units read out properly.

## Requirements

- An x86_64 CPU with AVX2, FMA and F16C (Intel Haswell or newer), or 64-bit ARM.
- Internet access for the installation and the first start, which downloads the voices.

## Installation

1. Add the repository `https://github.com/dudzio12/ha-phonon-pl` in the app store and install "Phonon PL".
2. Start the app.
3. In Settings → Devices & services add the discovered Wyoming integration, then select "phonon" in your voice assistant.

If the integration is not discovered, add Wyoming Protocol manually. The hostname is shown on the app page, the port is `10220`.

## Using your own model files

The model is part of the image and is updated with the app. To use another version, put at least `config.json`,
`tokenizer.json` and `model.q8.gguf` directly in this app's folder in `app_configs` (its name ends with `_phonon`)
and restart the app.

## Speed

After each sentence the log shows, for example, `first audio after 0.20 s, 1.50 s for 3.0 s of speech`.
The second number should be smaller than the third. If it is not, try a different number of threads.

## Privacy

Speech is generated locally. The log records sentence lengths, and the text only when a sentence could not be spoken.

## Licenses

- App code: MIT.
- Phonon 40M PL model by Gradium: CC BY-NC 4.0, non-commercial use only. Unmodified copy of
  https://huggingface.co/gradium/phonon-40m-pl.
- `gradium/phonon-voices`: Apache 2.0, downloaded on the first start.
