;; Main curator integration module

(import os)
(import typing)
(import datetime)

(import hn-api)
(import content-fetcher)
(import html-parser)
(import summarizer)
(import embeddings)
(import storage)
(import preferences)
(import rating-ui)
(import logger)


(defclass Curator []
  "Main curator class that orchestrates the entire workflow"

  (defn __init__ [self &optional [config-file "config.edn"]]
    (setv self.config-file config-file)
    (setv self.logger (logger.setup-logging :log-level "INFO"))
    (setv self.error-handler (logger.ErrorHandler self.logger))
    (setv self.progress-tracker (logger.ProgressTracker self.logger))
    (self._load-config)
    (self._initialize-components))

  (defn _load-config [self]
    (try
      (if (os.path.exists self.config-file)
        (do
          (.info self.logger "Config file found, using defaults")
          (self._get-default-config))
        (do
          (.warning self.logger "Config file not found, using defaults")
          (self._get-default-config)))
      (except [Exception [e]]
        (.error self.logger "Error loading config")
        (self._get-default-config))))

  (defn _get-default-config [self]
    (setv self.config {
      "batch_size" 10
      "confidence_threshold" 4.0
      "openai_api_key" ""
      "summarization_method" "gpt-5-nano"
      "preferred_sources" ["github.com" "stackoverflow.com"]
      "blacklisted_sources" ["spam-site.com"]
      "topic_preferences" ["programming" "ai" "databases"]
      "keyword_weights" {"clojure" 2.0 "lisp" 1.5 "python" 1.2}}))

  (defn _initialize-components [self]
    (try
      (setv self.hn-api (hn-api.HackerNewsAPI))
      (setv self.content-fetcher (content-fetcher.ContentFetcher))
      (setv self.html-parser (html-parser.HTMLParser))
      (setv self.summarizer (summarizer.Summarizer :config self.config))
      (setv self.embedding-generator (embeddings.EmbeddingGenerator :config self.config))
      (setv self.storage (storage.EDNStorage))
      (setv self.preference-learner (preferences.PreferenceLearner :config self.config))
      (except [Exception [e]]
        (.handle-config-error self.error-handler e "component initialization")
        (raise))))

  (defn fetch-articles [self &optional [limit None]]
    (try
      (setv limit (or limit (.get self.config "batch_size" 10)))
      (.start-operation self.progress-tracker "fetch_articles")
      (.info self.logger "Fetching articles from Hacker News")
      (setv stories (.get-top-stories self.hn-api limit))
      (.info self.logger "Fetched stories from Hacker News")
      (setv articles [])
      (for [[i story] (enumerate stories)]
        (.update-operation self.progress-tracker "fetch_articles" (+ i 1) (len stories) "Processing article...")
        (setv article-data (self._process-story story))
        (when article-data
          (.append articles article-data)))
      (.complete-operation self.progress-tracker "fetch_articles")
      (.info self.logger "Successfully processed articles")
      articles
      (except [Exception [e]]
        (.handle-operation-error self.error-handler e "fetch_articles")
        [])))

  (defn _process-story [self story]
    (try
      (setv url (.get story "url"))
      (setv title (.get story "title" "Unknown"))
      (.debug self.logger "Fetching content")
      (setv content (.fetch-content self.content-fetcher url))
      (if content
        (do
          (setv parsed-content (.extract-main-content self.html-parser content url))
          (setv metadata (.get-article-metadata self.html-parser content url))
          {
            "title" title
            "url" url
            "content" parsed-content
            "metadata" metadata
            "timestamp" (datetime.datetime.now)
            "source" "hackernews"})
        (do
          (.warning self.logger "Failed to fetch content")
          None))
      (except [Exception [e]]
        (.handle-operation-error self.error-handler e "process_story")
        None)))

  (defn score-and-filter [self articles]
    (try
      (.start-operation self.progress-tracker "score_and_filter")
      (setv scored-articles [])
      (for [article articles]
        (.update-operation self.progress-tracker "score_and_filter" (+ 1 (len scored-articles)) (len articles) "Scoring article...")
        (setv score (.calculate-preference-score self.preference-learner article))
        (setv threshold (.get self.config "confidence_threshold" 4.0))
        (when (>= score threshold)
          (setv (get article "preference_score") score)
          (.append scored-articles article)))
      (.complete-operation self.progress-tracker "score_and_filter")
      (.info self.logger "Filtered articles")
      scored-articles
      (except [Exception [e]]
        (.handle-operation-error self.error-handler e "score_and_filter")
        [])))

  (defn run-rating-session [self articles]
    (try
      (.start-operation self.progress-tracker "rating_session")
      (.info self.logger "Starting rating session")
      (setv rating-ui (rating-ui.RatingInterface :articles articles :preference-learner self.preference-learner))
      (setv ratings (.run-rating-session rating-ui))
      (.complete-operation self.progress-tracker "rating_session")
      (.info self.logger "Completed rating session")
      ratings
      (except [Exception [e]]
        (.handle-operation-error self.error-handler e "rating_session")
        [])))

  (defn run-full-workflow [self &optional [limit None]]
    (try
      (.start-operation self.progress-tracker "full_workflow")
      (setv articles (self.fetch-articles limit))
      (setv scored-articles (self.score-and-filter articles))
      (setv ratings (self.run-rating-session scored-articles))
      (.save-articles self.storage articles)
      (.save-preferences self.storage self.preference-learner.preferences)
      (.save-embeddings self.storage self.embedding-generator.embeddings)
      (.complete-operation self.progress-tracker "full_workflow")
      (.info self.logger "Workflow completed successfully")
      {
        "articles" articles
        "scored_articles" scored-articles
        "ratings" ratings}
      (except [Exception [e]]
        (.handle-operation-error self.error-handler e "full_workflow")
        (.error self.logger "Workflow failed")
        {})))

  (defn get-system-status [self]
    (try
      (setv preferences (.load-preferences self.storage))
      (setv articles (.load-articles self.storage))
      (setv embeddings (.load-embeddings self.storage))
      (setv status "System status check complete")
      status
      (except [Exception [e]]
        (.handle-storage-error self.error-handler e "getting system status")
        "Error getting system status"))))


(defn main []
  "Test the curator system"
  (setv curator (Curator))
  (setv status (.get-system-status curator))
  (print "System status")
  (setv articles (.fetch-articles curator :limit 5))
  (print "Fetched articles")
  (setv scored-articles (.score-and-filter curator articles))
  (print "Scored and filtered articles")
  (when scored-articles
    (setv first-article (get scored-articles 0))
    (print "\nFirst article:")
    (print "  Title: ")
    (print "  Score: ")
    (print "  URL: ")))


(when (= __name__ "__main__")
  (main))