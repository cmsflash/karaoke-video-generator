#!/usr/bin/env python3
"""
Karaoke Video Generator

Creates karaoke-style videos with animated lyrics overlay from YouTube videos.

Features:
- Pixel-level progressive blue highlighting for current lyrics
- Odd/even sentence positioning (odd on top, even on bottom)
- Countdown dots for long gaps (>10s)
- Serif Chinese font support (Noto Serif CJK SC / 宋体)

Author: Generated with assistance from Manus AI
License: MIT
"""

import re
import os
import argparse
from PIL import Image, ImageDraw, ImageFont
import subprocess
import shutil
from tqdm import tqdm
import numpy as np


# Default settings
DEFAULT_CONFIG = {
    # Video settings
    'fps': 30,
    'video_width': 1920,
    'video_height': 1080,
    
    # Font settings
    'font_size': 82,  # 1.7x base size of 48
    'font_paths': [
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Medium.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ],
    
    # Layout settings
    'bottom_margin': 100,
    'vertical_offset_factor': 0.4,  # Move up by 0.4x font size
    'line_spacing_factor': 1.3,  # Line spacing = 1.3x font size
    'indent_chars': 8,  # Bottom row indentation in characters
    
    # Colors (RGB)
    'color_white': (255, 255, 255),
    'color_blue': (0, 150, 255),
    'color_shadow': (0, 0, 0),
    'shadow_offset': 3,
    
    # Timing settings
    'countdown_gap_threshold': 10.0,  # Show countdown for gaps > 10s
    'countdown_duration': 4.0,  # Countdown lasts 4 seconds
    'gap_linger_duration': 2.0,  # Keep fully-blued sentences for 2s after gap starts
    
    # Dot settings
    'dot_diameter_factor': 0.5,  # Dot diameter = 0.5x font size
}


