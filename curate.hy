#!/usr/bin/env hy

;; Curator: Intelligent RSS Curation System
;; Main entry point and CLI

(import sys)
(import os)
(import argparse)

;; Import Python modules
(import [curate.curator [Curator]])
(import [curate.logger [setup-logging]])

(defn main []
  "Main entry point for the curator system"
  (print "Curator: Intelligent RSS Curation System")
  
  ;; Parse command line arguments
  (setv parser (argparse.ArgumentParser 
                :description "Intelligent RSS Curation System"
                :prog "curate"))
  
  (.add-argument parser "--limit" 
                 :type int 
                 :default 10
                 :help "Maximum number of articles to process")
  
  (.add-argument parser "--config" 
                 :default "config.edn"
                 :help "Configuration file path")
  
  (.add-argument parser "--log-level" 
                 :choices ["DEBUG" "INFO" "WARNING" "ERROR"]
                 :default "INFO"
                 :help "Logging level")
  
  (.add-argument parser "--summarization-method"
                 :choices ["gpt-5-nano" "cursor-print-mode"]
                 :help "Override summarization method")
  
  (.add-argument parser "--use-cursor-credits"
                 :action "store-true"
                 :help "Use Cursor print mode for summarization")
  
  (setv args (parser.parse-args))
  
  ;; Initialize curator
  (try
    (setv curator (Curator :config-file args.config))
    
    ;; Override summarization method if specified
    (when args.summarization-method
      (setv (get curator.config "summarization-method") args.summarization-method))
    
    (when args.use-cursor-credits
      (setv (get curator.config "summarization-method") "cursor-print-mode"))
    
    ;; Run full workflow
    (curator.run-full-workflow :limit args.limit)
    
    (except [Exception [e]]
      (print f"Error: {e}")
      (sys.exit 1))))

(when (= __name__ "__main__")
  (main))
