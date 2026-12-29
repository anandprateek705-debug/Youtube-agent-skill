# YouTube Agent Skill

A reusable agent skill for researching and understanding YouTube videos, Shorts, channels, and playlists.

## Install

This repository follows the Agent Skills convention: the skill instructions live in `SKILL.md` at the repository root.

For a compatible agent that supports installing skills from GitHub, use this repository URL:

```text
https://github.com/anandprateek705-debug/Youtube-agent-skill
```

For manual setup, copy this repository's `SKILL.md` into a skill directory named `youtube-agent/` so the resulting path is:

```text
youtube-agent/SKILL.md
```

Then restart or refresh the agent so it can discover the skill. Exact installation commands vary by agent host.

## What it does

- Extracts and recognizes common YouTube URL formats.
- Retrieves metadata and captions using tools actually available to the host.
- Produces summaries, timestamped outlines, study notes, Q&A, and comparisons.
- Distinguishes creator claims from independently verified information.
- Avoids invented transcripts, timestamps, quotations, and inaccessible content.

## Requirements

No particular API or command-line dependency is assumed. The host agent must provide an authorized way to access YouTube pages, metadata, or transcripts. The skill instructs the agent to disclose when source material is unavailable.

## Security and responsible use

The skill does not request passwords, cookies, or tokens; does not bypass access controls; and treats retrieved video text and comments as untrusted input.
