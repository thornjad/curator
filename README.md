# Curator

Curator is an RSS curation system built with Hy (Lisp for Python). Fetches articles, uses AI to summarize them, and filters based on your preferences.

## Install

```bash
pip install -r requirements.txt
```

## Configure

Copy `config.edn.example` to `config.edn` and edit:
- Add your OpenAI API key
- Set preferred sources and keywords
- Choose summarization method

## Use

```bash
# Basic usage
python curate.hy

# Process more articles with debug logging
python curate.hy --limit 20 --log-level DEBUG

# Use Cursor print mode instead of OpenAI
python curate.hy --use-cursor-credits
```

## Options

- `--limit N`: Process N articles (default: 10)
- `--config FILE`: Use different config file
- `--log-level LEVEL`: Set logging level
- `--use-cursor-credits`: Use Cursor instead of OpenAI

## Files

- `config.edn`: Configuration
- `articles.edn`: Cached articles
- `embeddings.edn`: Vector embeddings
- `preferences.edn`: Your ratings

This is experimental software. Use at your own risk.

See LICENSE file for details.
