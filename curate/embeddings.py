"""
OpenAI embeddings generation module
Creates embeddings for articles using OpenAI text-embedding-3-small
"""

import numpy as np
from typing import List, Optional, Dict, Tuple
from openai import OpenAI
import json
from datetime import datetime


class EmbeddingGenerator:
    """Generates and manages embeddings for articles"""
    
    def __init__(self, api_key: str = "", model: str = "text-embedding-3-small"):
        """
        Initialize embedding generator
        
        Args:
            api_key: OpenAI API key
            model: Embedding model to use
        """
        self.api_key = api_key
        self.model = model
        self.client = None
        self.dimensions = 1536  # text-embedding-3-small dimensions
        
        if api_key:
            self.client = OpenAI(api_key=api_key)
    
    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """
        Generate embedding for given text
        
        Args:
            text: Text to generate embedding for
            
        Returns:
            Embedding vector or None if error
        """
        if not self.client:
            print("OpenAI client not initialized - no API key provided")
            return None
        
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
    
    def generate_article_embedding(self, article_data: Dict) -> Optional[Dict]:
        """
        Generate embedding for article data
        
        Args:
            article_data: Dictionary with article information
            
        Returns:
            Dictionary with embedding and metadata
        """
        # Determine text to embed (prefer summary, fallback to content)
        text_to_embed = ""
        
        if article_data.get('summary'):
            text_to_embed = article_data['summary']
        elif article_data.get('content'):
            # Use title + first part of content
            title = article_data.get('title', '')
            content = article_data['content'][:2000]  # Limit content length
            text_to_embed = f"{title}\n\n{content}"
        else:
            print("No content or summary available for embedding")
            return None
        
        embedding = self.generate_embedding(text_to_embed)
        if not embedding:
            return None
        
        return {
            'embedding': embedding,
            'model': self.model,
            'dimensions': len(embedding),
            'text_used': 'summary' if article_data.get('summary') else 'content',
            'created_at': datetime.now().isoformat(),
            'text_length': len(text_to_embed)
        }
    
    def calculate_cosine_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score (-1 to 1)
        """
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
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
            
        except Exception as e:
            print(f"Error calculating cosine similarity: {e}")
            return 0.0
    
    def find_similar_articles(self, target_embedding: List[float], 
                            article_embeddings: Dict[str, List[float]], 
                            top_k: int = 5) -> List[Tuple[str, float]]:
        """
        Find most similar articles to target embedding
        
        Args:
            target_embedding: Embedding to compare against
            article_embeddings: Dictionary of {article_url: embedding}
            top_k: Number of top similar articles to return
            
        Returns:
            List of (article_url, similarity_score) tuples
        """
        similarities = []
        
        for article_url, embedding in article_embeddings.items():
            similarity = self.calculate_cosine_similarity(target_embedding, embedding)
            similarities.append((article_url, similarity))
        
        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:top_k]
    
    def calculate_average_embedding(self, embeddings: List[List[float]]) -> Optional[List[float]]:
        """
        Calculate average embedding from list of embeddings
        
        Args:
            embeddings: List of embedding vectors
            
        Returns:
            Average embedding vector or None if error
        """
        if not embeddings:
            return None
        
        try:
            # Convert to numpy array and calculate mean
            embeddings_array = np.array(embeddings)
            average_embedding = np.mean(embeddings_array, axis=0)
            
            return average_embedding.tolist()
            
        except Exception as e:
            print(f"Error calculating average embedding: {e}")
            return None
    
    def cluster_embeddings(self, embeddings: Dict[str, List[float]], 
                          n_clusters: int = 5) -> Dict[str, int]:
        """
        Simple clustering of embeddings using k-means
        
        Args:
            embeddings: Dictionary of {article_url: embedding}
            n_clusters: Number of clusters
            
        Returns:
            Dictionary of {article_url: cluster_id}
        """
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
    
    def batch_generate_embeddings(self, texts: List[str]) -> List[Optional[List[float]]]:
        """
        Generate embeddings for multiple texts (more efficient than individual calls)
        
        Args:
            texts: List of texts to generate embeddings for
            
        Returns:
            List of embeddings (None for failed generations)
        """
        if not self.client:
            print("OpenAI client not initialized - no API key provided")
            return [None] * len(texts)
        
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
            return [None] * len(texts)


def main():
    """Test the embedding generator"""
    # Test without API key (will show error handling)
    generator = EmbeddingGenerator()
    
    test_text = "This is a test article about machine learning and artificial intelligence."
    
    print("Testing embedding generator...")
    
    # Test embedding generation (will fail without API key)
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
