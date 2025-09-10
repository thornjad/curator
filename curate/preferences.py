# Preference learning and management module

import re
import typing
from datetime import datetime
import collections
import numpy as np
import openai
from .embeddings import EmbeddingGenerator
from .storage import EDNStorage


class PreferenceLearner:
    """Learns and manages user preferences from ratings and feedback"""

    def __init__(self, config=None, api_key: str = "", storage: EDNStorage = None):
        self.config = config or {}
        self.api_key = api_key or self.config.get("openai_api_key", "")
        self.storage = storage or EDNStorage()
        self.client = None
        self.preferences = {}

        if self.api_key:
            self.client = openai.OpenAI(api_key=self.api_key)

    def process_rating(self, url: str, rating: int, feedback: str = "") -> bool:
        try:
            # Get article data
            articles = self.storage.load_articles()
            article_data = articles.get(url, {})

            if not article_data:
                print(f"No article data found for {url}")
                return False
            else:
                # Create rating data
                rating_data = {
                    "rating": rating,
                    "feedback": feedback,
                    "timestamp": datetime.now().isoformat(),
                    "url": url,
                    "title": article_data.get("title", ""),
                    "source_domain": self._extract_domain(url)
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

    def _update_preferences_from_rating(self, rating_data: dict, article_data: dict):
        try:
            preferences = self.storage.load_preferences()

            # Initialize preference structures if needed
            if "source_preferences" not in preferences:
                preferences["source_preferences"] = {}
            if "keyword_weights" not in preferences:
                preferences["keyword_weights"] = {}
            if "topic_preferences" not in preferences:
                preferences["topic_preferences"] = {}
            if "sentiment_preferences" not in preferences:
                preferences["sentiment_preferences"] = {}

            rating = rating_data.get("rating")
            source_domain = rating_data.get("source_domain")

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

    def _analyze_feedback(self, rating_data: dict, article_data: dict):
        if not self.client:
            return

        try:
            feedback = rating_data.get("feedback")
            rating = rating_data.get("rating")

            title = article_data.get("title", "")
            prompt = f"""Analyze this user feedback for an article rating. Extract:
1. Specific topics mentioned
2. Keywords that indicate preferences
3. Sentiment indicators
4. Technical areas of interest

Rating: {rating}/10
Feedback: {feedback}
Article Title: {title}

Provide structured analysis focusing on what the user liked/disliked."""

            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing user feedback to extract preference patterns. Focus on specific topics, keywords, and sentiment."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200
            )

            analysis = response.choices[0].message.content.strip()
            self._update_preferences_from_analysis(analysis, rating_data, article_data)

        except Exception as e:
            print(f"Error analyzing feedback: {e}")

    def _update_preferences_from_analysis(self, analysis: str, rating_data: dict, article_data: dict):
        try:
            preferences = self.storage.load_preferences()
            rating = rating_data.get("rating")

            # Extract keywords from analysis (simple approach)
            analysis_keywords = self._extract_keywords_from_text(analysis.lower())

            # Update keyword weights based on analysis
            if "keyword_weights" not in preferences:
                preferences["keyword_weights"] = {}

            weight_adjustment = (rating - 5) / 5.0  # Scale to -1 to 1

            for keyword in analysis_keywords:
                if keyword in preferences["keyword_weights"]:
                    preferences["keyword_weights"][keyword] += weight_adjustment
                else:
                    preferences["keyword_weights"][keyword] = weight_adjustment

            # Extract topics from analysis
            topics = self._extract_topics_from_text(analysis.lower())

            if "topic_preferences" not in preferences:
                preferences["topic_preferences"] = {}

            for topic in topics:
                if topic in preferences["topic_preferences"]:
                    preferences["topic_preferences"][topic] += weight_adjustment
                else:
                    preferences["topic_preferences"][topic] = weight_adjustment

            self.storage.save_preferences(preferences)

        except Exception as e:
            print(f"Error updating preferences from analysis: {e}")

    def _update_source_preferences(self, preferences: dict, source_domain: str, rating: int):
        if not source_domain:
            return

        source_prefs = preferences.get("source_preferences", {})

        if source_domain in source_prefs:
            # Update running average
            current_avg = source_prefs[source_domain].get("average_rating", 5.0)
            current_count = source_prefs[source_domain].get("count", 0)

            new_count = current_count + 1
            new_avg = (current_avg * current_count + rating) / new_count

            source_prefs[source_domain] = {
                "average_rating": new_avg,
                "count": new_count,
                "last_updated": datetime.now().isoformat()
            }
        else:
            source_prefs[source_domain] = {
                "average_rating": float(rating),
                "count": 1,
                "last_updated": datetime.now().isoformat()
            }

        preferences["source_preferences"] = source_prefs

    def _update_keyword_preferences(self, preferences: dict, article_data: dict, rating: int):
        # Extract keywords from title and content
        title = article_data.get("title", "")
        content = article_data.get("content", "")[:1000]  # Limit content analysis

        text_to_analyze = f"{title} {content}"
        keywords = self._extract_keywords_from_text(text_to_analyze.lower())

        weight_adjustment = (rating - 5) / 5.0  # Scale to -1 to 1

        keyword_weights = preferences.get("keyword_weights", {})

        for keyword in keywords:
            if keyword in keyword_weights:
                keyword_weights[keyword] += weight_adjustment
            else:
                keyword_weights[keyword] = weight_adjustment

        preferences["keyword_weights"] = keyword_weights

    def _update_topic_preferences(self, preferences: dict, article_data: dict, rating: int):
        # Extract topics from title and content
        title = article_data.get("title", "")
        content = article_data.get("content", "")[:1000]

        text_to_analyze = f"{title} {content}"
        topics = self._extract_topics_from_text(text_to_analyze.lower())

        weight_adjustment = (rating - 5) / 5.0  # Scale to -1 to 1

        topic_prefs = preferences.get("topic_preferences", {})

        for topic in topics:
            if topic in topic_prefs:
                topic_prefs[topic] += weight_adjustment
            else:
                topic_prefs[topic] = weight_adjustment

        preferences["topic_preferences"] = topic_prefs

    def calculate_preference_score(self, article_data: dict) -> float:
        return self.score_article(article_data)

    def score_article(self, article_data: dict) -> float:
        try:
            preferences = self.storage.load_preferences()

            # Ensure preferences is a dict
            if not isinstance(preferences, dict):
                print(f"Error scoring article: preferences is {type(preferences)}, expected dict")
                return 5.0

            # Ensure article_data is a dict
            if not isinstance(article_data, dict):
                print(f"Error scoring article: article_data is {type(article_data)}, expected dict")
                return 5.0

            # Base score
            score = 5.0

            # Source score (30% weight)
            source_score = self._calculate_source_score(article_data, preferences)
            score += source_score * 0.3

            # Keyword score (40% weight)
            keyword_score = self._calculate_keyword_score(article_data, preferences)
            score += keyword_score * 0.4

            # Topic score (20% weight)
            topic_score = self._calculate_topic_score(article_data, preferences)
            score += topic_score * 0.2

            # Embedding similarity score (10% weight) - if available
            embedding_score = self._calculate_embedding_similarity_score(article_data)
            score += embedding_score * 0.1

            # Clamp to 0-10 range
            return max(0.0, min(10.0, score))

        except Exception as e:
            print(f"Error scoring article: {e}")
            return 5.0

    def _calculate_source_score(self, article_data: dict, preferences: dict) -> float:
        source_domain = self._extract_domain(article_data.get("url", ""))
        if not source_domain:
            return 0.0

        source_prefs = preferences.get("source_preferences", {})
        if source_domain in source_prefs:
            avg_rating = source_prefs[source_domain].get("average_rating", 5.0)
            return avg_rating - 5.0  # Convert to -5 to +5 scale
        else:
            return 0.0

    def _calculate_keyword_score(self, article_data: dict, preferences: dict) -> float:
        title = article_data.get("title", "")
        content = article_data.get("content", "")[:1000]

        text_to_analyze = f"{title} {content}"
        keywords = self._extract_keywords_from_text(text_to_analyze.lower())

        keyword_weights = preferences.get("keyword_weights", {})
        total_score = 0.0
        matching_keywords = 0

        for keyword in keywords:
            if keyword in keyword_weights:
                total_score += keyword_weights[keyword]
                matching_keywords += 1

        if matching_keywords > 0:
            return (total_score / matching_keywords) * 5.0  # Scale to -5 to +5
        else:
            return 0.0

    def _calculate_topic_score(self, article_data: dict, preferences: dict) -> float:
        title = article_data.get("title", "")
        content = article_data.get("content", "")[:1000]

        text_to_analyze = f"{title} {content}"
        topics = self._extract_topics_from_text(text_to_analyze.lower())

        topic_prefs = preferences.get("topic_preferences", {})
        total_score = 0.0
        matching_topics = 0

        for topic in topics:
            if topic in topic_prefs:
                total_score += topic_prefs[topic]
                matching_topics += 1

        if matching_topics > 0:
            return (total_score / matching_topics) * 5.0  # Scale to -5 to +5
        else:
            return 0.0

    def _calculate_embedding_similarity_score(self, article_data: dict) -> float:
        try:
            # Get article embedding
            url = article_data.get("url", "")
            article_embedding = self.storage.get_article_embedding(url)

            if not article_embedding:
                return 0.0

            # Get all embeddings from rated articles
            all_embeddings = self.storage.get_all_embeddings()

            if not all_embeddings:
                return 0.0

            # Get preferences to find highly-rated articles
            preferences = self.storage.load_preferences()
            ratings = preferences.get("ratings", {})

            # Separate positive and negative embeddings
            positive_embeddings = []
            negative_embeddings = []

            for rated_url, rating_data in ratings.items():
                if rated_url in all_embeddings:
                    rating = rating_data.get("rating", 5)
                    if rating >= 7:  # High rating
                        positive_embeddings.append(all_embeddings[rated_url])
                    elif rating <= 3:  # Low rating
                        negative_embeddings.append(all_embeddings[rated_url])

            # Calculate similarity scores
            positive_similarity = 0.0
            negative_similarity = 0.0

            if positive_embeddings:
                generator = EmbeddingGenerator()

                for pos_emb in positive_embeddings:
                    similarity = generator.calculate_cosine_similarity(article_embedding, pos_emb)
                    positive_similarity += similarity

                positive_similarity = positive_similarity / len(positive_embeddings)

            if negative_embeddings:
                generator = EmbeddingGenerator()

                for neg_emb in negative_embeddings:
                    similarity = generator.calculate_cosine_similarity(article_embedding, neg_emb)
                    negative_similarity += similarity

                negative_similarity = negative_similarity / len(negative_embeddings)

            # Calculate final similarity score
            final_similarity = positive_similarity - negative_similarity

            # Scale to -5 to +5 range
            return final_similarity * 5.0

        except Exception as e:
            print(f"Error calculating embedding similarity score: {e}")
            return 0.0

    def _extract_domain(self, url: str) -> str:
        try:
            import urllib.parse
            parsed = urllib.parse.urlparse(url)
            return parsed.netloc.lower()
        except Exception:
            return ""

    def _extract_keywords_from_text(self, text: str) -> list:
        # Simple keyword extraction using regex
        keywords = []

        # Remove common stop words and extract meaningful terms
        stop_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by"}

        # Extract words that are 3+ characters
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())

        word_counts = collections.Counter(words)

        # Return most common non-stop words
        return [word for word, count in word_counts.most_common(10) if word not in stop_words]

    def _extract_topics_from_text(self, text: str) -> list:
        topics = []

        # Define technology-related topic keywords
        tech_topics = {
            "python", "javascript", "java", "rust", "go", "typescript", "scala",
            "machine-learning", "ai", "artificial-intelligence", "deep-learning", "neural-networks",
            "web-development", "frontend", "backend", "fullstack", "react", "vue", "angular",
            "database", "sql", "nosql", "mongodb", "postgresql", "mysql",
            "devops", "docker", "kubernetes", "aws", "cloud", "microservices",
            "security", "cryptography", "blockchain", "bitcoin", "ethereum",
            "mobile", "ios", "android", "react-native", "flutter",
            "data-science", "analytics", "visualization", "statistics"
        }

        text_lower = text.lower()
        for topic in tech_topics:
            if topic in text_lower:
                topics.append(topic)

        return topics

    def get_preference_summary(self) -> dict:
        try:
            preferences = self.storage.load_preferences()

            summary = {
                "total_ratings": 0,
                "average_rating": 0.0,
                "top_sources": [],
                "top_keywords": [],
                "top_topics": []
            }

            # Count ratings and calculate average
            ratings = preferences.get("ratings", {})
            if ratings:
                total_rating = sum(rating_data.get("rating", 5) for rating_data in ratings.values())
                summary["total_ratings"] = len(ratings)
                summary["average_rating"] = total_rating / len(ratings)

            # Top sources
            source_prefs = preferences.get("source_preferences", {})
            if source_prefs:
                top_sources = sorted(
                    source_prefs.items(),
                    key=lambda x: x[1].get("average_rating", 0),
                    reverse=True
                )
                summary["top_sources"] = [[domain, data.get("average_rating")] for domain, data in top_sources[:5]]

            # Top keywords
            keyword_weights = preferences.get("keyword_weights", {})
            if keyword_weights:
                top_keywords = sorted(keyword_weights.items(), key=lambda x: x[1], reverse=True)
                summary["top_keywords"] = top_keywords[:10]

            # Top topics
            topic_prefs = preferences.get("topic_preferences", {})
            if topic_prefs:
                top_topics = sorted(topic_prefs.items(), key=lambda x: x[1], reverse=True)
                summary["top_topics"] = top_topics[:10]

            return summary

        except Exception as e:
            print(f"Error getting preference summary: {e}")
            return {}


def main():
    """Test the preference learner"""
    from .storage import EDNStorage

    storage = EDNStorage()
    learner = PreferenceLearner(storage=storage)

    print("Testing preference learner...")

    # Test article data
    test_article = {
        "url": "https://realpython.com/python-machine-learning",
        "title": "Machine Learning in Python: A Comprehensive Guide",
        "content": "Python has become the go-to language for machine learning and data science. This comprehensive guide covers everything from basic concepts to advanced techniques using popular libraries like scikit-learn, pandas, and numpy.",
        "timestamp": datetime.now().timestamp()
    }

    # Save test article
    storage.add_article(test_article["url"], test_article)

    # Test processing rating with feedback
    success = learner.process_rating(
        test_article["url"],
        8,
        "Great tutorial on machine learning with Python!"
    )
    print("Process rating: " + ("Success" if success else "Failed"))

    # Test article scoring
    score = learner.score_article(test_article)
    print(f"Article score: {score:.2f}")

    # Test preference summary
    summary = learner.get_preference_summary()
    print(f"Preference summary: {summary}")

    print("Preference learner test completed")


if __name__ == "__main__":
    main()
