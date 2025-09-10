# Main curator integration module

import os
import typing
import datetime

from . import hn_api
from . import content_fetcher
from . import html_parser
from . import summarizer
from . import embeddings
from . import storage
from . import preferences
from . import rating_ui
from . import logger


class Curator:
    """Main curator class that orchestrates the entire workflow"""

    def __init__(self, config_file="config.edn"):
        self.config_file = config_file
        self.logger = logger.setup_logging(log_level="INFO")
        self.error_handler = logger.ErrorHandler(self.logger)
        self.progress_tracker = logger.ProgressTracker(self.logger)
        self._load_config()
        self._initialize_components()

    def _load_config(self):
        try:
            if os.path.exists(self.config_file):
                self.logger.info("Config file found, using defaults")
                self._get_default_config()
            else:
                self.logger.warning("Config file not found, using defaults")
                self._get_default_config()
        except Exception as e:
            self.logger.error("Error loading config")
            self._get_default_config()

    def _get_default_config(self):
        self.config = {
            "batch_size": 10,
            "confidence_threshold": 4.0,
            "openai_api_key": "",
            "summarization_method": "gpt-5-nano",
            "preferred_sources": ["github.com", "stackoverflow.com"],
            "blacklisted_sources": ["spam-site.com"],
            "topic_preferences": ["programming", "ai", "databases"],
            "keyword_weights": {"clojure": 2.0, "lisp": 1.5, "python": 1.2}
        }

    def _initialize_components(self):
        try:
            self.hn_api = hn_api.HackerNewsAPI()
            self.content_fetcher = content_fetcher.ContentFetcher()
            self.html_parser = html_parser.HTMLParser()
            self.summarizer = summarizer.Summarizer(config=self.config)
            self.embedding_generator = embeddings.EmbeddingGenerator(config=self.config)
            self.storage = storage.EDNStorage()
            self.preference_learner = preferences.PreferenceLearner(config=self.config)
        except Exception as e:
            self.error_handler.handle_config_error(e, "component initialization")
            raise

    def fetch_articles(self, limit=None):
        try:
            limit = limit or self.config.get("batch_size", 10)
            self.progress_tracker.start_operation("fetch_articles")
            self.logger.info("Fetching articles from Hacker News")
            stories = self.hn_api.get_top_stories(limit)
            self.logger.info("Fetched stories from Hacker News")
            articles = []
            for i, story in enumerate(stories):
                self.progress_tracker.update_operation("fetch_articles", i + 1, len(stories), "Processing article...")
                article_data = self._process_story(story)
                if article_data:
                    articles.append(article_data)
            self.progress_tracker.complete_operation("fetch_articles")
            self.logger.info("Successfully processed articles")
            return articles
        except Exception as e:
            self.error_handler.handle_operation_error(e, "fetch_articles")
            return []

    def _process_story(self, story):
        try:
            url = story.get("url")
            title = story.get("title", "Unknown")

            # Skip stories without URLs (like Ask HN, Show HN posts)
            if not url:
                self.logger.debug(f"Skipping story without URL: {title}")
                return None

            self.logger.debug("Fetching content")
            content = self.content_fetcher.fetch_content(url)
            if content:
                parsed_content = self.html_parser.extract_main_content(content, url)
                metadata = self.html_parser.get_article_metadata(content, url)

                # Extract source domain from URL
                from urllib.parse import urlparse
                parsed_url = urlparse(url)
                source_domain = parsed_url.netloc

                return {
                    "title": title,
                    "url": url,
                    "content": parsed_content,
                    "metadata": metadata,
                    "source_domain": source_domain,
                    "publish_date": metadata.get("publish_date", "Unknown"),
                    "timestamp": datetime.datetime.now(datetime.timezone.utc),
                    "source": "hackernews"
                }
            else:
                self.logger.warning("Failed to fetch content")
                return None
        except Exception as e:
            self.error_handler.handle_operation_error(e, "process_story")
            return None

    def score_and_filter(self, articles):
        try:
            self.progress_tracker.start_operation("score_and_filter")
            scored_articles = []
            for article in articles:
                self.progress_tracker.update_operation("score_and_filter", len(scored_articles) + 1, len(articles), "Scoring article...")

                # Skip invalid articles
                if not article or not isinstance(article, dict):
                    self.logger.warning(f"Skipping invalid article: {type(article)}")
                    continue

                score = self.preference_learner.calculate_preference_score(article)
                threshold = self.config.get("confidence_threshold", 4.0)
                if score >= threshold:
                    article["preference_score"] = score
                    scored_articles.append(article)
            self.progress_tracker.complete_operation("score_and_filter")
            self.logger.info("Filtered articles")
            return scored_articles
        except Exception as e:
            self.error_handler.handle_operation_error(e, "score_and_filter")
            return []

    def run_rating_session(self, articles):
        try:
            self.progress_tracker.start_operation("rating_session")
            self.logger.info("Starting rating session")
            rating_interface = rating_ui.RatingInterface(storage=self.storage, preference_learner=self.preference_learner)
            ratings = rating_interface.run_rating_session(articles)
            self.progress_tracker.complete_operation("rating_session")
            self.logger.info("Completed rating session")
            return ratings
        except Exception as e:
            self.error_handler.handle_operation_error(e, "rating_session")
            return []

    def run_full_workflow(self, limit=None):
        try:
            self.progress_tracker.start_operation("full_workflow")
            articles = self.fetch_articles(limit)
            scored_articles = self.score_and_filter(articles)
            ratings = self.run_rating_session(scored_articles)
            # Convert articles list to dictionary keyed by URL for storage
            articles_dict = {article["url"]: article for article in articles if article and "url" in article}
            self.storage.save_articles(articles_dict)
            self.storage.save_preferences(self.preference_learner.preferences)
            self.storage.save_embeddings(self.embedding_generator.embeddings)
            self.progress_tracker.complete_operation("full_workflow")
            self.logger.info("Workflow completed successfully")
            return {
                "articles": articles,
                "scored_articles": scored_articles,
                "ratings": ratings
            }
        except Exception as e:
            self.error_handler.handle_operation_error(e, "full_workflow")
            self.logger.error("Workflow failed")
            return {}

    def get_system_status(self):
        try:
            preferences = self.storage.load_preferences()
            articles = self.storage.load_articles()
            embeddings = self.storage.load_embeddings()
            status = "System status check complete"
            return status
        except Exception as e:
            self.error_handler.handle_storage_error(e, "getting system status")
            return "Error getting system status"


def main():
    """Test the curator system"""
    curator = Curator()
    status = curator.get_system_status()
    print("System status")
    articles = curator.fetch_articles(limit=5)
    print("Fetched articles")
    scored_articles = curator.score_and_filter(articles)
    print("Scored and filtered articles")
    if scored_articles:
        first_article = scored_articles[0]
        print("\nFirst article:")
        print("  Title: ")
        print("  Score: ")
        print("  URL: ")


if __name__ == "__main__":
    main()
