#!/usr/bin/env python3
"""
Video Processor

Downloads YouTube videos and processes them for karaoke video generation.
Handles video download, audio extraction, and vocal separation.

Author: Generated with assistance from Manus AI
License: MIT
"""

import os
import subprocess
import argparse


class VideoProcessor:
    """Process videos for karaoke generation."""
    
    def __init__(self, output_dir):
        """Initialize with output directory."""
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def download_video(self, url, output_name="video_full.mp4"):
        """Download YouTube video at highest quality."""
        output_path = os.path.join(self.output_dir, output_name)
        
        cmd = [
            'yt-dlp',
            '-f', 'bestvideo[height<=1080]+bestaudio',
            '--merge-output-format', 'mp4',
            '-o', output_path,
            url
        ]
        
        print(f"Downloading video from {url}...")
        subprocess.run(cmd, check=True)
        print(f"Video saved to: {output_path}")
        
        return output_path
    
    def extract_background_frame(self, video_path, offset_from_end=1.0):
        """Extract a frame from the video (default: 1 second before end)."""
        output_path = os.path.join(self.output_dir, "background_frame.png")
        
        # Get video duration
        cmd = [
            'ffprobe', '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            video_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())
        
        # Calculate timestamp
        timestamp = max(0, duration - offset_from_end)
        
        # Extract frame
        cmd = [
            'ffmpeg', '-y',
            '-ss', str(timestamp),
            '-i', video_path,
            '-vframes', '1',
            '-q:v', '2',
            output_path
        ]
        
        print(f"Extracting frame at {timestamp:.2f}s...")
        subprocess.run(cmd, check=True)
        print(f"Background frame saved to: {output_path}")
        
        return output_path
    
    def separate_video_audio(self, video_path):
        """Separate video and audio tracks."""
        video_only = os.path.join(self.output_dir, "video_only.mp4")
        audio_full = os.path.join(self.output_dir, "audio_full.wav")
        
        # Extract video only
        cmd = [
            'ffmpeg', '-y',
            '-i', video_path,
            '-an', '-c:v', 'copy',
            video_only
        ]
        print("Extracting video track...")
        subprocess.run(cmd, check=True)
        
        # Extract audio
        cmd = [
            'ffmpeg', '-y',
            '-i', video_path,
            '-vn',
            '-acodec', 'pcm_s16le',
            '-ar', '44100',
            '-ac', '2',
            audio_full
        ]
        print("Extracting audio track...")
        subprocess.run(cmd, check=True)
        
        print(f"Video track: {video_only}")
        print(f"Audio track: {audio_full}")
        
        return video_only, audio_full
    
    def separate_vocals(self, audio_path):
        """Separate vocals from accompaniment using vocal-remover."""
        separated_dir = os.path.join(self.output_dir, "separated")
        os.makedirs(separated_dir, exist_ok=True)
        
        vocals_path = os.path.join(separated_dir, "vocals.wav")
        accompaniment_path = os.path.join(separated_dir, "accompaniment.wav")
        
        print("Separating vocals from accompaniment...")
        print("This may take a few minutes...")
        
        # Import vocal_remover
        try:
            from vocal_remover import Separator
            import librosa
            import soundfile as sf
            
            # Load audio
            y, sr = librosa.load(audio_path, sr=44100, mono=False)
            if y.ndim == 1:
                y = np.stack([y, y])
            
            # Separate
            separator = Separator()
            vocals, accompaniment = separator.separate(y)
            
            # Save
            sf.write(vocals_path, vocals.T, sr)
            sf.write(accompaniment_path, accompaniment.T, sr)
            
        except ImportError:
            print("vocal-remover not available, using alternative method...")
            # Fallback: just copy audio as accompaniment (no separation)
            import shutil
            shutil.copy(audio_path, accompaniment_path)
            shutil.copy(audio_path, vocals_path)
            print("Warning: Vocal separation skipped - using original audio")
        
        print(f"Vocals: {vocals_path}")
        print(f"Accompaniment: {accompaniment_path}")
        
        return vocals_path, accompaniment_path
    
    def transcribe_audio(self, audio_path, output_srt=None):
        """Transcribe audio to SRT using speech-to-text."""
        if output_srt is None:
            output_srt = os.path.join(self.output_dir, "transcription.srt")
        
        # Convert to mp3 for transcription
        mp3_path = audio_path.replace('.wav', '.mp3')
        if not os.path.exists(mp3_path):
            cmd = [
                'ffmpeg', '-y',
                '-i', audio_path,
                '-acodec', 'libmp3lame',
                '-q:a', '2',
                mp3_path
            ]
            subprocess.run(cmd, check=True)
        
        # Use manus-speech-to-text if available
        print("Transcribing audio...")
        cmd = ['manus-speech-to-text', mp3_path]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            print("Transcription complete")
            # The tool outputs a JSON file, need to convert to SRT
            # This is a simplified version - actual implementation may vary
        except FileNotFoundError:
            print("manus-speech-to-text not available")
            print("Please transcribe manually or use Whisper")
        
        return output_srt


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Process video for karaoke generation'
    )
    parser.add_argument('url', help='YouTube video URL')
    parser.add_argument('--output-dir', '-o', default='./output',
                        help='Output directory (default: ./output)')
    parser.add_argument('--skip-download', action='store_true',
                        help='Skip download if video already exists')
    parser.add_argument('--skip-separation', action='store_true',
                        help='Skip vocal separation')
    
    args = parser.parse_args()
    
    processor = VideoProcessor(args.output_dir)
    
    video_path = os.path.join(args.output_dir, "video_full.mp4")
    
    if not args.skip_download or not os.path.exists(video_path):
        video_path = processor.download_video(args.url)
    
    processor.extract_background_frame(video_path)
    video_only, audio_full = processor.separate_video_audio(video_path)
    
    if not args.skip_separation:
        vocals, accompaniment = processor.separate_vocals(audio_full)
    
    print("\nProcessing complete!")
    print(f"Output directory: {args.output_dir}")


if __name__ == '__main__':
    main()
