;; Terminal rating interface module

(import sys)
(import time)
(import [typing [Dict List Optional Any]])
(import [datetime [datetime]])


(defclass RatingInterface []
  "Terminal-based rating interface"

  (defn __init__ [self storage None summarizer None preference-learner None]
    (setv self.storage storage)
    (setv self.summarizer summarizer)
    (setv self.preference-learner preference-learner))

  (defn display-article [self article-data]
    (print "\n" "=" 80)
    (print f"Title: {(.get article-data 'title' 'No title')}")
    (print f"URL: {(.get article-data 'url' 'No URL')}")
    (print f"Source: {(.get article-data 'source_domain' 'Unknown')}")
    (print f"Date: {(.get article-data 'publish_date' 'Unknown')}")

    ;; Display summary if available
    (setv summary (.get article-data "summary" ""))
    (when summary
      (print f"\nSummary:")
      (print "-" 40)
      (print summary)
      (print "-" 40))

    ;; Display topics if available
    (setv topics (.get article-data "topics" []))
    (when topics
      (print f"\nTopics: {', '.join topics}"))

    (print "=" 80))

  (defn get-user-rating [self]
    (while True
      (try
        (setv user-input (.strip (input "\nRating (0-10): ")))

        (when (not user-input)
          (continue))

        ;; Extract rating (first number in input)
        (setv rating-str "")
        (setv feedback "")

        (for [(, i char) (enumerate user-input)]
          (if (or (.isdigit char) (= char "."))
            (setv rating-str (+ rating-str char))
            (do
              (setv feedback (.strip (cut user-input i)))
              (break))))

        (when (not rating-str)
          (print "Please enter a rating (0-10)")
          (continue))

        (setv rating (float rating-str))

        (if (or (< rating 0) (> rating 10))
          (print "Rating must be between 0 and 10")
          (continue))

        (return (, (int rating) feedback)))

        (except [ValueError]
          (print "Please enter a valid number")
          (continue))
        (except [KeyboardInterrupt]
          (print "\nExiting...")
          (sys.exit 0))))

  (defn get-user-action [self]
    (while True
      (try
        (print "\nOptions:")
        (print "  r - Rate this article")
        (print "  s - Skip with rating")
        (print "  n - Skip without saving")
        (print "  q - Quit")

        (setv choice (.strip (.lower (input "Choice: "))))

        (if (in choice ["r" "rate"])
          "rate"
          (if (in choice ["s" "skip"])
            "skip_with_rating"
            (if (in choice ["n" "next"])
              "skip_without_saving"
              (if (in choice ["q" "quit" "exit"])
                "quit"
                (do
                  (print "Invalid choice. Please enter r, s, n, or q.")
                  (continue)))))))

        (except [KeyboardInterrupt]
          (print "\nExiting...")
          (sys.exit 0))))

  (defn process-article-rating [self article-data]
    (setv url (.get article-data "url" ""))

    ;; Check if article already rated
    (when (and self.storage (.is-article-rated self.storage url))
      (print f"\nArticle already rated. Skipping...")
      (return True))

    ;; Display article
    (self.display-article article-data)

    ;; Get user action
    (setv action (self.get-user-action))

    (if (= action "quit")
      False
      (if (= action "skip_without_saving")
        True
        (if (in action ["rate" "skip_with_rating"])
          ;; Get rating
          (setv (, rating feedback) (self.get-user-rating))

          ;; Process rating
          (if self.preference-learner
            (do
              (setv success (.process-rating self.preference-learner url rating feedback))
              (if success
                (do
                  (print f"\n✓ Rating saved: {rating}/10")
                  (when feedback
                    (print f"✓ Feedback: {feedback}")))
                (print "\n✗ Failed to save rating")))
            (do
              (print f"\nRating: {rating}/10")
              (when feedback
                (print f"Feedback: {feedback}"))))

          True))))

  (defn show-progress [self current total article-title ""]
    (setv progress (* (/ current total) 100))
    (print f"\nProgress: {current}/{total} ({progress:.1f}%)")
    (when article-title
      (print f"Current: {article-title[:60]}...")))

  (defn show-session-summary [self articles-processed articles-rated]
    (print "\n" "=" 60)
    (print "SESSION SUMMARY")
    (print "=" 60)
    (print f"Articles processed: {articles-processed}")
    (print f"Articles rated: {articles-rated}")

    (when self.preference-learner
      (setv summary (.get-preference-summary self.preference-learner))
      (print f"Total ratings: {(.get summary 'total_ratings' 0)}")
      (print f"Sources tracked: {(.get summary 'source_preferences' 0)}")
      (print f"Keywords tracked: {(.get summary 'keyword_preferences' 0)}")
      (print f"Topics tracked: {(.get summary 'topic_preferences' 0)}"))

    (print "=" 60))

  (defn show-preference-summary [self]
    (when (not self.preference-learner)
      (return))

    (setv summary (.get-preference-summary self.preference-learner))

    (print "\n" "=" 60)
    (print "CURRENT PREFERENCES")
    (print "=" 60)

    ;; Top sources
    (setv top-sources (.get summary "top_sources" []))
    (when top-sources
      (print "\nTop Sources:")
      (for [(, domain avg-rating) (cut top-sources 5)]
        (print f"  {domain}: {avg-rating:.1f}/10")))

    ;; Top keywords
    (setv top-keywords (.get summary "top_keywords" []))
    (when top-keywords
      (print "\nTop Keywords:")
      (for [(, keyword weight) (cut top-keywords 10)]
        (print f"  {keyword}: {weight:.2f}")))

    ;; Top topics
    (setv top-topics (.get summary "top_topics" []))
    (when top-topics
      (print "\nTop Topics:")
      (for [(, topic weight) (cut top-topics 10)]
        (print f"  {topic}: {weight:.2f}")))

    (print "=" 60))

  (defn run-rating-session [self articles]
    (when (not articles)
      (print "No articles to rate.")
      (return))

    (print f"\nStarting rating session with {len articles} articles...")

    (setv articles-processed 0)
    (setv articles-rated 0)

    (for [(, i article-data) (enumerate articles 1)]
      ;; Show progress
      (self.show-progress i (len articles) (.get article-data "title" ""))

      ;; Process article
      (setv continue-session (self.process-article-rating article-data))

      (setv articles-processed (+ articles-processed 1))

      (when (not continue-session)
        (break))

      ;; Count rated articles
      (setv url (.get article-data "url" ""))
      (when (and self.storage (.is-article-rated self.storage url))
        (setv articles-rated (+ articles-rated 1))))

    ;; Show session summary
    (self.show-session-summary articles-processed articles-rated))

  (defn show-help [self]
    (print "\n" "=" 60)
    (print "CURATOR RSS SYSTEM - HELP")
    (print "=" 60)
    (print "\nRating Scale:")
    (print "  0-3: Poor/Not interested")
    (print "  4-6: Neutral/Moderate interest")
    (print "  7-10: Good/High interest")
    (print "\nActions:")
    (print "  r/rate: Rate the current article")
    (print "  s/skip: Skip with rating (rate but don't save)")
    (print "  n/next: Skip without saving")
    (print "  q/quit: Exit the session")
    (print "\nTips:")
    (print "  - Provide feedback to help the system learn")
    (print "  - Rate consistently to improve recommendations")
    (print "  - The system learns from your preferences over time")
    (print "=" 60)))


(defn main []
  "Test the rating interface"
  (import [storage [EDNStorage]])
  (import [preferences [PreferenceLearner]])

  (setv storage (EDNStorage))
  (setv preference-learner (PreferenceLearner :storage storage))

  (setv interface (RatingInterface :storage storage
                                   :preference-learner preference-learner))

  (print "Testing rating interface...")

  ;; Test with sample article
  (setv test-article {"url" "https://example.com/test"
                       "title" "Python Machine Learning Tutorial"
                       "source_domain" "example.com"
                       "publish_date" "2025-09-08"
                       "summary" "This is a comprehensive tutorial on machine learning with Python."
                       "topics" ["python" "machine-learning"]})

  ;; Test article display
  (.display-article interface test-article)

  ;; Test preference summary
  (.show-preference-summary interface)

  ;; Test help
  (.show-help interface)

  (print "Rating interface test completed"))


(when (= __name__ "__main__")
  (main))
