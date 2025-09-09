"""
Preference learning and management module
Handles learning from user ratings and feedback to build preference patterns
"""

import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from collections import defaultdict
import numpy as np
from openai import OpenAI


class PreferenceLearner:
    """Learns and manages user preferences from ratings and feedback"""
    
    def __init__(self, api_key: str = "", storage=None):
        """
        Initialize preference learner
        
        Args:
            api_key: OpenAI API key for feedback interpretation
            storage: EDNStorage instance
        """
        self.api_key = api_key
        self.storage = storage
        self.client = None
        
        if api_key:
            self.client = OpenAI(api_key=api_key)
    
    def process_rating(self, url: str, rating: int, feedback: str = "") -> bool:
        """
        Process a user rating and update preferences
        
        Args:
            url: Article URL
            rating: Numeric rating (0-10)
            feedback: Optional text feedback
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get article data
            articles = self.storage.load_articles()
            article_data = articles.get(url, {})
            
            if not article_data:
                print(f"No article data found for {url}")
                return False
            
            # Create rating data
            rating_data = {
                'rating': rating,
                'feedback': feedback,
                'timestamp': datetime.now().isoformat(),
                'url': url,
                'title': article_data.get('title', ''),
                'source_domain': self._extract_domain(url)
            }
            
            # Save rating
            self.storage.add_rating(url, rating_data)
            
            # Update preferences based on rating
            self._update_preferences_from_rating(rating_data, article_data)
            
            # If feedback provided, analyze it
            if feedback.strip():
                self._analyze_feedback(rating_data, article_data)
            
            return True
            
        except Exception as e:
            print(f"Error processing rating: {e}")
            return False
    
    def _update_preferences_from_rating(self, rating_data: Dict, article_data: Dict):
        """Update preferences based on rating"""
        try:
            preferences = self.storage.load_preferences()
            
            # Initialize preference structures if needed
            if 'source_preferences' not in preferences:
                preferences['source_preferences'] = {}
            if 'keyword_weights' not in preferences:
                preferences['keyword_weights'] = {}
            if 'topic_preferences' not in preferences:
                preferences['topic_preferences'] = {}
            if 'sentiment_preferences' not in preferences:
                preferences['sentiment_preferences'] = {}
            
            rating = rating_data['rating']
            source_domain = rating_data['source_domain']
            
            # Update source preferences
            self._update_source_preferences(preferences, source_domain, rating)
            
            # Update keyword preferences
            self._update_keyword_preferences(preferences, article_data, rating)
            
            # Update topic preferences
            self._update_topic_preferences(preferences, article_data, rating)
            
            # Save updated preferences
            self.storage.save_preferences(preferences)
            
        except Exception as e:
            print(f"Error updating preferences from rating: {e}")
    
    def _analyze_feedback(self, rating_data: Dict, article_data: Dict):
        """Analyze text feedback using OpenAI"""
        if not self.client:
            return
        
        try:
            feedback = rating_data['feedback']
            rating = rating_data['rating']
            
            prompt = f"""Analyze this user feedback for an article rating. Extract:
1. Specific topics mentioned
2. Keywords that indicate preferences
3. Sentiment indicators
4. Technical areas of interest

Rating: {rating}/10
Feedback: "{feedback}"
Article Title: {article_data.get('title', '')}

