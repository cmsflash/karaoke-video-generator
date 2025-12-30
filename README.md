# Karaoke Video Generator

Generate karaoke-style videos with animated lyrics overlay from YouTube videos.

## Features

- **Pixel-level progressive highlighting**: Current lyrics are highlighted with blue color that progresses from left to right at the pixel level (not character-by-character)
- **Dual-line display**: Two sentences displayed simultaneously (odd sentences on top, even on bottom)
- **Countdown animation**: 4-dot countdown for long gaps (>10 seconds)
- **Serif Chinese font support**: Uses Noto Serif CJK SC (similar to 宋体/SimSun)
- **Accurate timing**: Supports gaps between sentences with proper timestamp handling

## Requirements

### System Dependencies

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y ffmpeg

# For video download
pip install yt-dlp

# For vocal separation (optional)
pip install vocal-remover
```

### Python Dependencies

```bash
pip install -r requirements.txt
```

## Installation

```bash
git clone https://github.com/yourusername/karaoke-video-generator.git
cd karaoke-video-generator
pip install -r requirements.txt
```

## Usage

### Quick Start

```bash
# 1. Process a YouTube video
python video_processor.py "https://www.youtube.com/watch?v=VIDEO_ID" -o ./my_project

# 2. Create/edit the SRT file with correct lyrics and timestamps
# (Edit ./my_project/transcription.srt or create your own)

# 3. Generate the karaoke video
python karaoke_generator.py \
    --background ./my_project/background_frame.png \
    --srt ./my_project/lyrics.srt \
    --audio ./my_project/separated/accompaniment.wav \
    --output ./my_project/karaoke_video.mp4
```

### Detailed Workflow

#### Step 1: Download and Process Video

```bash
python video_processor.py "https://www.youtube.com/watch?v=VIDEO_ID" -o ./output
```

This will:
- Download the video at highest quality (up to 1080p)
- Extract a background frame (1 second before video end)
- Separate video and audio tracks
- Separate vocals from accompaniment (if vocal-remover is installed)

#### Step 2: Prepare SRT Subtitle File

Create an SRT file with accurate timestamps. The format should be:

```srt
1
00:00:22,820 --> 00:00:28,100
First line of lyrics

2
00:00:28,100 --> 00:00:34,400
Second line of lyrics

3
00:00:34,400 --> 00:00:38,000
Third line of lyrics
```

**Important**: Each sentence should have accurate start AND end times. Gaps between sentences are supported and will be handled correctly.

#### Step 3: Generate Karaoke Video

```bash
python karaoke_generator.py \
    --background ./output/background_frame.png \
    --srt ./output/lyrics.srt \
    --audio ./output/separated/accompaniment.wav \
    --output ./output/karaoke_video.mp4
```

## Configuration

### Video Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `fps` | 30 | Frames per second |
| `video_width` | 1920 | Output video width |
| `video_height` | 1080 | Output video height |

### Font Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `font_size` | 82 | Font size in pixels (1.7x base) |
| Font family | Noto Serif CJK SC | Serif Chinese font |

### Layout Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `bottom_margin` | 100px | Distance from bottom edge |
| `vertical_offset` | 33px | Additional upward offset (0.4x font size) |
| `line_spacing` | 107px | Space between rows (1.3x font size) |
| `indent_chars` | 8 | Bottom row indentation (characters) |

### Timing Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `countdown_gap_threshold` | 10s | Minimum gap to show countdown |
| `countdown_duration` | 4s | Countdown animation duration |
| `gap_linger_duration` | 2s | Keep lyrics visible after section ends |

### Colors

| Element | Color | RGB |
|---------|-------|-----|
| Current text (highlighted) | Blue | (0, 150, 255) |
| Next text | White | (255, 255, 255) |
| Shadow | Black | (0, 0, 0) |

## Display Logic

### Row Assignment

- **TOP row**: Odd-numbered sentences (1st, 3rd, 5th, ...) - no indentation
- **BOTTOM row**: Even-numbered sentences (2nd, 4th, 6th, ...) - 8-character indentation

### Sentence Replacement

1. When sentence N ends, it is replaced by sentence N+2 (same row)
2. Sentence N+1 stays in its position
3. No sentence ever moves between rows

### Gap Handling (gaps > 10 seconds)

1. Keep both fully-highlighted sentences visible for 2 seconds
2. Clear screen (show only background)
3. At 4 seconds before next sentence, show countdown + upcoming sentences

### Countdown Dots

- Position: Left of the top sentence
- Size: 0.5 character width diameter
- Animation: Disappear left to right (4→3→2→1→0)

## Common Pitfalls

### 1. Blue Progress Per-Character Instead of Per-Pixel
**Wrong**: Color whole characters blue based on progress  
**Right**: Use numpy array masking to combine blue/white at exact pixel boundary

### 2. Sentence Movement Between Rows
**Wrong**: Move "next" sentence up when it becomes active  
**Right**: Sentences never move. Odd always top, even always bottom.

### 3. Continuous Timestamps Without Gaps
**Wrong**: Set end time = next start time  
**Right**: Each sentence has independent start/end times

### 4. Countdown Dots Overlapping Lyrics
**Wrong**: Place dots on separate row above lyrics  
**Right**: Place dots to the LEFT of the first sentence

### 5. Text Cut Off at Bottom
**Wrong**: Using only bottom_margin  
**Right**: Add vertical offset (0.4x font size)

### 6. Wrong Font Type
**Wrong**: Sans-serif font  
**Right**: Serif font (Noto Serif CJK SC / 宋体)

### 7. Replacing Sentence at Wrong Time
**Wrong**: Replace when next sentence starts  
**Right**: Replace when current sentence ends

## License

MIT License

## Acknowledgments

- Generated with assistance from Manus AI
- Uses [yt-dlp](https://github.com/yt-dlp/yt-dlp) for video download
- Uses [vocal-remover](https://github.com/tsurumeso/vocal-remover) for audio separation
