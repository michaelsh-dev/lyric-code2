# Lyrics-as-Code — Miss You

A cinematic 3D kinetic typography project that transforms song lyrics into animated TypeScript code inside a VS Code-inspired editor.

The project renders a vertical video with lyrics appearing as if they are being typed in a 3D code editor, synchronized with the song's vocal syllables.

## Preview

- **Video format:** Vertical 9:16
- **Resolution:** 1080 × 1920
- **Frame rate:** 30 FPS
- **Visual style:** 3D VS Code-inspired editor
- **Typography:** JetBrains Mono
- **Animation:** Syllable-synchronized code typing

## Project Structure

```text
├── render.py                  # Main rendering script and visual settings
├── lyrics.json                # Lyrics, code tokens, and character timing
├── requirements.txt           # Python dependencies
├── tools/
│   ├── make_lyrics.py         # Generates lyrics.json from syllable timings
│   └── separate_vocals.py     # Optional vocal separation tool
├── audio/                     # Audio files (MP3)
├── fonts/                     # JetBrains Mono font (OFL)
└── output/                    # Rendered video and preview images
```

## Requirements

- Python 3.9+
- FFmpeg
- Dependencies listed in `requirements.txt`

Install dependencies:

```bash
pip install -r requirements.txt
```

Check Python and FFmpeg:

```bash
python --version
ffmpeg -version
```

## How to Run

### 1. Generate Lyrics Data (Optional)

If you modify syllable timings or lyric tokens in `tools/make_lyrics.py`, regenerate the JSON file:

```bash
python tools/make_lyrics.py
```

### 2. Preview Frames

Generate preview images at selected timestamps:

```bash
python render.py --png 4 9.5 14 31 36 41
```

Preview images will be saved in the `output/` directory.

### 3. Render the Full Video

```bash
python render.py
```

The rendered video will be saved as:

```text
output/miss_you_vscode_kinetic.mp4
```

### 4. Render a Specific Frame Range

```bash
python render.py --frames 0 300 --out output/part1.mp4 --no-audio
```

## Customization

### Timing Adjustment

- `TYPE_OFFSET`: Adjusts the overall typing synchronization.
  - `0.15` moves typing 0.15 seconds later.
  - `-0.15` moves typing 0.15 seconds earlier.
- `SYL_FILL`: Controls how quickly characters appear within a syllable.
- `HOLD`: Controls how long the final note is sustained.

### Lyrics and Code

Edit `tools/make_lyrics.py` to modify lyric lines, syllable onsets, and code tokens.

You can also edit character-level timing directly in `lyrics.json`.

### Visual Settings

The `PENGATURAN` section at the top of `render.py` controls:

- Font size and line height
- Syntax highlighting colors
- Character fade animation
- Camera movement and follow behavior
- Terminal timing and camera pullback
- Visual impact effects

### Using Another Song

To work with another song:

1. Replace the audio file in `audio/`.
2. Update the audio configuration (`AUDIO`, `DUR`, `BPM`, and `PH`) in `render.py`.
3. Generate new lyric timing data.
4. Render the video again.

## Timing Methodology

The lyric synchronization is based on vocal stems separated using MDX-Net.

Vocal timing is analyzed using pitch tracking and energy envelopes. Syllable onsets are then mapped to the corresponding code characters, creating the effect of lyrics being typed in synchronization with the vocals.

This is not fully automated word-level forced alignment. Some syllable onsets, especially in longer lines, are estimated and may require manual adjustment.

## Credits and Assets

- **Font:** JetBrains Mono
- **Font License:** SIL Open Font License (OFL)
- **Tools:** Python, FFmpeg, MDX-Net

## License

Specify a license before allowing others to reuse or redistribute this project.