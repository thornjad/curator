;; Hacker News API integration

(import requests)
(import time)
(import typing)


(defclass HackerNewsAPI []
  "Client for Hacker News Firebase API"

  (setv BASE-URL "https://hacker-news.firebaseio.com/v0")
  (setv TOP-STORIES-URL (+ BASE-URL "/topstories.json"))
  (setv ITEM-URL (+ BASE-URL "/item/{item_id}.json"))

  (defn __init__ [self]
    (setv self.delay 0.1)
    (setv self.session (requests.Session))
    (.update self.session.headers {"User-Agent" "Curator RSS System/1.0"}))

  (defn get-top-story-ids [self]
    (setv response (.get self.session self.TOP-STORIES-URL))
    (.raise-for-status response)
    (setv all-ids (.json response))
    (cut all-ids 10))

  (defn get-story-details [self story-id]
    (setv url (.format self.ITEM-URL :item-id story-id))
    (setv response (.get self.session url))
    (.raise-for-status response)
    (.json response))

  (defn get-top-stories [self]
    (setv story-ids (.get-top-story-ids self))
    (setv stories [])
    (for [story-id story-ids]
      (time.sleep self.delay)
      (setv story (.get-story-details self story-id))
      (when story
        (.append stories story)))
    stories)

  (defn format-story [self story]
    (setv formatted {
      "id" (.get story "id")
      "title" (.get story "title" "No title")
      "url" (.get story "url" "")
      "score" (.get story "score" 0)
      "by" (.get story "by" "Unknown")
      "time" (.get story "time" 0)
      "descendants" (.get story "descendants" 0)})
    formatted))


(defn main []
  "Test the Hacker News API"
  (setv api (HackerNewsAPI))
    (setv stories (.get-top-stories api))
  (print "Fetched stories:")
  (for [[i story] (enumerate stories)]
    (print "Story details")))


(when (= __name__ "__main__")
  (main))