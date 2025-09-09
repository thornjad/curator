;; EDN file storage module

(import os)
(import json)
(import [typing [Dict List Optional Any]])
(import [datetime [datetime]])
(import hy)  ;; Import Hy for EDN support


(defclass EDNStorage []
  "Handles EDN file storage operations"

  (defn __init__ [self base-path "."]
    (setv self.base-path base-path)
    (setv self.articles-file (os.path.join base-path "articles.edn"))
    (setv self.preferences-file (os.path.join base-path "preferences.edn"))
    (setv self.embeddings-file (os.path.join base-path "embeddings.edn")))

  (defn save-articles [self articles]
    (try
      ;; Convert to EDN format
      (setv edn-data (self._dict-to-edn articles))

      (with [f (open self.articles-file "w" :encoding "utf-8")]
        (.write f edn-data))

      True

      (except [Exception [e]]
        (print f"Error saving articles: {e}")
        False)))

  (defn load-articles [self]
    (try
      (if (not (os.path.exists self.articles-file))
        {}
        (do
          (with [f (open self.articles-file "r" :encoding "utf-8")]
            (setv content (.read f)))

          ;; Parse EDN content
          (setv articles (self._edn-to-dict content))
          articles)))

      (except [Exception [e]]
        (print f"Error loading articles: {e}")
        {})))

  (defn save-preferences [self preferences]
    (try
      (setv edn-data (self._dict-to-edn preferences))

      (with [f (open self.preferences-file "w" :encoding "utf-8")]
        (.write f edn-data))

      True

      (except [Exception [e]]
        (print f"Error saving preferences: {e}")
        False)))

  (defn load-preferences [self]
    (try
      (if (not (os.path.exists self.preferences-file))
        {}
        (do
          (with [f (open self.preferences-file "r" :encoding "utf-8")]
            (setv content (.read f)))

          (setv preferences (self._edn-to-dict content))
          preferences)))

      (except [Exception [e]]
        (print f"Error loading preferences: {e}")
        {})))

  (defn save-embeddings [self embeddings]
    (try
      (setv edn-data (self._dict-to-edn embeddings))

      (with [f (open self.embeddings-file "w" :encoding "utf-8")]
        (.write f edn-data))

      True

      (except [Exception [e]]
        (print f"Error saving embeddings: {e}")
        False)))

  (defn load-embeddings [self]
    (try
      (if (not (os.path.exists self.embeddings-file))
        {}
        (do
          (with [f (open self.embeddings-file "r" :encoding "utf-8")]
            (setv content (.read f)))

          (setv embeddings (self._edn-to-dict content))
          embeddings)))

      (except [Exception [e]]
        (print f"Error loading embeddings: {e}")
        {})))

  (defn add-article [self url article-data]
    (try
      (setv articles (self.load-articles))
      (setv (get articles url) article-data)
      (self.save-articles articles)

      (except [Exception [e]]
        (print f"Error adding article: {e}")
        False)))

  (defn add-rating [self url rating-data]
    (try
      (setv preferences (self.load-preferences))

      (when (not (in "ratings" preferences))
        (setv (get preferences "ratings") {}))

      (setv (get preferences "ratings" url) rating-data)
      (self.save-preferences preferences)

      (except [Exception [e]]
        (print f"Error adding rating: {e}")
        False)))

  (defn add-embedding [self url embedding-data]
    (try
      (setv embeddings (self.load-embeddings))
      (setv (get embeddings url) embedding-data)
      (self.save-embeddings embeddings)

      (except [Exception [e]]
        (print f"Error adding embedding: {e}")
        False)))

  (defn get-rated-articles [self]
    (setv preferences (self.load-preferences))
    (setv ratings (.get preferences "ratings" {}))
    (list (.keys ratings)))

  (defn is-article-rated [self url]
    (setv rated-articles (self.get-rated-articles))
    (in url rated-articles))

  (defn get-article-embedding [self url]
    (setv embeddings (self.load-embeddings))
    (setv article-embedding (.get embeddings url))
    (if article-embedding
      (.get article-embedding "embedding")
      None))

  (defn get-all-embeddings [self]
    (setv embeddings-data (self.load-embeddings))
    (setv embeddings {})

    (for [(, url data) (.items embeddings-data)]
      (when (in "embedding" data)
        (setv (get embeddings url) (.get data "embedding"))))

    embeddings)

  (defn cleanup-old-articles [self days-to-keep 30]
    (try
      (setv articles (self.load-articles))
      (setv embeddings (self.load-embeddings))

      (setv cutoff-date (- (.timestamp (datetime.now)) (* days-to-keep 24 60 60)))
      (setv removed-count 0)

      (setv urls-to-remove [])
      (for [(, url article-data) (.items articles)]
        (setv article-date (.get article-data "timestamp" 0))
        (when (< article-date cutoff-date)
          (.append urls-to-remove url)))

      ;; Remove old articles
      (for [url urls-to-remove]
        (.pop articles url None)
        (.pop embeddings url None)
        (setv removed-count (+ removed-count 1)))

      ;; Save updated data
      (self.save-articles articles)
      (self.save-embeddings embeddings)

      removed-count

      (except [Exception [e]]
        (print f"Error cleaning up old articles: {e}")
        0)))

  (defn _dict-to-edn [self data]
    ;; For now, use JSON format as a simple EDN-like representation
    ;; In a full implementation, you'd use a proper EDN library
    (json.dumps data :indent 2 :ensure-ascii False))

  (defn _edn-to-dict [self edn-content]
    ;; For now, parse as JSON
    ;; In a full implementation, you'd use a proper EDN parser
    (try
      (json.loads edn-content)
      (except [json.JSONDecodeError]
        ;; If JSON parsing fails, return empty dict
        {}))))


