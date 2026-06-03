#!/usr/bin/env python3
"""
PDF Alphabetizer — extract, sort, and reformat PDF content.

Usage:
    pdf-alphabetizer input.pdf                    # Sort by line, print to stdout
    pdf-alphabetizer input.pdf -o sorted.txt      # Save to file
    pdf-alphabetizer input.pdf -o sorted.pdf      # Rebuild as sorted PDF
    pdf-alphabetizer input.pdf --mode paragraph   # Sort by paragraph
    pdf-alphabetizer input.pdf --delimiter "---"  # Sort sections split by delimiter
    pdf-alphabetizer input.pdf --format markdown  # Output as markdown list
    pdf-alphabetizer input.pdf --reverse          # Reverse sort
    pdf-alphabetizer input.pdf --no-header        # Skip first line (header row)
"""

import argparse
import re
import sys
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    print("Error: PyMuPDF not installed. Run: pip install pymupdf", file=sys.stderr)
    sys.exit(1)


def extract_text(pdf_path: str) -> str:
    """Extract all text from a PDF file."""
    doc = fitz.open(pdf_path)
    text_parts = []
    for page in doc:
        text_parts.append(page.get_text("text"))
    doc.close()
    return "\n".join(text_parts)


def split_entries(text: str, mode: str, delimiter: str | None) -> list[str]:
    """Split text into sortable entries."""
    if mode == "line":
        entries = [line.strip() for line in text.splitlines() if line.strip()]
    elif mode == "paragraph":
        # Split on double newlines
        entries = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    elif mode == "delimiter" and delimiter:
        entries = [e.strip() for e in text.split(delimiter) if e.strip()]
    elif mode == "page":
        doc = fitz.open(text)  # Re-open — this path needs the original
        entries = []
        for page in doc:
            t = page.get_text("text").strip()
            if t:
                entries.append(t)
        doc.close()
    else:
        entries = [text.strip()]
    return entries


def format_entries(entries: list[str], fmt: str) -> str:
    """Format sorted entries for output."""
    if fmt == "text":
        return "\n".join(entries)
    elif fmt == "markdown":
        return "\n".join(f"- {e.split(chr(10))[0]}" for e in entries)
    elif fmt == "numbered":
        return "\n".join(f"{i + 1}. {e.split(chr(10))[0]}" for i, e in enumerate(entries))
    elif fmt == "csv":
        lines = ['"entry"']
        for e in entries:
            lines.append(f'"{e.split(chr(10))[0].replace(chr(34), chr(34) + chr(34))}"')
        return "\n".join(lines)
    elif fmt == "tsv":
        lines = ["entry"]
        for e in entries:
            lines.append(e.split(chr(10))[0].replace("\t", "    "))
        return "\n".join(lines)
    elif fmt == "json":
        import json
        return json.dumps([e.split(chr(10))[0] for e in entries], indent=2, ensure_ascii=False)
    else:
        return "\n".join(entries)


def create_sorted_pdf(input_path: str, entries: list[str], output_path: str):
    """Create a new PDF with sorted entries."""
    # Build a simple text-based PDF using PyMuPDF
    doc = fitz.open()
    
    page = doc.new_page()
    page_width = page.rect.width
    page_height = page.rect.height
    
    # Use a monospace-friendly layout
    margin = 50
    usable_width = page_width - 2 * margin
    usable_height = page_height - 2 * margin
    
    # Calculate font size and entry height
    font_size = 10
    line_height = font_size * 1.5
    max_lines_per_page = int(usable_height / line_height)
    
    current_line = 0
    current_page = page
    
    for entry in entries:
        lines = entry.splitlines()
        for line_text in lines:
            if current_line >= max_lines_per_page:
                current_page = doc.new_page()
                current_line = 0
            
            y_pos = margin + current_line * line_height + font_size
            text_point = fitz.Point(margin, y_pos)
            current_page.insert_text(text_point, line_text, fontsize=font_size)
            current_line += 1
        
        # Blank line between entries
        current_line += 1
        if current_line >= max_lines_per_page:
            current_page = doc.new_page()
            current_line = 0
    
    doc.save(output_path)
    doc.close()


def main():
    parser = argparse.ArgumentParser(
        description="Extract, alphabetize, and reformat PDF content.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  pdf-alphabetizer names.pdf                    Sort lines and print to stdout
  pdf-alphabetizer report.pdf -o sorted.txt     Sort paragraphs, save to file  
  pdf-alphabetizer names.pdf -o sorted.pdf      Rebuild as a sorted PDF
  pdf-alphabetizer data.csv.pdf --format csv    Output as CSV
  pdf-alphabetizer log.txt.pdf --reverse        Descending sort
        """
    )
    parser.add_argument("input", help="Input PDF file path")
    parser.add_argument("-o", "--output", help="Output file path (stdout if omitted)")
    parser.add_argument(
        "--mode", choices=["line", "paragraph", "delimiter", "page"],
        default="line", help="How to split entries for sorting (default: line)"
    )
    parser.add_argument(
        "--delimiter", help="Custom delimiter for delimiter mode (e.g., '---', '###')"
    )
    parser.add_argument(
        "--format", choices=["text", "markdown", "numbered", "csv", "tsv", "json"],
        default="text", help="Output format (default: text)"
    )
    parser.add_argument(
        "--reverse", action="store_true", help="Sort in descending order"
    )
    parser.add_argument(
        "--no-header", action="store_true", help="Skip first entry (e.g., header row)"
    )
    parser.add_argument(
        "--case-insensitive", "-i", action="store_true", 
        help="Case-insensitive sorting (default: case-sensitive)"
    )
    parser.add_argument(
        "--skip", type=str, help="Skip entries matching this regex pattern"
    )
    
    args = parser.parse_args()
    
    # Extract text
    if args.mode == "page":
        text = args.input  # Pass path through for page mode
    else:
        print(f"Extracting text from {args.input}...", file=sys.stderr)
        text = extract_text(args.input)
    
    if not text.strip():
        print("No text found in PDF.", file=sys.stderr)
        sys.exit(1)
    
    # Split into entries
    entries = split_entries(text, args.mode, args.delimiter)
    print(f"Found {len(entries)} entries in {args.mode} mode.", file=sys.stderr)
    
    # Skip header if requested
    if args.no_header and entries:
        entries = entries[1:]
    
    # Filter out entries matching skip pattern
    if args.skip:
        pattern = re.compile(args.skip)
        before = len(entries)
        entries = [e for e in entries if not pattern.search(e)]
        print(f"Filtered {before - len(entries)} entries matching '{args.skip}'.", file=sys.stderr)
    
    # Sort
    key_func = str.lower if args.case_insensitive else None
    entries.sort(key=key_func, reverse=args.reverse)
    
    # Output
    if args.output and args.output.endswith(".pdf"):
        print(f"Creating sorted PDF: {args.output}...", file=sys.stderr)
        create_sorted_pdf(args.input, entries, args.output)
        print(f"Saved sorted PDF: {args.output}")
    elif args.output:
        formatted = format_entries(entries, args.format)
        Path(args.output).write_text(formatted, encoding="utf-8")
        print(f"Saved {len(entries)} sorted entries to {args.output}")
    else:
        print(format_entries(entries, args.format))


if __name__ == "__main__":
    main()
