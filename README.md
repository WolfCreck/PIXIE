# PIXIE 🧚

A personal AI that **rebuilds itself** on request. Tell it how you want it to look, sound, act and behave — in plain words — and it rewrites its own persona and changes immediately. Runs as a local web app with an API-powered brain and fully local voice.

## What it does

- **Self-editing persona** — say *"be more sarcastic"*, *"talk slower"*, *"turn blue"*, *"never discuss politics"* and PIXIE calls its own `update_persona` tool to rewrite `persona.json`. Every reply after that reflects the change.
- **File management** — PIXIE can create, read, list and delete files in a workspace folder you choose (e.g. your Desktop). Deletions go to a recoverable `.trash` folder, never permanently erased, and the tools can never escape the workspace folder.
- **Business assistant** — PIXIE keeps customer records, sends email on your behalf (you approve each send), and builds/updates a static business website from chat.
- **Voice in, voice out** — hold the mic button, speak, get a spoken answer. STT is [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (CPU), TTS is [Piper](https://github.com/rhasspy/piper) (CPU).
- **Animated avatar** — a canvas-drawn face that lip-syncs to its own speech, colored by its current persona.
- **Memory** — important facts about you go into SQLite (FTS5) and get recalled automatically.
- **Hybrid runtime** — the LLM comes from any OpenAI-compatible API (Mistral, OpenAI, OpenRouter, or a local Ollama server for a fully-offline brain).

## Quick start

```bash
git clone https://github.com/WolfCreck/PIXIE.git
cd PIXIE
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env        # then edit: add your API key
```

Add a voice (one-time, ~60 MB):

```bash
./scripts/download_voice.sh            # default: en_US-amy-medium
./scripts/download_voice.sh en_GB-alan-medium   # or any Piper voice
```

Run it:

```bash
python run.py
# open http://127.0.0.1:8000
```

## Configuration

Everything is set through `.env` (see `.env.example`). PIXIE works with any OpenAI-compatible chat API:

| Provider | `PIXIE_LLM_BASE_URL` | `PIXIE_LLM_MODEL` |
|---|---|---|
| Mistral (default) | `https://api.mistral.ai/v1` | `mistral-small-latest` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| OpenRouter | `https://openrouter.ai/api/v1` | any model id |
| Ollama (offline) | `http://localhost:11434/v1` | `llama3.1:8b` |

With Ollama as the backend, PIXIE runs 100% offline (LLM + STT + TTS all local).

## How the self-building works

```
You: "be more sarcastic"
        │
        ▼
   LLM (API)  ──tool call──▶  update_persona("personality", "dry, sarcastic, quick-witted")
        │                              │
        ▼                              ▼
   reply + confirm              persona.json rewritten
                                       │
        next message ──▶ system prompt rebuilt from persona.json
                                       │
                         voice rate, avatar color, tone all change live
```

The persona file is plain JSON — edit it by hand, via the sidebar editor, or by just talking to PIXIE.

## Project layout

```
pixie/
  main.py       FastAPI server (chat, listen, persona, audio routes)
  llm.py        OpenAI-compatible client + tool loop (update_persona, remember, recall, file tools)
  persona.py    persona load/save + system prompt builder
  files.py      workspace-jailed file operations (list/read/write/delete with trash)
  memory.py     SQLite FTS5 memory
  stt.py        faster-whisper (lazy-loaded, CPU int8)
  tts.py        Piper subprocess wrapper
  static/       chat UI, canvas avatar with lip sync, persona editor
persona.json    PIXIE's self-edited persona (this IS its identity)
scripts/        voice downloader
```

## Letting PIXIE manage your Desktop (or any folder)

By default file tools are jailed to `data/workspace` inside the repo. To give
PIXIE your Desktop, add this to `.env` and restart:

```ini
PIXIE_WORKSPACE_DIR=C:\Users\you\Desktop
```

PIXIE can then create/edit/delete files there on request — and *only* there.
Deleted items land in a hidden `workspace/.trash` folder.

## Business mode (Phase 1)

Add your email settings to `.env` (Gmail example):

```ini
PIXIE_SMTP_HOST=smtp.gmail.com
PIXIE_SMTP_PORT=587
PIXIE_SMTP_USER=you@gmail.com
PIXIE_SMTP_PASS=<App Password — myaccount.google.com/apppasswords>
```

Then in chat:

- `"save a customer: Sara, sara@example.com, interested in the premium plan"`
- `"email Sara a friendly follow-up about her quote"` — PIXIE drafts, you confirm, she sends
- `"build me a website for my coffee shop called Roast House"` — she generates a static site in `workspace/business-site/`; upload the folder to Netlify/GitHub Pages/your host

## Roadmap (social + WhatsApp)

Posting to social platforms requires official developer approvals:

| Platform | Path | Wait time |
|---|---|---|
| Instagram / Facebook | Meta business app verification | ~1-2 weeks |
| TikTok | TikTok developer app | review varies |
| YouTube | Google Cloud OAuth project | same-day setup |
| WhatsApp | WhatsApp Business Cloud API | Meta business account |

## API reference

| Route | Method | Purpose |
|---|---|---|
| `/api/chat` | POST | `{text}` → `{reply, audio?, persona_changed?}` |
| `/api/listen` | POST | audio file → `{text}` |
| `/api/persona` | GET/PUT | read / replace the whole persona |
| `/audio/{name}` | GET | fetch a generated wav |
| `/api/health` | GET | which subsystems are available |

## Notes

- First STT use downloads the Whisper model (~460 MB for `small`); use `PIXIE_WHISPER_MODEL=base` to shrink it.
- No TTS voice installed → PIXIE replies text-only instead of failing.
- `data/` holds memory, generated audio, and voices — all gitignored.
