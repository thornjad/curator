;; Preference learning and management module

(import re)
(import [typing [Dict List Optional Any Tuple]])
(import [datetime [datetime]])
(import [collections [defaultdict]])
(import numpy :as np)
(import [openai [OpenAI]])


(defclass PreferenceLearner []
  "Learns and manages user preferences from ratings and feedback"

  (defn __init__ [self api-key "" storage None]
    (setv self.api-key api-key)
    (setv self.storage storage)
    (setv self.client None)

    (when api-key
      (setv self.client (OpenAI :api-key api-key))))

  (defn process-rating [self url rating feedback ""]
    (try
      ;; Get article data
      (setv articles (.load-articles self.storage))
      (setv article-data (.get articles url {}))

      (if (not article-data)
        (do
          (print f"No article data found for {url}")
          False)
        (do
          ;; Create rating data
          (setv rating-data {"rating" rating
                             "feedback" feedback
                             "timestamp" (.isoformat (datetime.now))
                             "url" url
                             "title" (.get article-data "title" "")
                             "source_domain" (self._extract-domain url)})

          ;; Save rating
          (.add-rating self.storage url rating-data)

          ;; Update preferences based on rating
          (self._update-preferences-from-rating rating-data article-data)

          ;; If feedback provided, analyze it
          (when (.strip feedback)
            (self._analyze-feedback rating-data article-data))

          True)))

      (except [Exception [e]]
        (print f"Error processing rating: {e}")
        False)))

  (defn _update-preferences-from-rating [self rating-data article-data]
    (try
      (setv preferences (.load-preferences self.storage))

      ;; Initialize preference structures if needed
      (when (not (in "source_preferences" preferences))
        (setv (get preferences "source_preferences") {}))
      (when (not (in "keyword_weights" preferences))
        (setv (get preferences "keyword_weights") {}))
      (when (not (in "topic_preferences" preferences))
        (setv (get preferences "topic_preferences") {}))
      (when (not (in "sentiment_preferences" preferences))
        (setv (get preferences "sentiment_preferences") {}))

      (setv rating (.get rating-data "rating"))
      (setv source-domain (.get rating-data "source_domain"))

      ;; Update source preferences
      (self._update-source-preferences preferences source-domain rating)

      ;; Update keyword preferences
      (self._update-keyword-preferences preferences article-data rating)

      ;; Update topic preferences
      (self._update-topic-preferences preferences article-data rating)

      ;; Save updated preferences
      (.save-preferences self.storage preferences)

      (except [Exception [e]]
        (print f"Error updating preferences from rating: {e}"))))

  (defn _analyze-feedback [self rating-data article-data]
    (when (not self.client)
      (return))

    (try
      (setv feedback (.get rating-data "feedback"))
      (setv rating (.get rating-data "rating"))

      (setv prompt f"Analyze this user feedback for an article rating. Extract:\n1. Specific topics mentioned\n2. Keywords that indicate preferences\n3. Sentiment indicators\n4. Technical areas of interest\n\nRating: {rating}/10\nFeedback: \"{feedback}\"\nArticle Title: {(.get article-data 'title' '')}\n\nProvide structured analysis focusing on what the user liked/disliked.")

      (setv response (.create self.client.chat.completions
                              :model "gpt-5-nano"
                              :messages [{"role" "system" "content" "You are an expert at analyzing user feedback to extract preference patterns. Focus on specific topics, keywords, and sentiment."}
                                         {"role" "user" "content" prompt}]
                              :max-tokens 200
                              :temperature 0.1))

      (setv analysis (.strip (.content (.message (get response.choices 0)))))

      ;; Update preferences based on analysis
      (self._update-preferences-from-analysis analysis rating-data article-data)

      (except [Exception [e]]
        (print f"Error analyzing feedback: {e}"))))

  (defn _update-preferences-from-analysis [self analysis rating-data article-data]
    (try
      (setv preferences (.load-preferences self.storage))
      (setv rating (.get rating-data "rating"))

      ;; Extract topics and keywords from analysis
      (setv topics (self._extract-topics-from-text analysis))
      (setv keywords (self._extract-keywords-from-text analysis))

      ;; Update preferences based on rating
      (setv weight-adjustment (* (- rating 5) 0.1))  ;; Scale adjustment based on rating

      ;; Update topic preferences
      (for [topic topics]
        (when (not (in topic (.get preferences "topic_preferences" {})))
          (setv (get preferences "topic_preferences" topic) 1.0))
        (setv (get preferences "topic_preferences" topic) (+ (get preferences "topic_preferences" topic) weight-adjustment)))

      ;; Update keyword preferences
      (for [keyword keywords]
        (when (not (in keyword (.get preferences "keyword_weights" {})))
          (setv (get preferences "keyword_weights" keyword) 1.0))
        (setv (get preferences "keyword_weights" keyword) (+ (get preferences "keyword_weights" keyword) weight-adjustment)))

      (.save-preferences self.storage preferences)

      (except [Exception [e]]
        (print f"Error updating preferences from analysis: {e}"))))

  (defn _update-source-preferences [self preferences source-domain rating]
    (when (not (in source-domain (.get preferences "source_preferences" {})))
      (setv (get preferences "source_preferences" source-domain) {"total_ratings" 0
                                                                  "sum_ratings" 0
                                                                  "average_rating" 5.0
                                                                  "weight" 1.0}))

    (setv source-pref (get preferences "source_preferences" source-domain))
    (setv (get source-pref "total_ratings") (+ (get source-pref "total_ratings") 1))
    (setv (get source-pref "sum_ratings") (+ (get source-pref "sum_ratings") rating))
    (setv (get source-pref "average_rating") (/ (get source-pref "sum_ratings") (get source-pref "total_ratings")))

    ;; Adjust weight based on average rating
    (setv (get source-pref "weight") (max 0.1 (min 2.0 (/ (get source-pref "average_rating") 5.0)))))

  (defn _update-keyword-preferences [self preferences article-data rating]
    ;; Extract keywords from title and content
    (setv title (.get article-data "title" ""))
    (setv content (.get article-data "content" ""))

    (setv keywords (self._extract-keywords-from-text f"{title} {content}"))

    (setv weight-adjustment (* (- rating 5) 0.05))  ;; Smaller adjustment for keywords

    (for [keyword keywords]
      (when (not (in keyword (.get preferences "keyword_weights" {})))
        (setv (get preferences "keyword_weights" keyword) 1.0))
      (setv (get preferences "keyword_weights" keyword) (+ (get preferences "keyword_weights" keyword) weight-adjustment))
      ;; Keep weights in reasonable range
      (setv (get preferences "keyword_weights" keyword) (max 0.1 (min 3.0 (get preferences "keyword_weights" keyword)))))

  (defn _update-topic-preferences [self preferences article-data rating]
    ;; Extract topics from article data
    (setv topics (.get article-data "topics" []))

    (setv weight-adjustment (* (- rating 5) 0.1))

    (for [topic topics]
      (when (not (in topic (.get preferences "topic_preferences" {})))
        (setv (get preferences "topic_preferences" topic) 1.0))
      (setv (get preferences "topic_preferences" topic) (+ (get preferences "topic_preferences" topic) weight-adjustment))
      ;; Keep weights in reasonable range
      (setv (get preferences "topic_preferences" topic) (max 0.1 (min 3.0 (get preferences "topic_preferences" topic)))))

  (defn score-article [self article-data]
    (try
      (setv preferences (.load-preferences self.storage))
      (setv score 0.0)

      ;; Source scoring
      (setv url (.get article-data "url" ""))
      (setv source-domain (self._extract-domain url))
      (setv source-prefs (.get preferences "source_preferences" {}))

      (when (in source-domain source-prefs)
        (setv source-score (get source-prefs source-domain "weight"))
        (setv score (+ score (* source-score 2.0))))  ;; Weight source preferences heavily

      ;; Keyword scoring
      (setv title (.get article-data "title" ""))
      (setv content (.get article-data "content" ""))
      (setv keywords (self._extract-keywords-from-text f"{title} {content}"))
      (setv keyword-weights (.get preferences "keyword_weights" {}))

      (setv keyword-score 0.0)
      (for [keyword keywords]
        (when (in keyword keyword-weights)
          (setv keyword-score (+ keyword-score (get keyword-weights keyword)))))

      (when keywords
        (setv keyword-score (/ keyword-score (len keywords))))
      (setv score (+ score keyword-score))

      ;; Topic scoring
      (setv topics (.get article-data "topics" []))
      (setv topic-preferences (.get preferences "topic_preferences" {}))

      (setv topic-score 0.0)
      (for [topic topics]
        (when (in topic topic-preferences)
          (setv topic-score (+ topic-score (get topic-preferences topic)))))

      (when topics
        (setv topic-score (/ topic-score (len topics))))
      (setv score (+ score topic-score))

      ;; Embedding similarity scoring
      (setv embedding-score (self._calculate-embedding-similarity-score article-data))
      (setv score (+ score (* embedding-score 1.5)))  ;; Weight embedding similarity

      score

      (except [Exception [e]]
        (print f"Error scoring article: {e}")
        0.0)))

  (defn _calculate-embedding-similarity-score [self article-data]
    (try
      ;; Get article embedding
      (setv url (.get article-data "url" ""))
      (setv article-embedding (.get-article-embedding self.storage url))

      (if (not article-embedding)
        0.0
        (do
          ;; Get all embeddings
          (setv all-embeddings (.get-all-embeddings self.storage))

          ;; Get preferences to find highly-rated articles
          (setv preferences (.load-preferences self.storage))
          (setv ratings (.get preferences "ratings" {}))

          ;; Separate positive and negative embeddings
          (setv positive-embeddings [])
          (setv negative-embeddings [])

          (for [(, rated-url rating-data) (.items ratings)]
            (when (in rated-url all-embeddings)
              (setv rating (.get rating-data "rating" 5))
              (if (>= rating 7)  ;; High rating
                (.append positive-embeddings (get all-embeddings rated-url))
                (when (<= rating 3)  ;; Low rating
                  (.append negative-embeddings (get all-embeddings rated-url))))))

          ;; Calculate similarity scores
          (setv positive-similarity 0.0)
          (setv negative-similarity 0.0)

          (when positive-embeddings
            (import [embeddings [EmbeddingGenerator]])
            (setv generator (EmbeddingGenerator))

            (for [pos-emb positive-embeddings]
              (setv similarity (.calculate-cosine-similarity generator article-embedding pos-emb))
              (setv positive-similarity (+ positive-similarity similarity)))

            (setv positive-similarity (/ positive-similarity (len positive-embeddings))))

          (when negative-embeddings
            (import [embeddings [EmbeddingGenerator]])
            (setv generator (EmbeddingGenerator))

            (for [neg-emb negative-embeddings]
              (setv similarity (.calculate-cosine-similarity generator article-embedding neg-emb))
              (setv negative-similarity (+ negative-similarity similarity)))

            (setv negative-similarity (/ negative-similarity (len negative-embeddings))))

          ;; Return net similarity (positive - negative)
          (- positive-similarity negative-similarity)))

      (except [Exception [e]]
        (print f"Error calculating embedding similarity: {e}")
        0.0)))

  (defn _extract-domain [self url]
    (try
      (import [urllib.parse [urlparse]])
      (setv parsed (urlparse url))
      (.lower parsed.netloc)
      (except []
        "")))

  (defn _extract-keywords-from-text [self text]
    ;; Simple keyword extraction - in production, use more sophisticated NLP
    (setv words (re.findall r"\b[a-zA-Z]{3,}\b" (.lower text)))

    ;; Filter out common words
    (setv stop-words {"the" "and" "for" "are" "but" "not" "you" "all" "can" "had" "her" "was" "one" "our" "out" "day" "get" "has" "him" "his" "how" "its" "may" "new" "now" "old" "see" "two" "who" "boy" "did" "man" "men" "put" "say" "she" "too" "use"})

    (setv keywords (lfor word words :if (and (not (in word stop-words)) (> (len word) 3)) word))

    ;; Return most common keywords
    (import [collections [Counter]])
    (setv word-counts (Counter keywords))
    (lfor (, word count) (.most-common word-counts 10) word))

  (defn _extract-topics-from-text [self text]
    ;; Simple topic extraction - in production, use more sophisticated NLP
    (setv topics [])

    ;; Common tech topics
    (setv tech-topics {"programming" "python" "javascript" "java" "c++" "rust" "go" "clojure" "lisp"
                       "machine-learning" "ai" "artificial-intelligence" "deep-learning" "neural-networks"
                       "web-development" "frontend" "backend" "fullstack" "react" "angular" "vue"
                       "databases" "sql" "nosql" "postgresql" "mongodb" "redis"
                       "devops" "docker" "kubernetes" "aws" "cloud" "microservices"
                       "security" "cryptography" "blockchain" "bitcoin" "ethereum"
                       "mobile" "ios" "android" "react-native" "flutter"
                       "data-science" "analytics" "visualization" "statistics"})

    (setv text-lower (.lower text))
    (for [topic tech-topics]
      (when (in topic text-lower)
        (.append topics topic)))

    topics)

  (defn get-preference-summary [self]
    (try
      (setv preferences (.load-preferences self.storage))

      (setv summary {"total_ratings" (len (.get preferences "ratings" {}))
                     "source_preferences" (len (.get preferences "source_preferences" {}))
                     "keyword_preferences" (len (.get preferences "keyword_weights" {}))
                     "topic_preferences" (len (.get preferences "topic_preferences" {}))
                     "top_sources" []
                     "top_keywords" []
                     "top_topics" []})

      ;; Get top sources
      (setv source-prefs (.get preferences "source_preferences" {}))
      (setv top-sources (sorted (.items source-prefs) :key (fn [x] (get x 1 "average_rating")) :reverse True))
      (setv (get summary "top_sources") (lfor (, domain data) (cut top-sources 5) (, domain (get data "average_rating"))))

      ;; Get top keywords
      (setv keyword-weights (.get preferences "keyword_weights" {}))
      (setv top-keywords (sorted (.items keyword-weights) :key (fn [x] (get x 1)) :reverse True))
      (setv (get summary "top_keywords") (cut top-keywords 10))

      ;; Get top topics
      (setv topic-preferences (.get preferences "topic_preferences" {}))
      (setv top-topics (sorted (.items topic-preferences) :key (fn [x] (get x 1)) :reverse True))
      (setv (get summary "top_topics") (cut top-topics 10))

      summary

      (except [Exception [e]]
        (print f"Error getting preference summary: {e}")
        {}))))


(defn main []
  "Test the preference learner"
  (import [storage [EDNStorage]])

  (setv storage (EDNStorage))
  (setv learner (PreferenceLearner :storage storage))

  (print "Testing preference learner...")

  ;; Test with sample article data
  (setv test-article {"url" "https://example.com/test"
                      "title" "Python Machine Learning Tutorial"
                      "content" "This article covers machine learning with Python, including neural networks and deep learning."
                      "topics" ["python" "machine-learning" "neural-networks"]})

  ;; Test rating processing
  (setv success (.process-rating learner
                                 (get test-article "url")
                                 8
                                 "Great tutorial on machine learning with Python!"))
  (print f"Process rating: {'Success' if success else 'Failed'}")

  ;; Test article scoring
  (setv score (.score-article learner test-article))
  (print f"Article score: {score:.2f}")

  ;; Test preference summary
  (setv summary (.get-preference-summary learner))
  (print f"Preference summary: {summary}")

  (print "Preference learner test completed"))


(when (= __name__ "__main__")
  (main))
