# EDN file storage module

import os
import edn_format
import typing
from datetime import datetime


class EDNStorage:
    """Handles EDN file storage operations"""

    def __init__(self, base_path: str = "."):
        self.base_path = base_path
        self.articles_file = os.path.join(base_path, "articles.edn")
        self.preferences_file = os.path.join(base_path, "preferences.edn")
        self.embeddings_file = os.path.join(base_path, "embeddings.edn")

    def save_articles(self, articles: dict) -> bool:
        try:
            # Convert to EDN format
            edn_data = self._dict_to_edn(articles)

            with open(self.articles_file, "w", encoding="utf-8") as f:
                f.write(edn_data)

            return True

        except Exception as e:
            print(f"Error saving articles: {e}")
            return False

    def load_articles(self) -> dict:
        try:
            if not os.path.exists(self.articles_file):
                return {}
            else:
                with open(self.articles_file, "r", encoding="utf-8") as f:
                    content = f.read()

                # Parse EDN content
                articles = self._edn_to_dict(content)
                return articles
        except Exception as e:
            print(f"Error loading articles: {e}")
            return {}

    def save_preferences(self, preferences: dict) -> bool:
        try:
            edn_data = self._dict_to_edn(preferences)

            with open(self.preferences_file, "w", encoding="utf-8") as f:
                f.write(edn_data)

            return True

        except Exception as e:
            print(f"Error saving preferences: {e}")
            return False

    def load_preferences(self) -> dict:
        try:
            if not os.path.exists(self.preferences_file):
                return {}
            else:
                with open(self.preferences_file, "r", encoding="utf-8") as f:
                    content = f.read()

                preferences = self._edn_to_dict(content)
                return preferences
        except Exception as e:
            print(f"Error loading preferences: {e}")
            return {}

    def save_embeddings(self, embeddings: dict) -> bool:
        try:
            edn_data = self._dict_to_edn(embeddings)

            with open(self.embeddings_file, "w", encoding="utf-8") as f:
                f.write(edn_data)

            return True

        except Exception as e:
            print(f"Error saving embeddings: {e}")
            return False

    def load_embeddings(self) -> dict:
        try:
            if not os.path.exists(self.embeddings_file):
                return {}
            else:
                with open(self.embeddings_file, "r", encoding="utf-8") as f:
                    content = f.read()

                embeddings = self._edn_to_dict(content)
                return embeddings
        except Exception as e:
            print(f"Error loading embeddings: {e}")
            return {}

    def add_article(self, url: str, article_data: dict) -> bool:
        try:
            articles = self.load_articles()
            articles[url] = article_data
            return self.save_articles(articles)
        except Exception as e:
            print(f"Error adding article: {e}")
            return False

    def add_rating(self, url: str, rating_data: dict) -> bool:
        try:
            preferences = self.load_preferences()

            if "ratings" not in preferences:
                preferences["ratings"] = {}

            preferences["ratings"][url] = rating_data
            return self.save_preferences(preferences)
        except Exception as e:
            print(f"Error adding rating: {e}")
            return False

    def add_embedding(self, url: str, embedding_data: dict) -> bool:
        try:
            embeddings = self.load_embeddings()
            embeddings[url] = embedding_data
            return self.save_embeddings(embeddings)
        except Exception as e:
            print(f"Error adding embedding: {e}")
            return False

    def get_rated_articles(self) -> list:
        preferences = self.load_preferences()
        ratings = preferences.get("ratings", {})
        return list(ratings.keys())

    def is_article_rated(self, url: str) -> bool:
        rated_articles = self.get_rated_articles()
        return url in rated_articles

    def get_article_embedding(self, url: str):
        embeddings = self.load_embeddings()
        article_embedding = embeddings.get(url)
        if article_embedding:
            return article_embedding.get("embedding")
        else:
            return None

    def get_all_embeddings(self) -> dict:
        embeddings_data = self.load_embeddings()
        embeddings = {}

        for url, data in embeddings_data.items():
            if "embedding" in data:
                embeddings[url] = data.get("embedding")

        return embeddings

    def cleanup_old_articles(self, days_to_keep: int = 30) -> int:
        try:
            articles = self.load_articles()
            embeddings = self.load_embeddings()

            cutoff_date = datetime.now().timestamp() - (days_to_keep * 24 * 60 * 60)
            removed_count = 0

            urls_to_remove = []
            for url, article_data in articles.items():
                article_date = article_data.get("timestamp", 0)
                if article_date < cutoff_date:
                    urls_to_remove.append(url)

            # Remove old articles
            for url in urls_to_remove:
                articles.pop(url, None)
                embeddings.pop(url, None)
                removed_count += 1

            # Save updated data
            self.save_articles(articles)
            self.save_embeddings(embeddings)

            return removed_count
        except Exception as e:
            print(f"Error cleaning up old articles: {e}")
            return 0

    def _dict_to_edn(self, data: dict) -> str:
        # Use proper EDN library
        return edn_format.dumps(data, indent=2)

    def _edn_to_dict(self, edn_content: str) -> dict:
        # Use proper EDN parser
        try:
            edn_data = edn_format.loads(edn_content)
            # Convert immutable EDN structures to regular Python objects
            return self._convert_edn_to_python(edn_data)
        except Exception:
            # If EDN parsing fails, return empty dict
            return {}

    def _convert_edn_to_python(self, obj):
        """Convert EDN immutable structures to regular Python objects"""
        # Check for EDN immutable dict/map
        if hasattr(obj, 'items') and hasattr(obj, 'keys') and not isinstance(obj, dict):
            return {self._convert_edn_to_python(k): self._convert_edn_to_python(v)
                    for k, v in obj.items()}
        # Check for EDN immutable list/vector
        elif hasattr(obj, '__iter__') and not isinstance(obj, (str, bytes, dict)) and not hasattr(obj, 'items'):
            return [self._convert_edn_to_python(item) for item in obj]
        else:
            return obj


