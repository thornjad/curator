# Curator

RSS curation system built with Python. Fetches articles, uses AI to summarize them, and filters based on your preferences.

## Install

```bash
pip install -r requirements.txt
```

## Configure

Copy `config.edn.example` to `config.edn` and customize:

- `openai-api-key`: Your OpenAI API key (required for AI summarization)
- `summarization-method`: "gpt-5-nano" or "cursor-print-mode"
- `preferred-sources`: Domains to prioritize (e.g., ["github.com", "stackoverflow.com"])
- `blacklisted-sources`: Domains to ignore
- `topic-preferences`: Topics you're interested in
- `keyword-weights`: Boost specific keywords (higher = more relevant)
- `batch-size`: Articles to process at once
- `confidence-threshold`: Minimum relevance score (0-10)

## Use

```bash
# General usage
python curate.py

# Use Cursor print mode instead of OpenAI
python curate.py --cursor
```

## Options

- `--limit N`: Process N articles (default: 10)
- `--config FILE`: Use different config file
- `--log-level LEVEL`: Set logging level
- `--cursor`: Use Cursor instead of OpenAI

## Files

- `config.edn`: Configuration
- `articles.edn`: Cached articles
- `embeddings.edn`: Vector embeddings
- `preferences.edn`: Your ratings

This is experimental software. Use at your own risk.

See LICENSE file for details.
