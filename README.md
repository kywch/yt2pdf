# yt2pdf

Extract presentation slides from YouTube talk videos and compile them into a PDF.

## Install

```bash
uv tool install git+https://github.com/kywch/yt2pdf
```

For development:
```bash
uv venv && uv pip install -e .
```

## Usage

### Extract slides

```bash
yt2pdf https://www.youtube.com/watch?v=VIDEO_ID
yt2pdf --threshold 0.85 --interval 1.0 --output ./output <url>
```

### Build PDF

```bash
# All slides in a directory
imgs2pdf output/<video-id>/

# Select specific slides
imgs2pdf output/<video-id>/ --slides 1,3,5-10
```

### Manifest workflow

```bash
# Generate an editable manifest
imgs2pdf init output/<video-id>/

# Edit pages.conf — reorder, comment out (#), or add link pages:
# [Link Text](https://example.com)

# Build PDF from manifest
imgs2pdf build output/<video-id>/pages.conf
```

## License

MIT
