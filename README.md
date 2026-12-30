# Phonon PL for Home Assistant

Local Polish text-to-speech for Assist. The app runs Gradium's
[Phonon 40M PL](https://huggingface.co/gradium/phonon-40m-pl) on the CPU and serves it over the Wyoming protocol.

- six voices: Karolina, Marta, Natalia, Paweł, Łukasz, Michał
- numbers, dates, times, amounts and units read out properly ("21,5°C" → "dwadzieścia jeden i pół stopnia")
- audio is streamed as it is generated
- the model is included, no Hugging Face account needed

## Installation

In the Home Assistant app store open the menu → Repositories and add:

```
https://github.com/dudzio12/ha-phonon-pl
```

Then install "Phonon PL". See the [documentation](phonon/DOCS.md) for the next steps.

## Licenses

The code is [MIT](LICENSE). The model is by Gradium, licensed under
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **non-commercial use only**.
This project is not affiliated with Gradium.

## Releasing

Raise `version` in `phonon/config.yaml` and push to `main`. To update the model, also change `phonon/model/REVISION`.
GitHub Actions downloads the model, checks that it speaks and publishes the images to GHCR. It needs an `HF_TOKEN`
secret from an account that has accepted the model's terms.
