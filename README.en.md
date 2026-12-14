# Decky-Sage

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

AI assistant for games on SteamOS, built for Decky Loader. It works with Gemini today; the plan is to support other models (see the roadmap).

> Decky-Sage used to be Decky-Gemi. On first run it copies the key, settings and history from the old folder.

## Screenshots

The photos were taken during the Decky-Gemi phase, before the rename.

| | |
|---|---|
| ![Chat with screenshot and answer](docs/screenshots/screenshot-01-chat-print.jpg) | ![Game shortcuts](docs/screenshots/screenshot-02-shortcuts.jpg) |
| Question with an attached screenshot and the answer in the chat | Collapsible game shortcuts and the No spoilers button |
| ![Settings questionnaire](docs/screenshots/screenshot-03-questionnaire.jpg) | ![Performance analysis](docs/screenshots/screenshot-04-performance.jpg) |
| Best settings questionnaire | Performance analysis with the game badge and fixed header |

## Features

- Chat in the quick access menu and in full screen, with the running game shown at the top.
- Questions by text, by **audio** (recorded through PipeWire/PulseAudio) and with a **screenshot** attached, which is deleted from the device after sending.
- Game shortcuts that take the screenshot for you: What is this on screen?, Where do I go now?, How do I beat this?, What is my next objective?
- **Best settings**: questionnaire (resolution, target FPS from 30 to 120, frame generation, FSR 4 mod, priority) with a suggested TDP in the answer.
- **Analyze performance**: measures CPU, GPU, temperatures, fan, power and battery for 20 s, and detects the Proton in use; Gemini points out the bottleneck and suggests the best Proton.
- Answer style (Short, Normal or Detailed) and a No spoilers mode.
- **Automatic model switch** when the quota runs out, with a notice in the chat and the option to pick another model.
- Stop and Copy buttons, plus a notification when the answer arrives with the menu closed.
- Languages: Portuguese, English and Spanish (automatic from Steam or chosen in Settings).

## Installation

1. Download the ZIP from the latest release.
2. In Decky, use **Install plugin from ZIP** and pick the file.

## API key

Get a free key at https://aistudio.google.com/apikey and paste it in **Settings → API key**. You can also import an `.ini` file from Downloads:

```
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-3.8-flash
```

On the free tier Google may use your questions to improve its products, and each model has a daily limit. Gemini's Google Search is off by default.

## Extra AIs and fallback

Use **+** in Settings to add OpenRouter and Groq (typed key or `.ini` with `OPENROUTER_API_KEY` / `GROQ_API_KEY`). On quota, errors or slowness the plugin moves to the next one, following **Fallback order**. Audio and Google Search are Gemini only; Groq is text only. On free tiers, questions and screenshots may be logged or used by the models.

## Roadmap

**Delivered**
- [x] Chat in the quick access menu and full screen; audio; screenshot; history
- [x] Game shortcuts, settings questionnaire and performance analysis
- [x] Automatic model switch and answer style
- [x] Portuguese, English and Spanish
- [x] Renamed to Decky-Sage, with data migration

**Next**
- [ ] Multi-provider structure, keeping Gemini as the default
- [x] OpenRouter and Groq with automatic fallback
- [ ] OpenAI-compatible providers, with free-tier options still to be confirmed
- [ ] Audio transcription for providers without audio input
- [ ] Automatic switching between providers when the quota runs out
- [ ] Publishing in the Decky store

**Ideas**
- [ ] Settings profiles saved per game
- [ ] Different shortcuts by game genre
- [ ] More metrics in the performance analysis, such as FPS and 1% low from the MangoHud log
- [ ] Export the chat history

## Credits

by Havok027
