# YouTube Research Agent

A reusable agent skill plus optional Python helper for discovering YouTube videos, retrieving available captions, and preparing source-grounded analysis.

**Repository:** https://github.com/anandprateek705-debug/Youtube-agent-skill

## Features
- Search public YouTube videos with YouTube Data API v3.
- Retrieve public video metadata: title, channel, date, duration, description, and available statistics.
- Retrieve available caption tracks and timestamped transcript segments.
- Export a JSON research pack for AI analysis.
- Guide the host AI to create suggested chapters, summaries, study notes, Q&A, comparisons, and claim-by-claim fact checks.
- Recognize standard video, Shorts, and live URLs.

The Python helper retrieves source material. AI summaries and topic-based chapter titles are produced by the compatible host model; the helper does not claim to watch video visuals.

## Repository layout
```text
.
├── SKILL.md
├── README.md
├── youtube_agent.py
├── requirements.txt
├── .env.example
├── docs/ANALYSIS_PROMPTS.md
└── tests/test_youtube_agent.py
```

## Setup
Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### Configure search
1. Create/select a Google Cloud project.
2. Enable YouTube Data API v3.
3. Create an API key.
4. Set it as an environment variable; never commit it.

PowerShell:
```powershell
$env:YOUTUBE_API_KEY="YOUR_API_KEY"
```

macOS/Linux:
```bash
export YOUTUBE_API_KEY="YOUR_API_KEY"
```

Search uses the official API and consumes quota. Check Google's current quota limits before large searches.

### Commands
```bash
# Search
python youtube_agent.py search "beginner Python tutorial" --limit 10 --language en

# Video metadata
python youtube_agent.py inspect "https://youtu.be/VIDEO_ID"

# Captions (no Data API key required)
python youtube_agent.py transcript "VIDEO_URL" --languages en hi

# Metadata + transcript research pack
python youtube_agent.py research-pack "VIDEO_URL" --languages en hi --output research-pack.json

# Tests
python -m unittest discover -s tests -v
```

## AI analysis
Give the generated research pack to the compatible agent with the user's request. Follow [docs/ANALYSIS_PROMPTS.md](docs/ANALYSIS_PROMPTS.md). The model should read the transcript, suggest chapters at supported topic transitions, and cite transcript timestamps. It must separate creator claims from verified facts.

## Limitations
- Search and metadata require a Google Cloud API key and are subject to API quota.
- Transcript retrieval is not guaranteed; caption availability depends on video settings and YouTube access.
- The helper does not download video or audio.
- It cannot inspect visual scenes, on-screen text, or demonstrations. Use an authorized vision-capable tool or user-provided screenshots for visual analysis.
- AI synthesis requires a compatible host model; no LLM provider or key is hard-coded.
- YouTube and third-party library behavior can change; update dependencies deliberately.

## Security
Never commit API keys or credentials. Do not use cookies or session tokens to bypass access controls. See [SKILL.md](SKILL.md) for full operating rules.
