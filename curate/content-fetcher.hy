;; Content fetching module using curl

(import subprocess)
(import tempfile)
(import os)
(import [typing [Optional Dict]])
(import [urllib.parse [urlparse]])


(defclass ContentFetcher []
  "Fetches article content using curl"

  (defn __init__ [self timeout 30 max-size (* 1024 1024)]
    (setv self.timeout timeout)
    (setv self.max-size max-size))

  (defn fetch-content [self url]
    (try
      (setv parsed (urlparse url))
      (setv domain parsed.netloc)

      (setv cmd ["curl"
                 "-s"  ;; Silent mode
                 "-L"  ;; Follow redirects
                 "--max-time" (str self.timeout)
                 "--max-filesize" (str self.max-size)
                 "--user-agent" f"Curator RSS System/1.0 (Domain: {domain})"
                 "--compressed"  ;; Accept compressed content
                 url])

      (setv result (subprocess.run cmd
                                  :capture-output True
                                  :text True
                                  :timeout (+ self.timeout 5)))  ;; Add buffer for subprocess timeout

      (if (= result.returncode 0)
        result.stdout
        (do
          (print f"curl failed for {url}: {result.stderr}")
          None)))

      (except [subprocess.TimeoutExpired]
        (print f"Timeout fetching {url}")
        None)
      (except [Exception [e]]
        (print f"Error fetching {url}: {e}")
        None)))

  (defn fetch-to-file [self url filepath]
    (try
      (setv parsed (urlparse url))
      (setv domain parsed.netloc)

      (setv cmd ["curl"
                 "-s"
                 "-L"
                 "--max-time" (str self.timeout)
                 "--max-filesize" (str self.max-size)
                 "--user-agent" f"Curator RSS System/1.0 (Domain: {domain})"
                 "--compressed"
                 "-o" filepath  ;; Output to file
                 url])

      (setv result (subprocess.run cmd
                                  :capture-output True
                                  :text True
                                  :timeout (+ self.timeout 5)))

      (= result.returncode 0)

      (except [Exception [e]]
        (print f"Error fetching {url} to file: {e}")
        False)))

  (defn get-content-info [self url]
    "Get content information (headers, content-type, etc.) without fetching full content"
    (try
      (setv parsed (urlparse url))
      (setv domain parsed.netloc)

      (setv cmd ["curl"
                 "-s"
                 "-I"  ;; Head only
                 "-L"
                 "--max-time" (str self.timeout)
                 "--user-agent" f"Curator RSS System/1.0 (Domain: {domain})"
                 url])

      (setv result (subprocess.run cmd
                                  :capture-output True
                                  :text True
                                  :timeout (+ self.timeout 5)))

      (if (= result.returncode 0)
        (do
          (setv headers {})
          (for [line (.split result.stdout "\n")]
            (when (in ":" line)
              (setv (, key value) (.split line ":" 1))
              (setv (get headers (.strip (.lower key))) (.strip value))))
          headers)
        {}))

      (except [Exception [e]]
        (print f"Error getting content info for {url}: {e}")
        {}))))


(defn main []
  "Test the content fetcher"
  (setv fetcher (ContentFetcher))

  (setv test-url "https://httpbin.org/html")
  (print f"Fetching content from {test-url}...")

  (setv content (.fetch-content fetcher test-url))
  (if content
    (do
      (print f"Successfully fetched {len content} characters")
      (print f"First 200 characters: {content[:200]}..."))
    (print "Failed to fetch content")))


(when (= __name__ "__main__")
  (main))
