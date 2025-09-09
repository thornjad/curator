"""
Main curator integration module
Orchestrates the entire RSS curation workflow
"""

import os
import json
from typing import Dict, List, Optional, Any
from datetime import datetime

# Import all our modules
from hn_api import HackerNewsAPI
from content_fetcher import ContentFetcher
from html_parser import HTMLParser
from summarizer import Summarizer
from embeddings import EmbeddingGenerator
from storage import EDNStorage
from preferences import PreferenceLearner
from rating_ui import RatingInterface
from logger import setup_logging, ErrorHandler, ProgressTracker


class Curator:
    """Main curator class that orchestrates the entire workflow"""
    
    def __init__(self, config_file: str = "config.edn"):
        """
        Initialize curator with configuration
        
        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file
        
        # Setup logging first
        self.logger = setup_logging(log_level='INFO')
        self.error_handler = ErrorHandler(self.logger)
        self.progress_tracker = ProgressTracker(self.logger)
        
        # Load config
        self.config = self._load_config()
        
        # Initialize components
        self._initialize_components()
        
        self.logger.info("Curator initialized successfully")
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        try:
            if os.path.exists(self.config_file):
                # For now, use default config since EDN parsing is complex
                self.logger.info(f"Config file {self.config_file} found, using defaults")
                return self._get_default_config()
            else:
                self.logger.warning(f"Config file {self.config_file} not found, using defaults")
                return self._get_default_config()
        except Exception as e:
            self.logger.error(f"Error loading config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'batch_size': 10,
            'confidence_threshold': 4.0,
            'random_sampling_percentage': 0.1,
            'openai_api_key': '',
            'gpt5_nano_model': 'gpt-5-nano',
            'summarization_method': 'gpt-5-nano',
            'log_level': 'INFO'
        }
    
    def _initialize_components(self):
        """Initialize all curator components"""
        try:
            # Core components
            self.hn_api = HackerNewsAPI()
            self.content_fetcher = ContentFetcher()
            self.html_parser = HTMLParser()
            self.storage = EDNStorage()
            
            # AI components
            api_key = self.config.get('openai_api_key', '')
            self.summarizer = Summarizer(api_key=api_key)
            self.embedding_generator = EmbeddingGenerator(api_key=api_key)
            
            # Learning components
            self.preference_learner = PreferenceLearner(
                api_key=api_key,
                storage=self.storage
            )
            
            # UI components
            self.rating_interface = RatingInterface(
                storage=self.storage,
                summarizer=self.summarizer,
                preference_learner=self.preference_learner
            )
            
            self.logger.info("All components initialized successfully")
            
        except Exception as e:
            self.error_handler.handle_config_error(e, "component initialization")
            raise
    
    def fetch_articles(self, limit: int = None) -> List[Dict[str, Any]]:
        """
        Fetch articles from Hacker News
        
        Args:
            limit: Maximum number of articles to fetch
            
        Returns:
            List of article data dictionaries
        """
        try:
            limit = limit or self.config.get('batch_size', 10)
            
            self.progress_tracker.start_operation("fetch_articles")
            self.logger.info(f"Fetching {limit} articles from Hacker News...")
            
            # Fetch stories from Hacker News
            stories = self.hn_api.get_top_stories(limit)
            self.logger.info(f"Fetched {len(stories)} stories from Hacker News")
            
            # Process each story
            articles = []
            for i, story in enumerate(stories):
                self.progress_tracker.update_operation(
                    "fetch_articles", 
                    i + 1, 
                    len(stories), 
                    f"Processing {story.get('title', 'Unknown')[:50]}..."
                )
                
                article_data = self._process_story(story)
                if article_data:
                    articles.append(article_data)
            
            self.progress_tracker.complete_operation(
                "fetch_articles", 
                True, 
                f"Successfully processed {len(articles)} articles"
            )
            
            return articles
            
        except Exception as e:
            self.error_handler.handle_api_error(e, "fetching articles")
            self.progress_tracker.complete_operation("fetch_articles", False, str(e))
            return []
    
    def _process_story(self, story: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Process a single story into article data
        
        Args:
            story: Hacker News story data
            
        Returns:
            Processed article data or None if failed
        """
        try:
            url = story.get('url', '')
            title = story.get('title', '')
            
            if not url or not title:
                return None
            
            # Fetch content
            self.logger.debug(f"Fetching content for: {title}")
            raw_content = self.content_fetcher.fetch_content(url)
            
            if not raw_content:
                self.logger.warning(f"Failed to fetch content for: {url}")
                return None
            
            # Parse HTML
            cleaned_html = self.html_parser.clean_html(raw_content, url)
            main_content = self.html_parser.extract_main_content(cleaned_html, url)
            metadata = self.html_parser.get_article_metadata(raw_content, url)
            
            # Create article data
            article_data = {
                'url': url,
                'title': title,
                'content': main_content,
                'source_domain': self._extract_domain(url),
                'publish_date': story.get('time', datetime.now().timestamp()),
                'hn_score': story.get('score', 0),
                'hn_author': story.get('by', ''),
                'hn_id': story.get('id', ''),
                'timestamp': datetime.now().timestamp()
            }
            
            # Add metadata
            article_data.update(metadata)
            
            # Generate summary if API key available
            if self.config.get('openai_api_key'):
                summary = self.summarizer.summarize_content(
                    main_content, 
                    title,
                    method=self.config.get('summarization_method', 'gpt-5-nano')
                )
                if summary:
                    article_data['summary'] = summary
                    
                    # Extract topics
                    topics = self.summarizer.extract_key_topics(main_content, summary)
                    article_data['topics'] = topics
            
            # Generate embedding if API key available
            if self.config.get('openai_api_key'):
                embedding_data = self.embedding_generator.generate_article_embedding(article_data)
                if embedding_data:
                    self.storage.add_embedding(url, embedding_data)
            
            # Save article
            self.storage.add_article(url, article_data)
            
            return article_data
            
        except Exception as e:
            self.error_handler.handle_content_error(e, url)
            return None
    
    def score_and_filter_articles(self, articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Score and filter articles based on learned preferences
        
        Args:
            articles: List of article data
            
        Returns:
            Filtered and scored articles
        """
        try:
            self.progress_tracker.start_operation("score_and_filter")
            
            scored_articles = []
            for i, article in enumerate(articles):
                self.progress_tracker.update_operation(
                    "score_and_filter",
                    i + 1,
                    len(articles),
                    f"Scoring {article.get('title', 'Unknown')[:50]}..."
                )
                
                # Score article
                score = self.preference_learner.score_article(article)
                article['preference_score'] = score
                
                # Apply filtering
                threshold = self.config.get('confidence_threshold', 4.0)
                if score >= threshold or self._should_include_randomly():
                    scored_articles.append(article)
            
            # Sort by score (highest first)
            scored_articles.sort(key=lambda x: x.get('preference_score', 0), reverse=True)
            
            self.progress_tracker.complete_operation(
                "score_and_filter",
                True,
                f"Filtered to {len(scored_articles)} articles"
            )
            
            return scored_articles
            
        except Exception as e:
            self.error_handler.handle_ai_error(e, "scoring and filtering")
            self.progress_tracker.complete_operation("score_and_filter", False, str(e))
            return articles  # Return unfiltered articles on error
    
    def _should_include_randomly(self) -> bool:
        """Determine if article should be included randomly for learning"""
        import random
        random_percentage = self.config.get('random_sampling_percentage', 0.1)
        return random.random() < random_percentage
    
    def run_rating_session(self, articles: List[Dict[str, Any]]) -> None:
        """
        Run interactive rating session
        
        Args:
            articles: List of articles to rate
        """
        try:
            self.logger.info(f"Starting rating session with {len(articles)} articles")
            self.rating_interface.run_rating_session(articles)
            
        except Exception as e:
            self.error_handler.handle_user_input_error(e, "rating session")
    
    def run_full_workflow(self, limit: int = None) -> None:
        """
        Run the complete curator workflow
        
        Args:
            limit: Maximum number of articles to process
        """
        try:
            self.logger.info("Starting full curator workflow")
            
            # Fetch articles
            articles = self.fetch_articles(limit)
            if not articles:
                self.logger.warning("No articles fetched, exiting")
                return
            
            # Score and filter
            filtered_articles = self.score_and_filter_articles(articles)
            if not filtered_articles:
                self.logger.warning("No articles passed filtering, exiting")
                return
            
            # Run rating session
            self.run_rating_session(filtered_articles)
            
            self.logger.info("Full workflow completed successfully")
            
        except Exception as e:
            self.error_handler.handle_ai_error(e, "full workflow")
            self.logger.error(f"Workflow failed: {e}")
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc.lower()
        except:
            return ""
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status"""
        try:
            preferences = self.storage.load_preferences()
            articles = self.storage.load_articles()
            embeddings = self.storage.load_embeddings()
            
            status = {
                'total_articles': len(articles),
                'total_ratings': len(preferences.get('ratings', {})),
                'total_embeddings': len(embeddings),
                'config_loaded': bool(self.config),
                'api_key_configured': bool(self.config.get('openai_api_key')),
                'preference_summary': self.preference_learner.get_preference_summary(),
                'operation_summary': self.progress_tracker.get_operation_summary()
            }
            
            return status
            
        except Exception as e:
            self.error_handler.handle_storage_error(e, "getting system status")
            return {}


def main():
    """Test the main curator integration"""
    print("Testing curator integration...")
    
    # Initialize curator
    curator = Curator()
    
    # Test system status
    status = curator.get_system_status()
    print(f"System status: {status}")
    
    # Test fetching a small number of articles
    print("Fetching 3 articles for testing...")
    articles = curator.fetch_articles(3)
    print(f"Fetched {len(articles)} articles")
    
    if articles:
        # Test scoring
        scored_articles = curator.score_and_filter_articles(articles)
        print(f"Scored and filtered to {len(scored_articles)} articles")
        
        # Show first article
        if scored_articles:
            first_article = scored_articles[0]
            print(f"\nFirst article:")
            print(f"  Title: {first_article.get('title', 'No title')}")
            print(f"  Score: {first_article.get('preference_score', 0):.2f}")
            print(f"  URL: {first_article.get('url', 'No URL')}")
    
    print("Curator integration test completed")


if __name__ == "__main__":
    main()
