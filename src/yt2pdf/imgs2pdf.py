"""imgs2pdf — Combine slide images into a PDF."""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from fpdf import FPDF
from PIL import Image


@dataclass
class ImageEntry:
    path: Path


@dataclass
class LinkEntry:
    text: str
    url: str


PageEntry = ImageEntry | LinkEntry

LINK_RE = re.compile(r"^\[([^\]]+)\]\(([^)]+)\)$")


def parse_slides_range(spec: str) -> set[int]:
    """Parse a slide range spec like '1,3,5-10' into a set of ints."""
    result = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            result.update(range(int(start), int(end) + 1))
        else:
            result.add(int(part))
    return result


def get_slide_number(path: Path) -> int | None:
    """Extract slide number from filename like slide_001.png."""
    match = re.search(r"slide_(\d+)", path.stem)
    return int(match.group(1)) if match else None


def collect_slides(directory: Path, slides_spec: str | None = None) -> list[Path]:
    """Collect slide images from a directory, optionally filtered by range."""
    files = sorted(directory.glob("slide_*.png"))
    if not files:
        print(f"No slide_*.png files found in {directory}", file=sys.stderr)
        sys.exit(1)

    if slides_spec:
        wanted = parse_slides_range(slides_spec)
        files = [f for f in files if get_slide_number(f) in wanted]
        if not files:
            print(f"No slides matched range: {slides_spec}", file=sys.stderr)
            sys.exit(1)

    return files


def build_pdf(entries: list[PageEntry], output_path: Path) -> None:
    """Build a PDF from a list of image and link entries."""
    if not entries:
        print("No pages to convert", file=sys.stderr)
        sys.exit(1)

    # Use the first image to determine page size, fallback to 16:9
    page_w, page_h = 1280, 720
    for entry in entries:
        if isinstance(entry, ImageEntry):
            with Image.open(entry.path) as img:
                page_w, page_h = img.size
            break

    pdf = FPDF(unit="pt", format=(page_w, page_h))
    pdf.set_auto_page_break(False)

    for entry in entries:
        if isinstance(entry, ImageEntry):
            with Image.open(entry.path) as img:
                img_w, img_h = img.size
            pdf.add_page(format=(img_w, img_h))
            pdf.image(str(entry.path), x=0, y=0, w=img_w, h=img_h)
        elif isinstance(entry, LinkEntry):
            pdf.add_page(format=(page_w, page_h))
            pdf.set_font("Helvetica", size=96)
            text_w = pdf.get_string_width(entry.text)
            x = (page_w - text_w) / 2
            y = page_h / 2 - 48
            pdf.set_xy(x, y)
            pdf.set_text_color(0, 102, 204)
            pdf.cell(w=text_w, h=96, text=entry.text, link=entry.url, align="C")
            pdf.set_text_color(0, 0, 0)

    pdf.output(str(output_path))
    print(f"Created {output_path} ({len(entries)} pages)")


def parse_manifest(manifest_path: Path) -> list[PageEntry]:
    """Parse a manifest file into a list of page entries."""
    entries: list[PageEntry] = []
    with open(manifest_path) as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            m = LINK_RE.match(line)
            if m:
                entries.append(LinkEntry(text=m.group(1), url=m.group(2)))
                continue
            p = Path(line)
            if not p.exists():
                print(f"Warning: skipping missing file: {p}", file=sys.stderr)
                continue
            entries.append(ImageEntry(path=p))
    return entries


def cmd_init(args: argparse.Namespace) -> None:
    """Generate a manifest file listing all slides in a directory."""
    directory = Path(args.directory)
    slides = collect_slides(directory)
    manifest_path = directory / "pages.conf"

    with open(manifest_path, "w") as f:
        f.write("# One image path per line, # for comments\n")
        f.write("# [link text](url) for a clickable link page\n")
        for slide in slides:
            f.write(f"{slide}\n")

    print(f"Created {manifest_path} ({len(slides)} slides)")


def cmd_build(args: argparse.Namespace) -> None:
    """Build a PDF from a manifest file."""
    manifest_path = Path(args.manifest)
    if not manifest_path.exists():
        print(f"Manifest not found: {manifest_path}", file=sys.stderr)
        sys.exit(1)

    entries = parse_manifest(manifest_path)
    output_path = Path(args.out) if args.out else manifest_path.with_suffix(".pdf")
    build_pdf(entries, output_path)


def cmd_quick(args: argparse.Namespace) -> None:
    """Quick mode: convert a directory of slides to PDF."""
    directory = Path(args.path)
    slides = collect_slides(directory, args.slides)
    output_path = Path(args.out) if args.out else directory / "slides.pdf"
    entries = [ImageEntry(path=p) for p in slides]
    build_pdf(entries, output_path)


def main():
    # Detect mode from first arg
    if len(sys.argv) >= 2 and sys.argv[1] == "init":
        parser = argparse.ArgumentParser(description="Generate a manifest file from a directory")
        parser.add_argument("command")
        parser.add_argument("directory", help="Directory containing slide_*.png files")
        cmd_init(parser.parse_args())
    elif len(sys.argv) >= 2 and sys.argv[1] == "build":
        parser = argparse.ArgumentParser(description="Build PDF from a manifest file")
        parser.add_argument("command")
        parser.add_argument("manifest", help="Path to manifest file (pages.conf)")
        parser.add_argument("--out", help="Output PDF path")
        cmd_build(parser.parse_args())
    else:
        parser = argparse.ArgumentParser(
            description="Combine slide images into a PDF.\n\n"
            "Quick mode:    imgs2pdf <directory> [--slides 1,3,5-10]\n"
            "Manifest mode: imgs2pdf init <directory> / imgs2pdf build <manifest>",
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        parser.add_argument("path", help="Directory containing slide_*.png files")
        parser.add_argument("--slides", help="Slide range (e.g., 1,3,5-10)")
        parser.add_argument("--out", help="Output PDF path")
        cmd_quick(parser.parse_args())


if __name__ == "__main__":
    main()
