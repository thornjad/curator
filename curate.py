#!/usr/bin/env python3

# Curator: Intelligent RSS Curation System
# Main entry point and CLI

import sys
import argparse

from curate.curator import Curator
import curate.logger


def main():
    """Main entry point for the curator system"""
    print("Curator: Intelligent RSS Curation System")

    parser = argparse.ArgumentParser(
        description="Intelligent RSS Curation System",
        prog="curate"
    )

    parser.add_argument("--limit",
                       type=int,
                       default=10,
                       help="Maximum number of articles to process")

    parser.add_argument("--config",
                       default="config.edn",
                       help="Configuration file path")

    parser.add_argument("--log-level",
                       choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       default="INFO",
                       help="Logging level")

    parser.add_argument("--summarization-method",
                       choices=["gpt-5-nano", "cursor-print-mode"],
                       help="Override summarization method")

    parser.add_argument("--cursor",
                       action="store_true",
                       help="Use Cursor print mode for summarization")

    args = parser.parse_args()

    try:
        curator = Curator(config_file=args.config)

        if args.summarization_method:
            curator.config["summarization-method"] = args.summarization_method

        if args.cursor:
            curator.config["summarization-method"] = "cursor-print-mode"

        curator.run_full_workflow(limit=args.limit)

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()