# yt2pdf

YouTube slides extractor — extracts presentation slides from YouTube talk videos.

## Setup

- Use `uv` for environment and package management
- Create venv with `uv venv`
- Install in dev mode: `uv pip install -e .`
- Run directly: `uvx --from . yt2pdf <youtube-url>`

## Project structure

- `src/yt2pdf/extract.py` — slide extraction CLI (`yt2pdf`)
- `src/yt2pdf/imgs2pdf.py` — image-to-PDF CLI (`imgs2pdf`)
- `pyproject.toml` — project config with console scripts

## Usage

### Extract slides from YouTube
```
yt2pdf https://www.youtube.com/watch?v=VIDEO_ID
yt2pdf --threshold 0.85 --interval 1.0 --output ./output <url>
```

### Convert slides to PDF
```bash
# Quick: all slides in a directory
imgs2pdf output/<video-id>/

# Quick: select specific slides
imgs2pdf output/<video-id>/ --slides 1,3,5-10

# Manifest: generate editable file list
imgs2pdf init output/<video-id>/
# (edit pages.conf — reorder, comment out, add link pages with [text](url))
imgs2pdf build output/<video-id>/pages.conf
```
