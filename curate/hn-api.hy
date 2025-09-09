;; Hacker News API integration

(import requests)
(import time)
(import [typing [List Dict Optional]])


(defclass HackerNewsAPI []
  "Client for Hacker News Firebase API"

  (setv BASE-URL "https://hacker-news.firebaseio.com/v0")
  (setv TOP-STORIES-URL f"{BASE-URL}/topstories.json")
  (setv ITEM-URL f"{BASE-URL}/item/{{item_id}}.json")

  (defn __init__ [self delay-between-requests 0.1]
    (setv self.delay delay-between-requests)
    (setv self.session (requests.Session))
    (.update self.session.headers {"User-Agent" "Curator RSS System/1.0"}))

  (defn get-top-story-ids [self limit 10]
    (try
      (setv response (.get self.session self.TOP-STORIES-URL))
      (.raise-for-status response)
      (setv all-ids (.json response))
      (cut all-ids limit)
      (except [requests.RequestException [e]]
        (print f"Error fetching top stories: {e}")
        [])))

  (defn get-story-details [self story-id]
    (try
      (setv url (.format self.ITEM-URL :item-id story-id))
      (setv response (.get self.session url))
      (.raise-for-status response)
      (setv story-data (.json response))

      ;; Only return stories with URLs (skip Ask HN, Show HN, etc.)
      (if (and story-data
               (= (.get story-data "type") "story")
               (.get story-data "url"))
        story-data
        None)

      (except [requests.RequestException [e]]
        (print f"Error fetching story {story-id}: {e}")
        None)
      (except [Exception [e]]
        (print f"Unexpected error fetching story {story-id}: {e}")
        None)))

  (defn get-top-stories [self limit 10]
    (setv story-ids (self.get-top-story-ids limit))
    (setv stories [])

    (for [story-id story-ids]
      (setv story (self.get-story-details story-id))
      (when story
        (.append stories story))

      ;; Add delay between requests to be respectful
      (time.sleep self.delay))

    stories)

  (defn get-story-by-url [self url]
    "Find a story by its URL (searches recent top stories)"
    (setv stories (self.get-top-stories 50))  ;; Search in top 50
    (for [story stories]
      (when (= (.get story "url") url)
        (return story)))
    None))


(defn main []
  "Test the Hacker News API integration"
  (setv api (HackerNewsAPI))

  (print "Fetching top 5 stories from Hacker News...")
  (setv stories (.get-top-stories api 5))

  (for [(, i story) (enumerate stories 1)]
    (print f"\n{i}. {(.get story 'title' 'No title')}")
    (print f"   URL: {(.get story 'url' 'No URL')}")
    (print f"   Score: {(.get story 'score' 0)}")
    (print f"   Author: {(.get story 'by' 'Unknown')}")))


(when (= __name__ "__main__")
  (main))