(defn main []
  "Test the EDN storage"
  (setv storage (EDNStorage))

  (print "Testing EDN storage...")

  ;; Test articles
  (setv test-articles {"https://example.com/article1" {"title" "Test Article 1"
                                                       "url" "https://example.com/article1"
                                                       "content" "This is test content"
                                                       "timestamp" (.timestamp (datetime.now))}
                       "https://example.com/article2" {"title" "Test Article 2"
                                                       "url" "https://example.com/article2"
                                                       "content" "This is more test content"
                                                       "timestamp" (.timestamp (datetime.now))}})

  ;; Test saving and loading articles
  (setv success (.save-articles storage test-articles))
  (print f"Save articles: {'Success' if success else 'Failed'}")

  (setv loaded-articles (.load-articles storage))
  (print f"Loaded {len loaded-articles} articles")

  ;; Test preferences
  (setv test-preferences {"ratings" {"https://example.com/article1" {"rating" 8
                                                                     "feedback" "Great article"
                                                                     "timestamp" (.isoformat (datetime.now))}}
                          "keyword_weights" {"python" 2.0
                                             "machine-learning" 1.5}})

  (setv success (.save-preferences storage test-preferences))
  (print f"Save preferences: {'Success' if success else 'Failed'}")

  (setv loaded-preferences (.load-preferences storage))
  (print f"Loaded preferences with {len (.get loaded-preferences 'ratings' {})} ratings")

  ;; Test embeddings
  (setv test-embeddings {"https://example.com/article1" {"embedding" [0.1 0.2 0.3 0.4 0.5]
                                                         "model" "text-embedding-3-small"
                                                         "created_at" (.isoformat (datetime.now))}})

  (setv success (.save-embeddings storage test-embeddings))
  (print f"Save embeddings: {'Success' if success else 'Failed'}")

  (setv loaded-embeddings (.load-embeddings storage))
  (print f"Loaded {len loaded-embeddings} embeddings")

  ;; Test utility methods
  (setv rated-articles (.get-rated-articles storage))
  (print f"Rated articles: {rated-articles}")

  (setv is-rated (.is-article-rated storage "https://example.com/article1"))
  (print f"Article 1 is rated: {is-rated}")

  (setv embedding (.get-article-embedding storage "https://example.com/article1"))
  (print f"Article 1 embedding: {embedding[:3] if embedding else 'None'}...")

  (print "EDN storage test completed"))


(when (= __name__ "__main__")
  (main))