Provide structured analysis focusing on what the user liked/disliked."""

            response = self.client.chat.completions.create(
                model="gpt-5-nano",
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing user feedback to extract preference patterns. Focus on specific topics, keywords, and sentiment."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.1
            )
            
            analysis = response.choices[0].message.content.strip()
            
            # Update preferences based on analysis
            self._update_preferences_from_analysis(analysis, rating_data, article_data)
            
        except Exception as e:
            print(f"Error analyzing feedback: {e}")
    
    def _update_preferences_from_analysis(self, analysis: str, rating_data: Dict, article_data: Dict):
        """Update preferences based on feedback analysis"""
        try:
            preferences = self.storage.load_preferences()
            rating = rating_data['rating']
            
            # Extract topics and keywords from analysis
            topics = self._extract_topics_from_text(analysis)
            keywords = self._extract_keywords_from_text(analysis)
            
            # Update preferences based on rating
            weight_adjustment = (rating - 5) * 0.1  # Scale adjustment based on rating
            
            # Update topic preferences
            for topic in topics:
                if topic not in preferences['topic_preferences']:
                    preferences['topic_preferences'][topic] = 1.0
                preferences['topic_preferences'][topic] += weight_adjustment
            
            # Update keyword preferences
            for keyword in keywords:
                if keyword not in preferences['keyword_weights']:
                    preferences['keyword_weights'][keyword] = 1.0
                preferences['keyword_weights'][keyword] += weight_adjustment
            
            self.storage.save_preferences(preferences)
            
        except Exception as e:
            print(f"Error updating preferences from analysis: {e}")
    
    def _update_source_preferences(self, preferences: Dict, source_domain: str, rating: int):
        """Update source domain preferences"""
        if source_domain not in preferences['source_preferences']:
            preferences['source_preferences'][source_domain] = {
                'total_ratings': 0,
                'sum_ratings': 0,
                'average_rating': 5.0,
                'weight': 1.0
            }
        
        source_pref = preferences['source_preferences'][source_domain]
        source_pref['total_ratings'] += 1
        source_pref['sum_ratings'] += rating
        source_pref['average_rating'] = source_pref['sum_ratings'] / source_pref['total_ratings']
        
        # Adjust weight based on average rating
        source_pref['weight'] = max(0.1, min(2.0, source_pref['average_rating'] / 5.0))
    
    def _update_keyword_preferences(self, preferences: Dict, article_data: Dict, rating: int):
        """Update keyword preferences based on article content"""
        # Extract keywords from title and content
        title = article_data.get('title', '')
        content = article_data.get('content', '')
        
        keywords = self._extract_keywords_from_text(f"{title} {content}")
        
        weight_adjustment = (rating - 5) * 0.05  # Smaller adjustment for keywords
        
        for keyword in keywords:
            if keyword not in preferences['keyword_weights']:
                preferences['keyword_weights'][keyword] = 1.0
            preferences['keyword_weights'][keyword] += weight_adjustment
            # Keep weights in reasonable range
            preferences['keyword_weights'][keyword] = max(0.1, min(3.0, preferences['keyword_weights'][keyword]))
    
    def _update_topic_preferences(self, preferences: Dict, article_data: Dict, rating: int):
        """Update topic preferences based on article topics"""
        # Extract topics from article data
        topics = article_data.get('topics', [])
        
        weight_adjustment = (rating - 5) * 0.1
        
        for topic in topics:
            if topic not in preferences['topic_preferences']:
                preferences['topic_preferences'][topic] = 1.0
            preferences['topic_preferences'][topic] += weight_adjustment
            # Keep weights in reasonable range
            preferences['topic_preferences'][topic] = max(0.1, min(3.0, preferences['topic_preferences'][topic]))
    
    def score_article(self, article_data: Dict) -> float:
        """
        Score an article based on learned preferences
        
        Args:
            article_data: Article data dictionary
            
        Returns:
            Score (higher is better)
        """
        try:
            preferences = self.storage.load_preferences()
            score = 0.0
            
            # Source scoring
            url = article_data.get('url', '')
            source_domain = self._extract_domain(url)
            source_prefs = preferences.get('source_preferences', {})
            
            if source_domain in source_prefs:
                source_score = source_prefs[source_domain]['weight']
                score += source_score * 2.0  # Weight source preferences heavily
            
            # Keyword scoring
            title = article_data.get('title', '')
            content = article_data.get('content', '')
            keywords = self._extract_keywords_from_text(f"{title} {content}")
            keyword_weights = preferences.get('keyword_weights', {})
            
            keyword_score = 0.0
            for keyword in keywords:
                if keyword in keyword_weights:
                    keyword_score += keyword_weights[keyword]
            
            if keywords:
                keyword_score = keyword_score / len(keywords)
            score += keyword_score
            
            # Topic scoring
            topics = article_data.get('topics', [])
            topic_preferences = preferences.get('topic_preferences', {})
            
            topic_score = 0.0
            for topic in topics:
                if topic in topic_preferences:
                    topic_score += topic_preferences[topic]
            
            if topics:
                topic_score = topic_score / len(topics)
            score += topic_score
            
            # Embedding similarity scoring
            embedding_score = self._calculate_embedding_similarity_score(article_data)
            score += embedding_score * 1.5  # Weight embedding similarity
            
            return score
            
        except Exception as e:
            print(f"Error scoring article: {e}")
            return 0.0
    
    def _calculate_embedding_similarity_score(self, article_data: Dict) -> float:
        """Calculate embedding similarity score"""
        try:
            # Get article embedding
            url = article_data.get('url', '')
            article_embedding = self.storage.get_article_embedding(url)
            
            if not article_embedding:
                return 0.0
            
            # Get all embeddings
            all_embeddings = self.storage.get_all_embeddings()
            
            # Get preferences to find highly-rated articles
            preferences = self.storage.load_preferences()
            ratings = preferences.get('ratings', {})
            
            # Separate positive and negative embeddings
            positive_embeddings = []
            negative_embeddings = []
            
            for rated_url, rating_data in ratings.items():
                if rated_url in all_embeddings:
                    rating = rating_data.get('rating', 5)
                    if rating >= 7:  # High rating
                        positive_embeddings.append(all_embeddings[rated_url])
                    elif rating <= 3:  # Low rating
                        negative_embeddings.append(all_embeddings[rated_url])
            
            # Calculate similarity scores
            positive_similarity = 0.0
            negative_similarity = 0.0
            
            if positive_embeddings:
                from embeddings import EmbeddingGenerator
                generator = EmbeddingGenerator()
                
                for pos_emb in positive_embeddings:
                    similarity = generator.calculate_cosine_similarity(article_embedding, pos_emb)
                    positive_similarity += similarity
                
                positive_similarity = positive_similarity / len(positive_embeddings)
            
            if negative_embeddings:
                from embeddings import EmbeddingGenerator
                generator = EmbeddingGenerator()
                
                for neg_emb in negative_embeddings:
                    similarity = generator.calculate_cosine_similarity(article_embedding, neg_emb)
                    negative_similarity += similarity
                
                negative_similarity = negative_similarity / len(negative_embeddings)
            
            # Return net similarity (positive - negative)
            return positive_similarity - negative_similarity
            
        except Exception as e:
            print(f"Error calculating embedding similarity: {e}")
            return 0.0
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc.lower()
        except:
            return ""
    
    def _extract_keywords_from_text(self, text: str) -> List[str]:
        """Extract keywords from text"""
        # Simple keyword extraction - in production, use more sophisticated NLP
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        
        # Filter out common words
        stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'man', 'men', 'put', 'say', 'she', 'too', 'use'
        }
        
        keywords = [word for word in words if word not in stop_words and len(word) > 3]
        
        # Return most common keywords
        from collections import Counter
        word_counts = Counter(keywords)
        return [word for word, count in word_counts.most_common(10)]
    
    def _extract_topics_from_text(self, text: str) -> List[str]:
        """Extract topics from text"""
        # Simple topic extraction - in production, use more sophisticated NLP
        topics = []
        
        # Common tech topics
        tech_topics = {
            'programming', 'python', 'javascript', 'java', 'c++', 'rust', 'go', 'clojure', 'lisp',
            'machine-learning', 'ai', 'artificial-intelligence', 'deep-learning', 'neural-networks',
            'web-development', 'frontend', 'backend', 'fullstack', 'react', 'angular', 'vue',
            'databases', 'sql', 'nosql', 'postgresql', 'mongodb', 'redis',
            'devops', 'docker', 'kubernetes', 'aws', 'cloud', 'microservices',
            'security', 'cryptography', 'blockchain', 'bitcoin', 'ethereum',
            'mobile', 'ios', 'android', 'react-native', 'flutter',
            'data-science', 'analytics', 'visualization', 'statistics'
        }
        
        text_lower = text.lower()
        for topic in tech_topics:
            if topic in text_lower:
                topics.append(topic)
        
        return topics
    
    def get_preference_summary(self) -> Dict[str, Any]:
        """Get summary of current preferences"""
        try:
            preferences = self.storage.load_preferences()
            
            summary = {
                'total_ratings': len(preferences.get('ratings', {})),
                'source_preferences': len(preferences.get('source_preferences', {})),
                'keyword_preferences': len(preferences.get('keyword_weights', {})),
                'topic_preferences': len(preferences.get('topic_preferences', {})),
                'top_sources': [],
                'top_keywords': [],
                'top_topics': []
            }
            
            # Get top sources
            source_prefs = preferences.get('source_preferences', {})
            top_sources = sorted(source_prefs.items(), key=lambda x: x[1]['average_rating'], reverse=True)[:5]
            summary['top_sources'] = [(domain, data['average_rating']) for domain, data in top_sources]
            
            # Get top keywords
            keyword_weights = preferences.get('keyword_weights', {})
            top_keywords = sorted(keyword_weights.items(), key=lambda x: x[1], reverse=True)[:10]
            summary['top_keywords'] = top_keywords
            
            # Get top topics
            topic_preferences = preferences.get('topic_preferences', {})
            top_topics = sorted(topic_preferences.items(), key=lambda x: x[1], reverse=True)[:10]
            summary['top_topics'] = top_topics
            
            return summary
            
        except Exception as e:
            print(f"Error getting preference summary: {e}")
            return {}


def main():
    """Test the preference learner"""
    from storage import EDNStorage
    
    storage = EDNStorage()
    learner = PreferenceLearner(storage=storage)
    
    print("Testing preference learner...")
    
    # Test with sample article data
    test_article = {
        'url': 'https://example.com/test',
        'title': 'Python Machine Learning Tutorial',
        'content': 'This article covers machine learning with Python, including neural networks and deep learning.',
        'topics': ['python', 'machine-learning', 'neural-networks']
    }
    
    # Test rating processing
    success = learner.process_rating(
        test_article['url'], 
        8, 
        "Great tutorial on machine learning with Python!"
    )
    print(f"Process rating: {'Success' if success else 'Failed'}")
    
    # Test article scoring
    score = learner.score_article(test_article)
    print(f"Article score: {score:.2f}")
    
    # Test preference summary
    summary = learner.get_preference_summary()
    print(f"Preference summary: {summary}")
    
    print("Preference learner test completed")


if __name__ == "__main__":
    main()