def main():
    """Test the EDN storage"""
    storage = EDNStorage()

    print("Testing EDN storage...")

    # Test articles
    test_articles = {
        "https://example.com/article1": {
            "title": "Test Article 1",
            "url": "https://example.com/article1",
            "content": "This is test content",
            "timestamp": datetime.now().timestamp()
        },
        "https://example.com/article2": {
            "title": "Test Article 2",
            "url": "https://example.com/article2",
            "content": "This is more test content",
            "timestamp": datetime.now().timestamp()
        }
    }

    # Test saving and loading articles
    success = storage.save_articles(test_articles)
    print("Save articles: " + ("Success" if success else "Failed"))

    loaded_articles = storage.load_articles()
    print(f"Loaded {len(loaded_articles)} articles")

    # Test preferences
    test_preferences = {
        "ratings": {
            "https://example.com/article1": {
                "rating": 8,
                "feedback": "Great article",
                "timestamp": datetime.now().isoformat()
            }
        },
        "keyword_weights": {
            "python": 2.0,
            "machine-learning": 1.5
        }
    }

    success = storage.save_preferences(test_preferences)
    print("Save preferences: " + ("Success" if success else "Failed"))

    loaded_preferences = storage.load_preferences()
    print(f"Loaded preferences with {len(loaded_preferences.get('ratings', {}))} ratings")

    # Test embeddings
    test_embeddings = {
        "https://example.com/article1": {
            "embedding": [0.1, 0.2, 0.3, 0.4, 0.5],
            "model": "text-embedding-3-small",
            "created_at": datetime.now().isoformat()
        }
    }

    success = storage.save_embeddings(test_embeddings)
    print("Save embeddings: " + ("Success" if success else "Failed"))

    loaded_embeddings = storage.load_embeddings()
    print(f"Loaded {len(loaded_embeddings)} embeddings")

    # Test utility methods
    rated_articles = storage.get_rated_articles()
    print(f"Rated articles: {rated_articles}")

    is_rated = storage.is_article_rated("https://example.com/article1")
    print(f"Article 1 is rated: {is_rated}")

    embedding = storage.get_article_embedding("https://example.com/article1")
    if embedding:
        print(f"Article 1 embedding: {embedding[:3]}...")
    else:
        print("Article 1 embedding: None...")

    print("EDN storage test completed")


if __name__ == "__main__":
    main()
