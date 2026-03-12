"""yt2pdf — Extract presentation slides from YouTube talk videos."""

import argparse
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim


def extract_video_id(url: str) -> str:
    """Extract video ID from a YouTube URL."""
    patterns = [
        r"(?:v=|/v/|youtu\.be/)([a-zA-Z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise ValueError(f"Could not extract video ID from: {url}")


def download_video(url: str, output_dir: str) -> str:
    """Download YouTube video at 720p using yt-dlp."""
    import yt_dlp

    output_path = str(Path(output_dir) / "video.%(ext)s")
    ydl_opts = {
        "format": "bestvideo[height<=720][vcodec^=avc1]+bestaudio[ext=m4a]/bestvideo[height<=720][vcodec^=avc]+bestaudio/best[height<=720]",
        "outtmpl": output_path,
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        # yt-dlp may merge into mkv, find the actual file
        video_dir = Path(output_dir)
        video_files = list(video_dir.glob("video.*"))
        if video_files:
            return str(video_files[0])
        return filename


def extract_slides(
    video_path: str,
    output_dir: str,
    threshold: float = 0.85,
    interval: float = 1.0,
) -> list[str]:
    """Extract unique slides from a video by detecting frame changes.

    Args:
        video_path: Path to the video file.
        output_dir: Directory to save extracted slides.
        threshold: SSIM threshold — frames below this are considered new slides.
        interval: Seconds between sampled frames.

    Returns:
        List of paths to saved slide images.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps if fps > 0 else 0
    frame_step = max(1, int(fps * interval))

    print(f"Video: {duration:.0f}s, {fps:.1f} fps, sampling every {interval}s")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    saved_slides = []
    prev_gray = None
    frame_idx = 0

    while True:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if prev_gray is None:
            # Always save the first frame
            is_new_slide = True
        else:
            score = ssim(prev_gray, gray)
            is_new_slide = score < threshold

        if is_new_slide:
            slide_num = len(saved_slides) + 1
            slide_path = str(output_path / f"slide_{slide_num:03d}.png")
            cv2.imwrite(slide_path, frame)
            saved_slides.append(slide_path)
            timestamp = frame_idx / fps if fps > 0 else 0
            print(f"  Slide {slide_num:3d} @ {timestamp:6.1f}s")
            prev_gray = gray

        frame_idx += frame_step

    cap.release()
    return saved_slides


def main():
    parser = argparse.ArgumentParser(
        description="Extract presentation slides from YouTube talk videos."
    )
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.85,
        help="SSIM threshold for slide change detection (default: 0.85)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=1.0,
        help="Seconds between sampled frames (default: 1.0)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="./output",
        help="Output directory (default: ./output)",
    )
    args = parser.parse_args()

    video_id = extract_video_id(args.url)
    output_dir = str(Path(args.output) / video_id)
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # Check if video already exists in output directory
    existing_videos = list(Path(output_dir).glob("video.*"))
    if existing_videos:
        video_path = str(existing_videos[0])
        print(f"Video already exists: {video_path}")
    else:
        print(f"Downloading video {video_id}...")
        video_path = download_video(args.url, output_dir)
        print(f"Downloaded: {video_path}")

    print(f"Extracting slides (threshold={args.threshold}, interval={args.interval}s)...")
    slides = extract_slides(video_path, output_dir, args.threshold, args.interval)

    print(f"\nDone! Extracted {len(slides)} slides to {output_dir}/")


if __name__ == "__main__":
    main()
