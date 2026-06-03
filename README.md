# PDF Alphabetizer

CLI tool to extract text from PDFs, alphabetize entries, and reformat output — replacing an employee-created GPT for the same task.

Built for [AI-21](https://amuniversal.atlassian.net/browse/AI-21).

## Install

```bash
git clone https://github.com/forrest-ai-assistant/pdf-alphabetizer.git
cd pdf-alphabetizer
pip install -r requirements.txt
```

## Usage

```bash
# Sort lines from a PDF
python pdf_alphabetizer.py names.pdf

# Sort paragraphs and save to file
python pdf_alphabetizer.py report.pdf --mode paragraph -o sorted.txt

# Rebuild as a sorted PDF
python pdf_alphabetizer.py data.pdf -o sorted.pdf

# Case-insensitive sort, skip header row, output as markdown
python pdf_alphabetizer.py roster.pdf -i --no-header --format markdown

# Sort sections split by "---"
python pdf_alphabetizer.py sections.pdf --mode delimiter --delimiter "---"

# Reverse sort, JSON output
python pdf_alphabetizer.py names.pdf --reverse --format json

# Filter out entries matching a pattern
python pdf_alphabetizer.py names.pdf --skip "^The "
```

### Options

| Flag | Description |
|------|-------------|
| `-o, --output` | Output file (stdout if omitted; `.pdf` rebuilds as sorted PDF) |
| `--mode` | `line` (default), `paragraph`, `delimiter`, `page` |
| `--delimiter` | Custom delimiter for delimiter mode |
| `--format` | `text`, `markdown`, `numbered`, `csv`, `tsv`, `json` |
| `-i, --case-insensitive` | Sort ignoring case |
| `--reverse` | Descending sort |
| `--no-header` | Skip first entry (header row) |
| `--skip` | Regex pattern — skip matching entries |
