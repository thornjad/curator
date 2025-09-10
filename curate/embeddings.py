# OpenAI embeddings generation module

import numpy as np
import typing
import openai
from datetime import datetime


class EmbeddingGenerator:
    """Generates and manages embeddings for articles"""

    def __init__(self, config=None):
        self.config = config or {}
        self.api_key = self.config.get("openai_api_key", "")
        self.model = "text-embedding-3-small"
        self.client = None
        self.dimensions = 1536  # text-embedding-3-small dimensions
        self.embeddings = {}

        if self.api_key:
            self.client = openai.OpenAI(api_key=self.api_key)

    def generate_embedding(self, text: str):
        if not self.client:
            print("OpenAI client not initialized - no API key provided")
            return None
        else:
            try:
                # Truncate text if too long (max ~8000 tokens for text-embedding-3-small)
                if len(text) > 32000:  # Rough character limit
                    text = text[:32000]

                response = self.client.embeddings.create(
                    model=self.model,
                    input=text
                )

                embedding = response.data[0].embedding
                return embedding

            except Exception as e:
                print(f"Error generating embedding: {e}")
                return None

    def generate_article_embedding(self, article_data: dict):
        # Determine text to embed (prefer summary, fallback to content)
        text_to_embed = ""

        if article_data.get("summary"):
            text_to_embed = article_data.get("summary")
        elif article_data.get("content"):
            # Use title + first part of content
            title = article_data.get("title", "")
            content = article_data.get("content")[:2000]  # Limit content length
            text_to_embed = f"{title}\n\n{content}"
        else:
            print("No content or summary available for embedding")
            return None

        embedding = self.generate_embedding(text_to_embed)
        if not embedding:
            return None
        else:
            return {
                "embedding": embedding,
                "model": self.model,
                "dimensions": len(embedding),
                "text_used": "summary" if article_data.get("summary") else "content",
                "created_at": datetime.now().isoformat(),
                "text_length": len(text_to_embed)
            }

    def calculate_cosine_similarity(self, embedding1: list, embedding2: list) -> float:
        try:
            # Convert to numpy arrays
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)

            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)

            if norm1 == 0 or norm2 == 0:
                return 0.0
            else:
                similarity = dot_product / (norm1 * norm2)
                return float(similarity)
        except Exception as e:
            print(f"Error calculating cosine similarity: {e}")
            return 0.0

    def find_similar_articles(self, target_embedding: list, article_embeddings: dict, top_k: int = 5) -> list:
        similarities = []

        for article_url, embedding in article_embeddings.items():
            similarity = self.calculate_cosine_similarity(target_embedding, embedding)
            similarities.append([article_url, similarity])

        # Sort by similarity (descending)
        similarities = sorted(similarities, key=lambda x: x[1], reverse=True)

        return similarities[:top_k]

    def calculate_average_embedding(self, embeddings: list):
        if not embeddings:
            return None
        else:
            try:
                # Convert to numpy array and calculate mean
                embeddings_array = np.array(embeddings)
                average_embedding = np.mean(embeddings_array, axis=0)

                return average_embedding.tolist()

            except Exception as e:
                print(f"Error calculating average embedding: {e}")
                return None

    def cluster_embeddings(self, embeddings: dict, n_clusters: int = 5) -> dict:
        try:
            from sklearn.cluster import KMeans

            # Extract embeddings and URLs
            urls = list(embeddings.keys())
            embedding_vectors = list(embeddings.values())

            # Perform k-means clustering
            kmeans = KMeans(n_clusters=n_clusters, random_state=42)
            cluster_labels = kmeans.fit_predict(embedding_vectors)

            # Map URLs to cluster IDs
            url_to_cluster = {}
            for url, cluster_id in zip(urls, cluster_labels):
                url_to_cluster[url] = int(cluster_id)

            return url_to_cluster

        except ImportError:
            print("scikit-learn not available for clustering")
            return {}
        except Exception as e:
            print(f"Error clustering embeddings: {e}")
            return {}

    def batch_generate_embeddings(self, texts: list) -> list:
        if not self.client:
            print("OpenAI client not initialized - no API key provided")
            return [None for text in texts]
        else:
            try:
                # OpenAI supports batch processing
                response = self.client.embeddings.create(
                    model=self.model,
                    input=texts
                )

                embeddings = []
                for data in response.data:
                    embeddings.append(data.embedding)

                return embeddings

            except Exception as e:
                print(f"Error generating batch embeddings: {e}")
                return [None for text in texts]


def main():
    """Test the embedding generator"""
    generator = EmbeddingGenerator()

    test_text = "This is a test article about machine learning and artificial intelligence."

    print("Testing embedding generator...")

    embedding = generator.generate_embedding(test_text)
    if embedding:
        print(f"Generated embedding with {len(embedding)} dimensions")
        print(f"First 5 values: {embedding[:5]}")
    else:
        print("Embedding generation failed (no API key)")

    # Test cosine similarity with dummy embeddings
    dummy_embedding1 = [0.1, 0.2, 0.3, 0.4, 0.5]
    dummy_embedding2 = [0.1, 0.2, 0.3, 0.4, 0.5]  # Identical
    dummy_embedding3 = [-0.1, -0.2, -0.3, -0.4, -0.5]  # Opposite

    similarity1 = generator.calculate_cosine_similarity(dummy_embedding1, dummy_embedding2)
    similarity2 = generator.calculate_cosine_similarity(dummy_embedding1, dummy_embedding3)

    print(f"Similarity between identical embeddings: {similarity1:.3f}")
    print(f"Similarity between opposite embeddings: {similarity2:.3f}")

    # Test average embedding
    embeddings_list = [dummy_embedding1, dummy_embedding2, dummy_embedding3]
    avg_embedding = generator.calculate_average_embedding(embeddings_list)
    if avg_embedding:
        print(f"Average embedding: {avg_embedding}")

    print("Embedding generator test completed")


if __name__ == "__main__":
    main()