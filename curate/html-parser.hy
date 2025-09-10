;; HTML parsing and content stripping module

(import [bs4 [BeautifulSoup Comment]])
(import re)
(import [typing [Optional Dict List]])
(import [urllib.parse [urlparse]])


(defclass HTMLParser []
  "Parses and cleans HTML content for article extraction"

  (defn __init__ [self]
    ;; Always remove ads and navigation - these are obvious defaults
    (setv self.remove-ads True)
    (setv self.remove-navigation True)

    ;; Tags to remove completely
    (setv self.remove-tags ["script" "style" "noscript" "iframe" "object" "embed"
                            "form" "input" "button" "select" "textarea"])

    ;; Classes/IDs that typically contain ads or navigation
    (setv self.ad-patterns [r"ad[s]?" r"banner" r"popup" r"modal" r"overlay"
                            r"sidebar" r"widget" r"sponsor" r"promo"])

    (setv self.nav-patterns [r"nav" r"menu" r"header" r"footer" r"breadcrumb"
                             r"pagination" r"toolbar" r"controls"]))

  (defn clean-html [self html-content url ""]
    (try
      (setv soup (BeautifulSoup html-content "html.parser"))

      ;; Remove comments
      (for [comment (.find-all soup :string (fn [text] (isinstance text Comment)))]
        (.extract comment))

      ;; Remove unwanted tags
      (for [tag self.remove-tags]
        (for [element (.find-all soup tag)]
          (.decompose element)))

      ;; Remove elements with ad-related classes/IDs
      (when self.remove-ads
        (self._remove-elements-by-patterns soup self.ad-patterns))

      ;; Remove navigation elements
      (when self.remove-navigation
        (self._remove-elements-by-patterns soup self.nav-patterns))

      ;; Remove empty elements
      (self._remove-empty-elements soup)

      (str soup)

      (except [Exception [e]]
        (print f"Error cleaning HTML: {e}")
        html-content)))

  (defn extract-main-content [self html-content url ""]
    (try
      (setv soup (BeautifulSoup html-content "html.parser"))

      ;; Try to find main content using common selectors
      (setv content-selectors ["article"
                               "main"
                               "[role=\"main\"]"
                               ".content"
                               ".post-content"
                               ".article-content"
                               ".entry-content"
                               ".post-body"
                               ".article-body"
                               "#content"
                               "#main"
                               "#article"])

      (setv main-content None)
      (for [selector content-selectors]
        (setv elements (.select soup selector))
        (when elements
          (setv main-content (get elements 0))
          (break)))

      ;; If no main content found, try to find the largest text block
      (when (not main-content)
        (setv main-content (self._find-largest-text-block soup)))

      ;; If still no content, use body
      (when (not main-content)
        (setv main-content (or (.find soup "body") soup)))

      ;; Extract text conten
      (setv text-content (self._extract-text-content main-content))

      ;; Clean up the tex
      (setv text-content (self._clean-text-content text-content))

      text-conten

      (except [Exception [e]]
        (print f"Error extracting main content: {e}")
        "")))

  (defn _remove-elements-by-patterns [self soup patterns]
    "Remove elements matching given patterns"
    (for [pattern patterns]
      ;; Remove by class
      (for [element (.find-all soup :class (re.compile pattern re.I))]
        (.decompose element))

      ;; Remove by ID
      (for [element (.find-all soup :id (re.compile pattern re.I))]
        (.decompose element))

      ;; Remove by data attributes
      (for [element (.find-all soup :attrs {"data-role" (re.compile pattern re.I)})]
        (.decompose element))))

  (defn _remove-empty-elements [self soup]
    "Remove empty elements"
    (for [element (.find-all soup)]
      (when (and (not (.get-text element :strip True))
                 (not (.find element ["img" "video" "audio"])))
        (.decompose element))))

  (defn _find-largest-text-block [self soup]
    "Find the element with the most text content"
    (setv max-text-length 0)
    (setv largest-element None)

    (for [element (.find-all soup ["div" "section" "article"])]
      (setv text-length (len (.get-text element :strip True)))
      (when (> text-length max-text-length)
        (setv max-text-length text-length)
        (setv largest-element element)))

    largest-element)

  (defn _extract-text-content [self element]
    "Extract text content from element, preserving structure"
    (if (not element)
      ""
      ;; Get text with preserved line breaks
      (.get-text element :separator "\n" :strip True)))

  (defn _clean-text-content [self text]
    "Clean extracted text content"
    ;; Remove excessive whitespace
    (setv text (re.sub r"\n\s*\n\s*\n" "\n\n" text))
    (setv text (re.sub r"[ \t]+" " " text))

    ;; Remove common unwanted patterns
    (setv unwanted-patterns [r"Cookie\s*policy"
                             r"Privacy\s*policy"
                             r"Terms\s*of\s*service"
                             r"Subscribe\s*to\s*newsletter"
                             r"Follow\s*us\s*on"
                             r"Share\s*this\s*article"
                             r"Read\s*more"
                             r"Continue\s*reading"])

    (for [pattern unwanted-patterns]
      (setv text (re.sub pattern "" text :flags re.IGNORECASE)))

    (.strip text))

  (defn get-article-metadata [self html-content url ""]
    (try
      (setv soup (BeautifulSoup html-content "html.parser"))
      (setv metadata {})

      ;; Extract title
      (setv title-selectors ["title" "h1" "[property=\"og:title\"]" "[name=\"twitter:title\"]"])
      (for [selector title-selectors]
        (setv element (.select-one soup selector))
        (when elemen
          (setv (get metadata "title") (or (.get-text element :strip True) (.get element "content" "")))
          (break)))

      ;; Extract description
      (setv desc-selectors ["[name=\"description\"]"
                            "[property=\"og:description\"]"
                            "[name=\"twitter:description\"]"
                            "meta[name=\"description\"]"])
      (for [selector desc-selectors]
        (setv element (.select-one soup selector))
        (when elemen
          (setv (get metadata "description") (.get element "content" ""))
          (break)))

      ;; Extract author
      (setv author-selectors ["[name=\"author\"]"
                              "[property=\"article:author\"]"
                              "[rel=\"author\"]"
                              ".author"
                              ".byline"])
      (for [selector author-selectors]
        (setv element (.select-one soup selector))
        (when elemen
          (setv (get metadata "author") (or (.get-text element :strip True) (.get element "content" "")))
          (break)))

      ;; Extract publish date
      (setv date-selectors ["[property=\"article:published_time\"]"
                            "[name=\"date\"]"
                            "[name=\"pubdate\"]"
                            "time[datetime]"
                            ".date"
                            ".published"])
      (for [selector date-selectors]
        (setv element (.select-one soup selector))
        (when elemen
          (setv (get metadata "publish_date") (or (.get element "datetime") (.get element "content") (.get-text element :strip True)))
          (break)))

      metadata

      (except [Exception [e]]
        (print f"Error extracting metadata: {e}")
        {}))))


(defn main []
  "Test the HTML parser"
  (setv parser (HTMLParser))

  (setv test-html "
    <html>
    <head>
        <title>Test Article</title>
        <meta name=\"description\" content=\"A test article\">
    </head>
    <body>
        <nav>Navigation</nav>
        <div class=\"ad\">Advertisement</div>
        <article>
            <h1>Main Article Title</h1>
            <p>This is the main content of the article.</p>
            <p>More content here.</p>
        </article>
        <footer>Footer content</footer>
    </body>
    </html>
    ")

  (print "Testing HTML parser...")

  (setv cleaned (.clean-html parser test-html))
  (print f"Cleaned HTML length: {len cleaned}")

  (setv content (.extract-main-content parser cleaned))
  (print f"Extracted content: {content}")

  (setv metadata (.get-article-metadata parser test-html))
  (print f"Metadata: {metadata}"))


(when (= __name__ "__main__")
  (main))
