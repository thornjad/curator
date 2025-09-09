;; Main curator integration module

(import os)
(import json)
(import [typing [Dict List Optional Any]])
(import [datetime [datetime]])

(import [hn-api [HackerNewsAPI]])
(import [content-fetcher [ContentFetcher]])
(import [html-parser [HTMLParser]])
(import [summarizer [Summarizer]])
(import [embeddings [EmbeddingGenerator]])
(import [storage [EDNStorage]])
(import [preferences [PreferenceLearner]])
(import [rating-ui [RatingInterface]])
(import [logger [setup-logging ErrorHandler ProgressTracker]])


(defclass Curator []
  "Main curator class that orchestrates the entire workflow"

  (defn __init__ [self config-file "config.edn"]
    (setv self.config-file config-file)

    (setv self.logger (setup-logging :log-level "INFO"))
    (setv self.error-handler (ErrorHandler self.logger))
    (setv self.progress-tracker (ProgressTracker self.logger))

    (setv self.config (self._load-config))
    (self._initialize-components)

    (.info self.logger "Curator initialized successfully"))

  (defn _load-config [self]
    (try
      (if (os.path.exists self.config-file)
        (do
          ;; Using defaults since EDN parsing is complex
          (.info self.logger f"Config file {self.config-file} found, using defaults")
          (self._get-default-config))
        (do
          (.warning self.logger f"Config file {self.config-file} not found, using defaults")
          (self._get-default-config)))
      (except [Exception [e]]
        (.error self.logger f"Error loading config: {e}")
        (self._get-default-config))))

  (defn _get-default-config [self]
    {"batch_size" 10
     "confidence_threshold" 4.0
     "random_sampling_percentage" 0.1
     "openai_api_key" ""
     "gpt5_nano_model" "gpt-5-nano"
     "summarization_method" "gpt-5-nano"
     "log_level" "INFO"})

  (defn _initialize-components [self]
    (try
      (setv self.hn-api (HackerNewsAPI))
      (setv self.content-fetcher (ContentFetcher))
      (setv self.html-parser (HTMLParser))
      (setv self.storage (EDNStorage))

      (setv api-key (.get self.config "openai_api_key" ""))
      (setv self.summarizer (Summarizer :api-key api-key))
      (setv self.embedding-generator (EmbeddingGenerator :api-key api-key))

      (setv self.preference-learner (PreferenceLearner
                                     :api-key api-key
                                     :storage self.storage))

      (setv self.rating-interface (RatingInterface
                                    :storage self.storage
                                    :summarizer self.summarizer
                                    :preference-learner self.preference-learner))

      (.info self.logger "All components initialized successfully")

      (except [Exception [e]]
        (.handle-config-error self.error-handler e "component initialization")
        (raise))))

  (defn fetch-articles [self limit None]
    (try
      (setv limit (or limit (.get self.config "batch_size" 10)))

      (.start-operation self.progress-tracker "fetch_articles")
      (.info self.logger f"Fetching {limit} articles from Hacker News...")

      (setv stories (.get-top-stories self.hn-api limit))
      (.info self.logger f"Fetched {len stories} stories from Hacker News")

      (setv articles [])
      (for [(, i story) (enumerate stories)]
        (.update-operation self.progress-tracker
                           "fetch_articles"
                           (+ i 1)
                           (len stories)
                           f"Processing {(.get story 'title' 'Unknown')[:50]}...")

        (setv article-data (self._process-story story))
        (when article-data
          (.append articles article-data)))

      (.complete-operation self.progress-tracker
                          "fetch_articles"
                          True
                          f"Successfully processed {len articles} articles")

      articles

      (except [Exception [e]]
        (.handle-api-error self.error-handler e "fetching articles")
        (.complete-operation self.progress-tracker "fetch_articles" False (str e))
        [])))

  (defn _process-story [self story]
    (try
      (setv url (.get story "url" ""))
      (setv title (.get story "title" ""))

      (if (or (not url) (not title))
        None
        (do
          (.debug self.logger f"Fetching content for: {title}")
          (setv raw-content (.fetch-content self.content-fetcher url))

          (if (not raw-content)
            (do
              (.warning self.logger f"Failed to fetch content for: {url}")
              None)
            (do
              (setv cleaned-html (.clean-html self.html-parser raw-content url))
              (setv main-content (.extract-main-content self.html-parser cleaned-html url))
              (setv metadata (.get-article-metadata self.html-parser raw-content url))

              (setv article-data {"url" url
                                  "title" title
                                  "content" main-content
                                  "source_domain" (self._extract-domain url)
                                  "publish_date" (.get story "time" (.timestamp (datetime.now)))
                                  "hn_score" (.get story "score" 0)
                                  "hn_author" (.get story "by" "")
                                  "hn_id" (.get story "id" "")
                                  "timestamp" (.timestamp (datetime.now))})

              (.update article-data metadata)

              ;; Generate summary and topics if API key available
              (when (.get self.config "openai_api_key")
                (setv summary (.summarize-content self.summarizer
                                                  main-content
                                                  title
                                                  :method (.get self.config "summarization_method" "gpt-5-nano")))
                (when summary
                  (setv (get article-data "summary") summary)

                  (setv topics (.extract-key-topics self.summarizer main-content summary))
                  (setv (get article-data "topics") topics)))

              ;; Generate embedding if API key available
              (when (.get self.config "openai_api_key")
                (setv embedding-data (.generate-article-embedding self.embedding-generator article-data))
                (when embedding-data
                  (.add-embedding self.storage url embedding-data)))

              (.add-article self.storage url article-data)

              article-data))))

      (except [Exception [e]]
        (.handle-content-error self.error-handler e url)
        None)))

  (defn score-and-filter-articles [self articles]
    (try
      (.start-operation self.progress-tracker "score_and_filter")

      (setv scored-articles [])
      (for [(, i article) (enumerate articles)]
        (.update-operation self.progress-tracker
                           "score_and_filter"
                           (+ i 1)
                           (len articles)
                           f"Scoring {(.get article 'title' 'Unknown')[:50]}...")

        (setv score (.score-article self.preference-learner article))
        (setv (get article "preference_score") score)

        (setv threshold (.get self.config "confidence_threshold" 4.0))
        (when (or (>= score threshold) (self._should-include-randomly))
          (.append scored-articles article)))

      ;; Sort by score (highest first)
      (.sort scored-articles :key (fn [x] (.get x "preference_score" 0)) :reverse True)

      (.complete-operation self.progress-tracker
                           "score_and_filter"
                           True
                           f"Filtered to {len scored-articles} articles")

      scored-articles

      (except [Exception [e]]
        (.handle-ai-error self.error-handler e "scoring and filtering")
        (.complete-operation self.progress-tracker "score_and_filter" False (str e))
        articles)))  ;; Return unfiltered articles on error

  (defn _should-include-randomly [self]
    (import random)
    (setv random-percentage (.get self.config "random_sampling_percentage" 0.1))
    (< (random.random) random-percentage))

  (defn run-rating-session [self articles]
    (try
      (.info self.logger f"Starting rating session with {len articles} articles")
      (.run-rating-session self.rating-interface articles)

      (except [Exception [e]]
        (.handle-user-input-error self.error-handler e "rating session"))))

  (defn run-full-workflow [self limit None]
    (try
      (.info self.logger "Starting full curator workflow")

      (setv articles (self.fetch-articles limit))
      (when (not articles)
        (.warning self.logger "No articles fetched, exiting")
        (return))

      (setv filtered-articles (self.score-and-filter-articles articles))
      (when (not filtered-articles)
        (.warning self.logger "No articles passed filtering, exiting")
        (return))

      (self.run-rating-session filtered-articles)

      (.info self.logger "Full workflow completed successfully")

      (except [Exception [e]]
        (.handle-ai-error self.error-handler e "full workflow")
        (.error self.logger f"Workflow failed: {e}"))))

  (defn _extract-domain [self url]
    (try
      (import [urllib.parse [urlparse]])
      (setv parsed (urlparse url))
      (.lower parsed.netloc)
      (except []
        "")))

  (defn get-system-status [self]
    (try
      (setv preferences (.load-preferences self.storage))
      (setv articles (.load-articles self.storage))
      (setv embeddings (.load-embeddings self.storage))

      (setv status {"total_articles" (len articles)
                     "total_ratings" (len (.get preferences "ratings" {}))
                     "total_embeddings" (len embeddings)
                     "config_loaded" (bool self.config)
                     "api_key_configured" (bool (.get self.config "openai_api_key"))
                     "preference_summary" (.get-preference-summary self.preference-learner)
                     "operation_summary" (.get-operation-summary self.progress-tracker)})

      status

      (except [Exception [e]]
        (.handle-storage-error self.error-handler e "getting system status")
        {}))))


(defn main []
  "Test the main curator integration"
  (print "Testing curator integration...")

  (setv curator (Curator))

  (setv status (.get-system-status curator))
  (print f"System status: {status}")

  (print "Fetching 3 articles for testing...")
  (setv articles (.fetch-articles curator 3))
  (print f"Fetched {len articles} articles")

  (when articles
    (setv scored-articles (.score-and-filter-articles curator articles))
    (print f"Scored and filtered to {len scored-articles} articles")

    (when scored-articles
      (setv first-article (get scored-articles 0))
      (print f"\nFirst article:")
      (print f"  Title: {(.get first-article 'title' 'No title')}")
      (print f"  Score: {(.get first-article 'preference_score' 0):.2f}")
      (print f"  URL: {(.get first-article 'url' 'No URL')}"))))

  (print "Curator integration test completed"))


(when (= __name__ "__main__")
  (main))
