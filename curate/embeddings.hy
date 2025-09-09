;; OpenAI embeddings generation module

(import numpy :as np)
(import [typing [List Optional Dict Tuple]])
(import [openai [OpenAI]])
(import json)
(import [datetime [datetime]])


(defclass EmbeddingGenerator []
  "Generates and manages embeddings for articles"

  (defn __init__ [self api-key "" model "text-embedding-3-small"]
    (setv self.api-key api-key)
    (setv self.model model)
    (setv self.client None)
    (setv self.dimensions 1536)  ;; text-embedding-3-small dimensions

    (when api-key
      (setv self.client (OpenAI :api-key api-key))))

  (defn generate-embedding [self text]
    (if (not self.client)
      (do
        (print "OpenAI client not initialized - no API key provided")
        None)
      (try
        ;; Truncate text if too long (max ~8000 tokens for text-embedding-3-small)
        (when (> (len text) 32000)  ;; Rough character limit
          (setv text (cut text 32000)))

        (setv response (.create self.client.embeddings
                                :model self.model
                                :input text))

        (setv embedding (get response.data 0).embedding)
        embedding

        (except [Exception [e]]
          (print f"Error generating embedding: {e}")
          None))))

  (defn generate-article-embedding [self article-data]
    ;; Determine text to embed (prefer summary, fallback to content)
    (setv text-to-embed "")

    (if (.get article-data "summary")
      (setv text-to-embed (.get article-data "summary"))
      (if (.get article-data "content")
        ;; Use title + first part of content
        (setv title (.get article-data "title" ""))
        (setv content (cut (.get article-data "content") 2000))  ;; Limit content length
        (setv text-to-embed f"{title}\n\n{content}")
        (do
          (print "No content or summary available for embedding")
          (return None))))

    (setv embedding (self.generate-embedding text-to-embed))
    (if (not embedding)
      None
      {"embedding" embedding
       "model" self.model
       "dimensions" (len embedding)
       "text_used" (if (.get article-data "summary") "summary" "content")
       "created_at" (.isoformat (datetime.now))
       "text_length" (len text-to-embed)}))

  (defn calculate-cosine-similarity [self embedding1 embedding2]
    (try
      ;; Convert to numpy arrays
      (setv vec1 (np.array embedding1))
      (setv vec2 (np.array embedding2))

      ;; Calculate cosine similarity
      (setv dot-product (np.dot vec1 vec2))
      (setv norm1 (np.linalg.norm vec1))
      (setv norm2 (np.linalg.norm vec2))

      (if (or (= norm1 0) (= norm2 0))
        0.0
        (setv similarity (/ dot-product (* norm1 norm2)))
        (float similarity)))

      (except [Exception [e]]
        (print f"Error calculating cosine similarity: {e}")
        0.0)))

  (defn find-similar-articles [self target-embedding article-embeddings top-k 5]
    (setv similarities [])

    (for [(, article-url embedding) (.items article-embeddings)]
      (setv similarity (self.calculate-cosine-similarity target-embedding embedding))
      (.append similarities (, article-url similarity)))

    ;; Sort by similarity (descending)
    (.sort similarities :key (fn [x] (get x 1)) :reverse True)

    (cut similarities top-k))

  (defn calculate-average-embedding [self embeddings]
    (if (not embeddings)
      None
      (try
        ;; Convert to numpy array and calculate mean
        (setv embeddings-array (np.array embeddings))
        (setv average-embedding (np.mean embeddings-array :axis 0))

        (.tolist average-embedding)

        (except [Exception [e]]
          (print f"Error calculating average embedding: {e}")
          None))))

  (defn cluster-embeddings [self embeddings n-clusters 5]
    (try
      (import [sklearn.cluster [KMeans]])

      ;; Extract embeddings and URLs
      (setv urls (list (.keys embeddings)))
      (setv embedding-vectors (list (.values embeddings)))

      ;; Perform k-means clustering
      (setv kmeans (KMeans :n-clusters n-clusters :random-state 42))
      (setv cluster-labels (.fit-predict kmeans embedding-vectors))

      ;; Map URLs to cluster IDs
      (setv url-to-cluster {})
      (for [(, url cluster-id) (zip urls cluster-labels)]
        (setv (get url-to-cluster url) (int cluster-id)))

      url-to-cluster

      (except [ImportError]
        (print "scikit-learn not available for clustering")
        {})
      (except [Exception [e]]
        (print f"Error clustering embeddings: {e}")
        {})))

  (defn batch-generate-embeddings [self texts]
    (if (not self.client)
      (do
        (print "OpenAI client not initialized - no API key provided")
        (lfor text texts None))
      (try
        ;; OpenAI supports batch processing
        (setv response (.create self.client.embeddings
                                :model self.model
                                :input texts))

        (setv embeddings [])
        (for [data response.data]
          (.append embeddings data.embedding))

        embeddings

        (except [Exception [e]]
          (print f"Error generating batch embeddings: {e}")
          (lfor text texts None)))))


(defn main []
  "Test the embedding generator"
  (setv generator (EmbeddingGenerator))

  (setv test-text "This is a test article about machine learning and artificial intelligence.")

  (print "Testing embedding generator...")

  (setv embedding (.generate-embedding generator test-text))
  (if embedding
    (do
      (print f"Generated embedding with {len embedding} dimensions")
      (print f"First 5 values: {embedding[:5]}"))
    (print "Embedding generation failed (no API key)"))

  ;; Test cosine similarity with dummy embeddings
  (setv dummy-embedding1 [0.1 0.2 0.3 0.4 0.5])
  (setv dummy-embedding2 [0.1 0.2 0.3 0.4 0.5])  ;; Identical
  (setv dummy-embedding3 [-0.1 -0.2 -0.3 -0.4 -0.5])  ;; Opposite

  (setv similarity1 (.calculate-cosine-similarity generator dummy-embedding1 dummy-embedding2))
  (setv similarity2 (.calculate-cosine-similarity generator dummy-embedding1 dummy-embedding3))

  (print f"Similarity between identical embeddings: {similarity1:.3f}")
  (print f"Similarity between opposite embeddings: {similarity2:.3f}")

  ;; Test average embedding
  (setv embeddings-list [dummy-embedding1 dummy-embedding2 dummy-embedding3])
  (setv avg-embedding (.calculate-average-embedding generator embeddings-list))
  (if avg-embedding
    (print f"Average embedding: {avg-embedding}"))

  (print "Embedding generator test completed"))


(when (= __name__ "__main__")
  (main))