class KaraokeGenerator:
    """Generate karaoke-style videos with animated lyrics."""
    
    def __init__(self, config=None):
        """Initialize with configuration."""
        self.config = DEFAULT_CONFIG.copy()
        if config:
            self.config.update(config)
        
        self.font = None
        self.background = None
        self.subtitles = []
        self.audio_duration = 0
    
    def load_font(self):
        """Load a serif Chinese font."""
        for font_path in self.config['font_paths']:
            if os.path.exists(font_path):
                try:
                    self.font = ImageFont.truetype(font_path, self.config['font_size'])
                    print(f"Font loaded: {font_path}")
                    return
                except Exception as e:
                    continue
        
        print("Warning: Using default font")
        self.font = ImageFont.load_default()
    
    def load_background(self, image_path):
        """Load background image."""
        self.background = Image.open(image_path).convert('RGB')
        self.background = self.background.resize(
            (self.config['video_width'], self.config['video_height']),
            Image.Resampling.LANCZOS
        )
        print(f"Background loaded: {image_path}")
    
    def parse_srt(self, srt_path):
        """Parse SRT file and return list of subtitle entries."""
        with open(srt_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        blocks = re.split(r'\n\n+', content.strip())
        
        self.subtitles = []
        for block in blocks:
            lines = block.strip().split('\n')
            if len(lines) >= 3:
                try:
                    index = int(lines[0])
                except:
                    continue
                
                time_pattern = r'(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})'
                time_match = re.match(time_pattern, lines[1])
                if time_match:
                    start_h, start_m, start_s, start_ms = map(int, time_match.groups()[:4])
                    end_h, end_m, end_s, end_ms = map(int, time_match.groups()[4:])
                    
                    start_time = start_h * 3600 + start_m * 60 + start_s + start_ms / 1000
                    end_time = end_h * 3600 + end_m * 60 + end_s + end_ms / 1000
                    
                    text = ' '.join(lines[2:])
                    
                    self.subtitles.append({
                        'index': index,
                        'start': start_time,
                        'end': end_time,
                        'text': text
                    })
        
        print(f"Loaded {len(self.subtitles)} subtitle entries")
        return self.subtitles
    
    def get_audio_duration(self, audio_path):
        """Get audio duration using ffprobe."""
        cmd = [
            'ffprobe', '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            audio_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.audio_duration = float(result.stdout.strip())
        print(f"Audio duration: {self.audio_duration:.2f}s")
        return self.audio_duration
    
    def _draw_text_with_shadow(self, draw, position, text, fill):
        """Draw text with shadow for better visibility."""
        x, y = position
        offset = self.config['shadow_offset']
        shadow_color = self.config['color_shadow']
        
        draw.text((x + offset, y + offset), text, font=self.font, fill=shadow_color)
        draw.text((x, y), text, font=self.font, fill=fill)
    
    def _draw_countdown_dots(self, draw, position, num_dots):
        """
        Draw countdown dots to the LEFT of the text.
        Dots disappear from LEFT to RIGHT.
        """
        x, y = position
        font_size = self.config['font_size']
        dot_diameter = int(font_size * self.config['dot_diameter_factor'])
        char_width = font_size
        offset = self.config['shadow_offset']
        shadow_color = self.config['color_shadow']
        white = self.config['color_white']
        
        max_dots = 4
        for i in range(num_dots):
            dot_pos = max_dots - num_dots + i
            dot_x = x + dot_pos * char_width
            dot_y = y + (font_size - dot_diameter) // 2
            
            # Shadow
            draw.ellipse([
                dot_x + offset, dot_y + offset,
                dot_x + dot_diameter + offset, dot_y + dot_diameter + offset
            ], fill=shadow_color)
            # Dot
            draw.ellipse([
                dot_x, dot_y,
                dot_x + dot_diameter, dot_y + dot_diameter
            ], fill=white)
    
    def _draw_progressive_text(self, frame, position, text, progress):
        """Draw text with pixel-level progressive blue highlighting."""
        x, y = position
        
        bbox = self.font.getbbox(text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        if text_width == 0:
            return
        
        offset = self.config['shadow_offset']
        padding = offset + 5
        temp_width = text_width + padding * 2
        temp_height = text_height + padding * 2
        
        text_offset_x = padding
        text_offset_y = padding - bbox[1]
        
        white = self.config['color_white']
        blue = self.config['color_blue']
        shadow = self.config['color_shadow']
        
        # Create white text image
        white_img = Image.new('RGBA', (temp_width, temp_height), (0, 0, 0, 0))
        white_draw = ImageDraw.Draw(white_img)
        white_draw.text((text_offset_x + offset, text_offset_y + offset),
                        text, font=self.font, fill=(*shadow, 255))
        white_draw.text((text_offset_x, text_offset_y),
                        text, font=self.font, fill=(*white, 255))
        
        # Create blue text image
        blue_img = Image.new('RGBA', (temp_width, temp_height), (0, 0, 0, 0))
        blue_draw = ImageDraw.Draw(blue_img)
        blue_draw.text((text_offset_x + offset, text_offset_y + offset),
                       text, font=self.font, fill=(*shadow, 255))
        blue_draw.text((text_offset_x, text_offset_y),
                       text, font=self.font, fill=(*blue, 255))
        
        # Combine at pixel level
        blue_pixel_width = int(text_width * progress)
        split_x = padding + blue_pixel_width
        
        white_arr = np.array(white_img)
        blue_arr = np.array(blue_img)
        result_arr = np.zeros_like(white_arr)
        
        if split_x > 0:
            result_arr[:, :split_x] = blue_arr[:, :split_x]
        if split_x < temp_width:
            result_arr[:, split_x:] = white_arr[:, split_x:]
        
        result_img = Image.fromarray(result_arr, 'RGBA')
        
        paste_x = x - padding
        paste_y = y - padding + bbox[1]
        
        if paste_x < 0:
            result_img = result_img.crop((-paste_x, 0, result_img.width, result_img.height))
            paste_x = 0
        if paste_y < 0:
            result_img = result_img.crop((0, -paste_y, result_img.width, result_img.height))
            paste_y = 0
        
        frame.paste(result_img, (paste_x, paste_y), result_img)
    
    def _get_display_state(self, current_time):
        """Determine what to display at the current time."""
        result = {
            'top_text': None,
            'top_progress': None,
            'bottom_text': None,
            'bottom_progress': None,
            'countdown_dots': None
        }
        
        if not self.subtitles:
            return result
        
        threshold = self.config['countdown_gap_threshold']
        countdown_dur = self.config['countdown_duration']
        linger_dur = self.config['gap_linger_duration']
        
        # Find section boundaries (sections separated by >threshold gaps)
        sections = []
        section_start = 0
        for i in range(len(self.subtitles)):
            if i == len(self.subtitles) - 1:
                sections.append((section_start, i,
                                self.subtitles[section_start]['start'],
                                self.subtitles[i]['end']))
            else:
                gap = self.subtitles[i + 1]['start'] - self.subtitles[i]['end']
                if gap > threshold:
                    sections.append((section_start, i,
                                    self.subtitles[section_start]['start'],
                                    self.subtitles[i]['end']))
                    section_start = i + 1
        
        # Find current section
        current_section = None
        for sec_idx, (start_idx, end_idx, sec_start, sec_end) in enumerate(sections):
            countdown_start = sec_start - countdown_dur
            linger_end = sec_end + linger_dur
            
            if countdown_start <= current_time <= linger_end:
                current_section = (start_idx, end_idx, sec_start, sec_end, sec_idx)
                break
            elif current_time < countdown_start:
                break
        
        if current_section is None:
            return result
        
        start_idx, end_idx, sec_start, sec_end, sec_idx = current_section
        
        # Countdown period
        if current_time < sec_start:
            time_until_start = sec_start - current_time
            if time_until_start <= countdown_dur:
                num_dots = min(4, max(1, int(time_until_start) + 1))
                result['countdown_dots'] = num_dots
                
                if start_idx < len(self.subtitles):
                    result['top_text'] = self.subtitles[start_idx]['text']
                    result['top_progress'] = None
                if start_idx + 1 <= end_idx:
                    result['bottom_text'] = self.subtitles[start_idx + 1]['text']
                    result['bottom_progress'] = None
            return result
        
        # Linger period
        if current_time > sec_end:
            time_since_end = current_time - sec_end
            if time_since_end <= linger_dur:
                last_odd_idx = None
                last_even_idx = None
                for i in range(start_idx, end_idx + 1):
                    rel_idx = i - start_idx
                    if rel_idx % 2 == 0:
                        last_odd_idx = i
                    else:
                        last_even_idx = i
                
                if last_odd_idx is not None:
                    result['top_text'] = self.subtitles[last_odd_idx]['text']
                    result['top_progress'] = 1.0
                if last_even_idx is not None:
                    result['bottom_text'] = self.subtitles[last_even_idx]['text']
                    result['bottom_progress'] = 1.0
            return result
        
        # Active section - find current sentences
        current_odd_idx = None
        current_even_idx = None
        
        for i in range(start_idx, end_idx + 1):
            rel_idx = i - start_idx
            sub = self.subtitles[i]
            
            if rel_idx % 2 == 0:  # Odd sentence (top)
                if current_time >= sub['start']:
                    current_odd_idx = i
                elif current_odd_idx is None and current_time < sub['start']:
                    next_odd_idx = i
                    for j in range(i, end_idx + 1):
                        if (j - start_idx) % 2 == 0:
                            next_odd_idx = j
                            break
                    current_odd_idx = next_odd_idx
            else:  # Even sentence (bottom)
                if current_time >= sub['start']:
                    current_even_idx = i
                elif current_even_idx is None and current_time < sub['start']:
                    next_even_idx = i
                    for j in range(i, end_idx + 1):
                        if (j - start_idx) % 2 == 1:
                            next_even_idx = j
                            break
                    current_even_idx = next_even_idx
        
        # Set top row (odd sentences)
        if current_odd_idx is not None:
            sub = self.subtitles[current_odd_idx]
            result['top_text'] = sub['text']
            
            if current_time >= sub['start'] and current_time <= sub['end']:
                duration = sub['end'] - sub['start']
                if duration > 0:
                    result['top_progress'] = (current_time - sub['start']) / duration
                else:
                    result['top_progress'] = 1.0
            elif current_time > sub['end']:
                result['top_progress'] = 1.0
            else:
                result['top_progress'] = None
        
        # Set bottom row (even sentences)
        if current_even_idx is not None:
            sub = self.subtitles[current_even_idx]
            result['bottom_text'] = sub['text']
            
            if current_time >= sub['start'] and current_time <= sub['end']:
                duration = sub['end'] - sub['start']
                if duration > 0:
                    result['bottom_progress'] = (current_time - sub['start']) / duration
                else:
                    result['bottom_progress'] = 1.0
            elif current_time > sub['end']:
                result['bottom_progress'] = 1.0
            else:
                result['bottom_progress'] = None
        
        return result
    
    def _render_frame(self, current_time):
        """Render a single frame at the given time."""
        frame = self.background.copy()
        draw = ImageDraw.Draw(frame)
        
        state = self._get_display_state(current_time)
        
        # Layout calculations
        font_size = self.config['font_size']
        indent = " " * self.config['indent_chars']
        bottom_margin = self.config['bottom_margin']
        line_spacing = int(font_size * self.config['line_spacing_factor'])
        vertical_offset = int(font_size * self.config['vertical_offset_factor'])
        
        bottom_y = self.config['video_height'] - bottom_margin - vertical_offset
        top_y = bottom_y - line_spacing
        
        # Dot area width
        dot_area_width = 4 * font_size + int(font_size * 0.5)
        
        white = self.config['color_white']
        
        # Draw top row
        if state['top_text']:
            text = state['top_text']
            
            if state['countdown_dots']:
                bbox = self.font.getbbox(text)
                text_width = bbox[2] - bbox[0]
                total_width = dot_area_width + text_width
                start_x = (self.config['video_width'] - total_width) // 2
                
                self._draw_countdown_dots(draw, (start_x, top_y), state['countdown_dots'])
                text_x = start_x + dot_area_width
            else:
                bbox = self.font.getbbox(text)
                text_width = bbox[2] - bbox[0]
                text_x = (self.config['video_width'] - text_width) // 2
            
            if state['top_progress'] is not None:
                self._draw_progressive_text(frame, (text_x, top_y), text, state['top_progress'])
            else:
                self._draw_text_with_shadow(draw, (text_x, top_y), text, white)
        
        # Draw bottom row
        if state['bottom_text']:
            text = indent + state['bottom_text']
            bbox = self.font.getbbox(text)
            text_width = bbox[2] - bbox[0]
            text_x = (self.config['video_width'] - text_width) // 2
            
            if state['bottom_progress'] is not None:
                self._draw_progressive_text(frame, (text_x, bottom_y), text, state['bottom_progress'])
            else:
                self._draw_text_with_shadow(draw, (text_x, bottom_y), text, white)
        
        return frame
    
    def generate_video(self, output_path, audio_path, frames_dir=None):
        """Generate the complete karaoke video."""
        if frames_dir is None:
            frames_dir = os.path.join(os.path.dirname(output_path), 'frames')
        
        # Create frames directory
        os.makedirs(frames_dir, exist_ok=True)
        
        fps = self.config['fps']
        total_frames = int(self.audio_duration * fps)
        
        print(f"Generating {total_frames} frames...")
        
        # Generate frames
        for frame_num in tqdm(range(total_frames), desc="Generating frames"):
            current_time = frame_num / fps
            frame = self._render_frame(current_time)
            frame_path = os.path.join(frames_dir, f"frame_{frame_num:06d}.png")
            frame.save(frame_path)
        
        print("Frames generated. Creating video...")
        
        # Combine frames with audio using ffmpeg
        cmd = [
            'ffmpeg', '-y',
            '-framerate', str(fps),
            '-i', os.path.join(frames_dir, 'frame_%06d.png'),
            '-i', audio_path,
            '-c:v', 'libx264',
            '-c:a', 'aac',
            '-pix_fmt', 'yuv420p',
            '-shortest',
            output_path
        ]
        
        subprocess.run(cmd, check=True)
        
        print(f"Video created: {output_path}")
        
        # Cleanup frames
        print("Cleaning up frames...")
        shutil.rmtree(frames_dir)
        
        print("Done!")
        return output_path


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Generate karaoke-style video with animated lyrics'
    )
    parser.add_argument('--background', '-b', required=True,
                        help='Path to background image')
    parser.add_argument('--srt', '-s', required=True,
                        help='Path to SRT subtitle file')
    parser.add_argument('--audio', '-a', required=True,
                        help='Path to audio file (accompaniment)')
    parser.add_argument('--output', '-o', required=True,
                        help='Path for output video')
    parser.add_argument('--fps', type=int, default=30,
                        help='Frames per second (default: 30)')
    parser.add_argument('--font-size', type=int, default=82,
                        help='Font size in pixels (default: 82)')
    
    args = parser.parse_args()
    
    config = {
        'fps': args.fps,
        'font_size': args.font_size,
    }
    
    generator = KaraokeGenerator(config)
    generator.load_font()
    generator.load_background(args.background)
    generator.parse_srt(args.srt)
    generator.get_audio_duration(args.audio)
    generator.generate_video(args.output, args.audio)


if __name__ == '__main__':
    main()
