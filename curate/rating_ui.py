"""
Terminal rating interface module
Provides interactive terminal interface for rating articles
"""

import sys
import time
from typing import Dict, List, Optional, Any
from datetime import datetime


class RatingInterface:
    """Terminal-based rating interface"""
    
    def __init__(self, storage=None, summarizer=None, preference_learner=None):
        """
        Initialize rating interface
        
        Args:
            storage: EDNStorage instance
            summarizer: Summarizer instance
            preference_learner: PreferenceLearner instance
        """
        self.storage = storage
        self.summarizer = summarizer
        self.preference_learner = preference_learner
    
    def display_article(self, article_data: Dict) -> None:
        """
        Display article information for rating
        
        Args:
            article_data: Article data dictionary
        """
        print("\n" + "="*80)
        print(f"Title: {article_data.get('title', 'No title')}")
        print(f"URL: {article_data.get('url', 'No URL')}")
        print(f"Source: {article_data.get('source_domain', 'Unknown')}")
        print(f"Date: {article_data.get('publish_date', 'Unknown')}")
        
        # Display summary if available
        summary = article_data.get('summary', '')
        if summary:
            print(f"\nSummary:")
            print("-" * 40)
            print(summary)
            print("-" * 40)
        
        # Display topics if available
        topics = article_data.get('topics', [])
        if topics:
            print(f"\nTopics: {', '.join(topics)}")
        
        print("="*80)
    
    def get_user_rating(self) -> tuple[int, str]:
        """
        Get rating and feedback from user
        
        Returns:
            Tuple of (rating, feedback)
        """
        while True:
            try:
                user_input = input("\nRating (0-10): ").strip()
                
                if not user_input:
                    continue
                
                # Extract rating (first number in input)
                rating_str = ""
                feedback = ""
                
                for i, char in enumerate(user_input):
                    if char.isdigit() or char == '.':
                        rating_str += char
                    else:
                        feedback = user_input[i:].strip()
                        break
                
                if not rating_str:
                    print("Please enter a rating (0-10)")
                    continue
                
                rating = float(rating_str)
                
                if rating < 0 or rating > 10:
                    print("Rating must be between 0 and 10")
                    continue
                
                return int(rating), feedback
                
            except ValueError:
                print("Please enter a valid number")
                continue
            except KeyboardInterrupt:
                print("\nExiting...")
                sys.exit(0)
    
    def get_user_action(self) -> str:
        """
        Get user action choice
        
        Returns:
            Action choice ('rate', 'skip_with_rating', 'skip_without_saving', 'quit')
        """
        while True:
            try:
                print("\nOptions:")
                print("  r - Rate this article")
                print("  s - Skip with rating")
                print("  n - Skip without saving")
                print("  q - Quit")
                
                choice = input("Choice: ").strip().lower()
                
                if choice in ['r', 'rate']:
                    return 'rate'
                elif choice in ['s', 'skip']:
                    return 'skip_with_rating'
                elif choice in ['n', 'next']:
                    return 'skip_without_saving'
                elif choice in ['q', 'quit', 'exit']:
                    return 'quit'
                else:
                    print("Invalid choice. Please enter r, s, n, or q.")
                    continue
                    
            except KeyboardInterrupt:
                print("\nExiting...")
                sys.exit(0)
    
    def process_article_rating(self, article_data: Dict) -> bool:
        """
        Process rating for a single article
        
        Args:
            article_data: Article data dictionary
            
        Returns:
            True if user wants to continue, False if user wants to quit
        """
        url = article_data.get('url', '')
        
        # Check if article already rated
        if self.storage and self.storage.is_article_rated(url):
            print(f"\nArticle already rated. Skipping...")
            return True
        
        # Display article
        self.display_article(article_data)
        
        # Get user action
        action = self.get_user_action()
        
        if action == 'quit':
            return False
        elif action == 'skip_without_saving':
            return True
        elif action in ['rate', 'skip_with_rating']:
            # Get rating
            rating, feedback = self.get_user_rating()
            
            # Process rating
            if self.preference_learner:
                success = self.preference_learner.process_rating(url, rating, feedback)
                if success:
                    print(f"\n✓ Rating saved: {rating}/10")
                    if feedback:
                        print(f"✓ Feedback: {feedback}")
                else:
                    print("\n✗ Failed to save rating")
            else:
                print(f"\nRating: {rating}/10")
                if feedback:
                    print(f"Feedback: {feedback}")
        
        return True
    
    def show_progress(self, current: int, total: int, article_title: str = "") -> None:
        """
        Show progress information
        
        Args:
            current: Current article number
            total: Total articles
            article_title: Current article title
        """
        progress = (current / total) * 100
        print(f"\nProgress: {current}/{total} ({progress:.1f}%)")
        if article_title:
            print(f"Current: {article_title[:60]}...")
    
    def show_session_summary(self, articles_processed: int, articles_rated: int) -> None:
        """
        Show session summary
        
        Args:
            articles_processed: Number of articles processed
            articles_rated: Number of articles rated
        """
        print("\n" + "="*60)
        print("SESSION SUMMARY")
        print("="*60)
        print(f"Articles processed: {articles_processed}")
        print(f"Articles rated: {articles_rated}")
        
        if self.preference_learner:
            summary = self.preference_learner.get_preference_summary()
            print(f"Total ratings: {summary.get('total_ratings', 0)}")
            print(f"Sources tracked: {summary.get('source_preferences', 0)}")
            print(f"Keywords tracked: {summary.get('keyword_preferences', 0)}")
            print(f"Topics tracked: {summary.get('topic_preferences', 0)}")
        
        print("="*60)
    
    def show_preference_summary(self) -> None:
        """Show current preference summary"""
        if not self.preference_learner:
            return
        
        summary = self.preference_learner.get_preference_summary()
        
        print("\n" + "="*60)
        print("CURRENT PREFERENCES")
        print("="*60)
        
        # Top sources
        top_sources = summary.get('top_sources', [])
        if top_sources:
            print("\nTop Sources:")
            for domain, avg_rating in top_sources[:5]:
                print(f"  {domain}: {avg_rating:.1f}/10")
        
        # Top keywords
        top_keywords = summary.get('top_keywords', [])
        if top_keywords:
            print("\nTop Keywords:")
            for keyword, weight in top_keywords[:10]:
                print(f"  {keyword}: {weight:.2f}")
        
        # Top topics
        top_topics = summary.get('top_topics', [])
        if top_topics:
            print("\nTop Topics:")
            for topic, weight in top_topics[:10]:
                print(f"  {topic}: {weight:.2f}")
        
        print("="*60)
    
    def run_rating_session(self, articles: List[Dict]) -> None:
        """
        Run a complete rating session
        
        Args:
            articles: List of article data dictionaries
        """
        if not articles:
            print("No articles to rate.")
            return
        
        print(f"\nStarting rating session with {len(articles)} articles...")
        
        articles_processed = 0
        articles_rated = 0
        
        for i, article_data in enumerate(articles, 1):
            # Show progress
            self.show_progress(i, len(articles), article_data.get('title', ''))
            
            # Process article
            continue_session = self.process_article_rating(article_data)
            
            articles_processed += 1
            
            if not continue_session:
                break
            
            # Count rated articles
            url = article_data.get('url', '')
            if self.storage and self.storage.is_article_rated(url):
                articles_rated += 1
        
        # Show session summary
        self.show_session_summary(articles_processed, articles_rated)
    
    def show_help(self) -> None:
        """Show help information"""
        print("\n" + "="*60)
        print("CURATOR RSS SYSTEM - HELP")
        print("="*60)
        print("\nRating Scale:")
        print("  0-3: Poor/Not interested")
        print("  4-6: Neutral/Moderate interest")
        print("  7-10: Good/High interest")
        print("\nActions:")
        print("  r/rate: Rate the current article")
        print("  s/skip: Skip with rating (rate but don't save)")
        print("  n/next: Skip without saving")
        print("  q/quit: Exit the session")
        print("\nTips:")
        print("  - Provide feedback to help the system learn")
        print("  - Rate consistently to improve recommendations")
        print("  - The system learns from your preferences over time")
        print("="*60)


def main():
    """Test the rating interface"""
    from storage import EDNStorage
    from preferences import PreferenceLearner
    
    storage = EDNStorage()
    preference_learner = PreferenceLearner(storage=storage)
    
    interface = RatingInterface(
        storage=storage,
        preference_learner=preference_learner
    )
    
    print("Testing rating interface...")
    
    # Test with sample article
    test_article = {
        'url': 'https://example.com/test',
        'title': 'Python Machine Learning Tutorial',
        'source_domain': 'example.com',
        'publish_date': '2025-09-08',
        'summary': 'This is a comprehensive tutorial on machine learning with Python.',
        'topics': ['python', 'machine-learning']
    }
    
    # Test article display
    interface.display_article(test_article)
    
    # Test preference summary
    interface.show_preference_summary()
    
    # Test help
    interface.show_help()
    
    print("Rating interface test completed")


if __name__ == "__main__":
    main()
