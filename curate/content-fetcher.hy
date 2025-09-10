;; Content fetching module using curl

(import subprocess)
(import tempfile)
(import typing)
(import urllib.parse)


(defclass ContentFetcher []
  "Fetches article content using curl"

  (defn __init__ [self]
    (setv self.timeout 30)
    (setv self.max-size (* 1024 1024)))

  (defn fetch-content [self url]
    (setv parsed (urllib.parse.urlparse url))
    (setv domain parsed.netloc)
    (setv cmd ["curl" "-s" "-L" "--max-time" (str self.timeout) "--max-filesize" (str self.max-size) "--compressed" url])
    (setv result (subprocess.run cmd :capture-output True :text True :timeout (+ self.timeout 5)))
    (if (= result.returncode 0)
      result.stdout
      None))

  (defn fetch-to-file [self url filepath]
    (setv parsed (urllib.parse.urlparse url))
    (setv domain parsed.netloc)
    (setv cmd ["curl" "-s" "-L" "--max-time" (str self.timeout) "--max-filesize" (str self.max-size) "--compressed" url])
    (setv result (subprocess.run cmd :capture-output True :text True :timeout (+ self.timeout 5)))
    (if (= result.returncode 0)
      (do
        (with [f (open filepath "w")]
          (.write f result.stdout))
        True)
      False))

  (defn get-content-info [self url]
    "Get content information (headers, content-type, etc.) without fetching full content"
    (setv cmd ["curl" "-s" "-I" "--max-time" (str self.timeout) url])
    (setv result (subprocess.run cmd :capture-output True :text True :timeout self.timeout))
    (if (= result.returncode 0)
      result.stdout
      "")))


(defn main []
  "Test the content fetcher"
  (setv fetcher (ContentFetcher))

  (setv test-url "https://httpbin.org/html")
  (print "Fetching content from {test-url}...")

  (setv content (.fetch-content fetcher test-url))
  (if content
    (do
      (print "Successfully fetched {len content} characters")
      (print "First 200 characters: {content[:200]}..."))
    (print "Failed to fetch content")))


(when (= __name__ "__main__")
  (main))
