# Narration Tool

Turn any markdown or text file into narrated audio with one command.

```
python narrate.py sample.md -o story.mp3
```

```
Input: sample.md (2,014 characters)
Processing 1 chunk(s)...
  [1/1] Synthesizing (2,014 chars)...
Output: story.mp3 (1m 52s)
Credits used: ~2,014 characters
```

## Sample Output

Hear what the tool produces from [`sample.md`](sample.md) (a short story, ~2,000 characters):

**[sample.mp3](https://github.com/HenryLabsConsulting/narration-tool-public/releases/download/v1.0/sample.mp3)** — narrated by the default George voice (~1m 52s)

## What It Does

1. Reads a `.md` or `.txt` file
2. Strips markdown formatting (headers, links, bold, tables, code blocks) down to clean prose
3. Splits long texts into chunks at sentence boundaries (for API limits)
4. Sends each chunk to ElevenLabs for text-to-speech synthesis
5. Concatenates chunks with natural pauses
6. Outputs a single `.mp3` or `.wav` file

## Setup

### Prerequisites

- Python 3.10+
- [ffmpeg](https://ffmpeg.org/download.html) (required by pydub for audio processing)
- [ElevenLabs account](https://elevenlabs.io) (free tier gives 10,000 characters/month)

### Install

```bash
git clone https://github.com/HenryLabsConsulting/narration-tool-public.git
cd narration-tool-public
pip install -r requirements.txt
cp .env.example .env
```

Add your ElevenLabs API key to `.env`:

```
ELEVENLABS_API_KEY=your_api_key_here
```

### Run

```bash
# Basic usage — outputs mp3
python narrate.py sample.md -o story.mp3

# Output as wav
python narrate.py document.txt -o output.wav

# Use a different ElevenLabs voice
python narrate.py notes.md -o notes.mp3 -v <voice_id>
```

## Choosing a Voice

The default voice is **George** — a warm British narrator. You can use any voice from the [ElevenLabs Voice Library](https://elevenlabs.io/voice-library):

1. Browse voices at elevenlabs.io
2. Add one to "My Voices"
3. Copy the Voice ID from the voice settings
4. Pass it with `-v`:

```bash
python narrate.py script.md -o output.mp3 -v JBFqnCBsd6RMkjVDRZzb
```

## How It Handles Markdown

The tool intelligently strips markdown syntax before narration:

| Markdown Element | What Happens |
|---|---|
| `# Headers` | Text kept, `#` symbols removed |
| `**bold**` / `*italic*` | Formatting removed, text kept |
| `[links](url)` | Link text kept, URL removed |
| `![images](url)` | Removed entirely |
| `` `code` `` / ` ```blocks``` ` | Removed entirely |
| `> blockquotes` | Text kept, `>` removed |
| `- bullet lists` | Text kept, bullets removed |
| `| tables |` | Removed entirely |
| YAML front matter | Removed entirely |

This means you can point it at any markdown document — blog posts, notes, documentation, stories — and get clean narration without manual cleanup.

## Cost

ElevenLabs pricing is based on characters:

| Content | ~Characters | ~Cost (Starter plan) |
|---|---|---|
| 1-page memo | 2,000 | $0.10 |
| Blog post | 5,000 | $0.25 |
| Short story | 10,000 | $0.50 |
| Long article | 20,000 | $1.00 |

Free tier: 10,000 characters/month. Starter plan ($5/mo): 30,000 characters/month.

## License

MIT
