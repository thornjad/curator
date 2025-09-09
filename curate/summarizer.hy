;; Content summarization module using GPT-5 Nano and Cursor print mode

(import subprocess)
(import tempfile)
(import os)
(import [typing [Optional Dict List]])
(import [openai [OpenAI]])


(defclass Summarizer []
  "Handles content summarization using multiple methods"

  (defn __init__ [self api-key "" model "gpt-5-nano"]
    (setv self.api-key api-key)
    (setv self.model model)
    (setv self.client None)

    (when api-key
      (setv self.client (OpenAI :api-key api-key))))

  (defn summarize-with-gpt5-nano [self content title ""]
    (if (not self.client)
      (do
        (print "OpenAI client not initialized - no API key provided")
        None)
      (try
        (setv prompt (self._build-summarization-prompt content title))

        (setv response (.create self.client.chat.completions
                                :model self.model
                                :messages [{"role" "system" "content" "You are an expert at creating comprehensive summaries for RSS curation. Focus on main points, key insights, and technical details."}
                                           {"role" "user" "content" prompt}]
                                :max-tokens 500
                                :temperature 0.3))

        (setv summary (.strip (.content (.message (get response.choices 0)))))
        summary

        (except [Exception [e]]
          (print f"Error summarizing with GPT-5 Nano: {e}")
          None))))

  (defn summarize-with-cursor-print-mode [self content title "" command "cursor --print-mode" prompt-template None]
    (try
      (if prompt-template
        (setv prompt (.format prompt-template :content content :title title))
        (setv prompt (self._build-summarization-prompt content title)))

      ;; Create temporary file with content and prompt
      (with [f (tempfile.NamedTemporaryFile :mode "w" :suffix ".txt" :delete False)]
        (.write f f"PROMPT: {prompt}\n\n")
        (.write f f"CONTENT:\n{content}")
        (setv temp-file f.name))

      (try
        (setv cmd (+ (.split command) [temp-file]))
        (setv result (subprocess.run cmd
                                    :capture-output True
                                    :text True
                                    :timeout 120))  ;; 2 minute timeout

        (if (= result.returncode 0)
          (.strip result.stdout)
          (do
            (print f"Cursor command failed: {result.stderr}")
            None)))

        (finally
          ;; Clean up temp file
          (try
            (os.unlink temp-file)
            (except []))))

      (except [subprocess.TimeoutExpired]
        (print "Cursor command timed out")
        None)
      (except [Exception [e]]
        (print f"Error summarizing with Cursor: {e}")
        None)))

  (defn summarize-content [self content title "" method "gpt-5-nano" cursor-command "cursor --print-mode" cursor-prompt-template None]
    (if (= method "gpt-5-nano")
      (self.summarize-with-gpt5-nano content title)
      (if (= method "cursor-print-mode")
        (self.summarize-with-cursor-print-mode content title cursor-command cursor-prompt-template)
        (do
          (print f"Unknown summarization method: {method}")
          None))))

  (defn _build-summarization-prompt [self content title]
    (setv prompt "Please provide a comprehensive summary of the following article that is true to the original content. Focus on the main points, key insights, and technical details. The summary should be suitable for RSS curation and embedding generation.\n\n")

    (when title
      (setv prompt (+ prompt f"Title: {title}\n\n")))

    (+ prompt f"Article content:\n{content}"))

  (defn extract-key-topics [self content summary ""]
    (if (not self.client)
      []
      (try
        (setv text-to-analyze (if summary summary (cut content 1000)))  ;; Limit content length

        (setv prompt f"Extract the main topics and keywords from the following text. Return them as a comma-separated list of 3-5 key topics:\n\n{text-to-analyze}")

        (setv response (.create self.client.chat.completions
                                :model self.model
                                :messages [{"role" "system" "content" "You are an expert at extracting key topics from text. Return only the topics as a comma-separated list."}
                                           {"role" "user" "content" prompt}]
                                :max-tokens 100
                                :temperature 0.1))

        (setv topics-text (.strip (.content (.message (get response.choices 0)))))
        (setv topics (lfor topic (.split topics-text ",") (.strip topic)))
        topics

        (except [Exception [e]]
          (print f"Error extracting topics: {e}")
          []))))

  (defn analyze-sentiment [self content summary ""]
    (if (not self.client)
      {}
      (try
        (setv text-to-analyze (if summary summary (cut content 1000)))

        (setv prompt f"Analyze the sentiment and tone of the following text. Provide:\n1. Overall sentiment (positive/negative/neutral)\n2. Tone (formal/informal/technical/academic)\n3. Main themes (brief description)\n\nText: {text-to-analyze}")

        (setv response (.create self.client.chat.completions
                                :model self.model
                                :messages [{"role" "system" "content" "You are an expert at analyzing text sentiment and tone. Provide structured analysis."}
                                           {"role" "user" "content" prompt}]
                                :max-tokens 150
                                :temperature 0.1))

        (setv analysis (.strip (.content (.message (get response.choices 0)))))

        ;; Parse the analysis into structured format
        (setv sentiment-data {})
        (setv lines (.split analysis "\n"))
        (for [line lines]
          (when (in "sentiment" (.lower line))
            (setv (get sentiment-data "sentiment") (.strip (get (.split line ":") -1))))
          (when (in "tone" (.lower line))
            (setv (get sentiment-data "tone") (.strip (get (.split line ":") -1))))
          (when (in "themes" (.lower line))
            (setv (get sentiment-data "themes") (.strip (get (.split line ":") -1)))))

        sentiment-data

        (except [Exception [e]]
          (print f"Error analyzing sentiment: {e}")
          {}))))


(defn main []
  "Test the summarizer"
  (setv summarizer (Summarizer))

  (setv test-content "
    This is a test article about machine learning and artificial intelligence.
    It covers various topics including neural networks, deep learning, and natural language processing.
    The article discusses the recent advances in transformer models and their applications.
    ")

  (print "Testing summarizer...")

  (setv summary (.summarize-with-gpt5-nano summarizer test-content "Test Article"))
  (if summary
    (print f"GPT-5 Nano summary: {summary}")
    (print "GPT-5 Nano summarization failed (no API key)"))

  (setv topics (.extract-key-topics summarizer test-content))
  (if topics
    (print f"Extracted topics: {topics}")
    (print "Topic extraction failed (no API key)"))

  (print "Summarizer test completed"))


(when (= __name__ "__main__")
  (main))
