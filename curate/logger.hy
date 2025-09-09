;; Logging and error handling module

(import logging)
(import sys)
(import traceback)
(import [typing [Optional Dict Any]])
(import [datetime [datetime]])
(import os)


(defclass CuratorLogger []
  "Centralized logging for the curator system"

  (defn __init__ [self log-level "INFO" log-file None]
    (setv self.logger (logging.getLogger "curator"))
    (.setLevel self.logger (getattr logging (.upper log-level)))

    ;; Clear existing handlers
    (.clear self.logger.handlers)

    ;; Create formatter
    (setv formatter (logging.Formatter "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
                                       :datefmt "%Y-%m-%d %H:%M:%S"))

    ;; Console handler
    (setv console-handler (logging.StreamHandler sys.stdout))
    (.setFormatter console-handler formatter)
    (.addHandler self.logger console-handler)

    ;; File handler (if specified)
    (when log-file
      (setv file-handler (logging.FileHandler log-file))
      (.setFormatter file-handler formatter)
      (.addHandler self.logger file-handler)))

  (defn debug [self message #** kwargs]
    (.debug self.logger message :extra kwargs))

  (defn info [self message #** kwargs]
    (.info self.logger message :extra kwargs))

  (defn warning [self message #** kwargs]
    (.warning self.logger message :extra kwargs))

  (defn error [self message exception None #** kwargs]
    (if exception
      (do
        (.error self.logger f"{message}: {str exception}" :extra kwargs)
        (.debug self.logger (traceback.format-exc)))
      (.error self.logger message :extra kwargs)))

  (defn critical [self message exception None #** kwargs]
    (if exception
      (do
        (.critical self.logger f"{message}: {str exception}" :extra kwargs)
        (.debug self.logger (traceback.format-exc)))
      (.critical self.logger message :extra kwargs))))


(defclass ErrorHandler []
  "Centralized error handling for the curator system"

  (defn __init__ [self logger None]
    (setv self.logger (or logger (CuratorLogger))))

  (defn handle-api-error [self error context ""]
    (.error self.logger f"API error {context}" :exception error))

  (defn handle-content-error [self error url ""]
    (.error self.logger f"Content processing error for {url}" :exception error))

  (defn handle-storage-error [self error operation ""]
    (.error self.logger f"Storage error during {operation}" :exception error))

  (defn handle-user-input-error [self error input-data ""]
    (.warning self.logger f"User input error: {input-data}" :exception error))

  (defn handle-config-error [self error config-key ""]
    (.error self.logger f"Configuration error for {config-key}" :exception error))

  (defn handle-network-error [self error url ""]
    (.error self.logger f"Network error for {url}" :exception error))

  (defn handle-ai-error [self error operation ""]
    (.error self.logger f"AI error during {operation}" :exception error))

  (defn log-system-info [self info]
    (.info self.logger f"System info: {info}"))

  (defn log-performance-metrics [self metrics]
    (.info self.logger f"Performance metrics: {metrics}")))


(defclass ProgressTracker []
  "Track and log progress of operations"

  (defn __init__ [self logger None]
    (setv self.logger (or logger (CuratorLogger)))
    (setv self.start-time None)
    (setv self.operations {}))

  (defn start-operation [self operation-name]
    (setv self.start-time (datetime.now))
    (setv (get self.operations operation-name) {"start_time" self.start-time
                                                 "status" "running"})
    (.info self.logger f"Started operation: {operation-name}"))

  (defn update-operation [self operation-name progress total message ""]
    (when (in operation-name self.operations)
      (setv percentage (* (/ progress total) 100))
      (setv (get self.operations operation-name "progress") progress)
      (setv (get self.operations operation-name "total") total)
      (setv (get self.operations operation-name "percentage") percentage)

      (if message
        (.info self.logger f"{operation-name}: {progress}/{total} ({percentage:.1f}%) - {message}")
        (.info self.logger f"{operation-name}: {progress}/{total} ({percentage:.1f}%)"))))

  (defn complete-operation [self operation-name success True message ""]
    (when (in operation-name self.operations)
      (setv end-time (datetime.now))
      (setv duration (.total-seconds (- end-time (get self.operations operation-name "start_time"))))

      (setv (get self.operations operation-name "end_time") end-time)
      (setv (get self.operations operation-name "duration") duration)
      (setv (get self.operations operation-name "status") (if success "completed" "failed"))

      (setv status-msg (if success "completed" "failed"))
      (if message
        (.info self.logger f"{operation-name} {status-msg}: {message} (took {duration:.2f}s)")
        (.info self.logger f"{operation-name} {status-msg} (took {duration:.2f}s)"))))

  (defn get-operation-summary [self]
    (setv summary {})
    (for [(, name data) (.items self.operations)]
      (setv (get summary name) {"status" (.get data "status" "unknown")
                                "duration" (.get data "duration" 0)
                                "progress" (.get data "progress" 0)
                                "total" (.get data "total" 0)}))
    summary))


(defn setup-logging [log-level "INFO" log-file None]
  (CuratorLogger :log-level log-level :log-file log-file))


(defn main []
  "Test the logging system"
  (setv logger (setup-logging "DEBUG"))
  (setv error-handler (ErrorHandler logger))
  (setv progress-tracker (ProgressTracker logger))

  (print "Testing logging system...")

  ;; Test basic logging
  (.info logger "Testing info logging")
  (.warning logger "Testing warning logging")
  (.error logger "Testing error logging")

  ;; Test error handling
  (try
    (raise ValueError "Test error")
    (except [Exception [e]]
      (.handle-api-error error-handler e "test context")))

  ;; Test progress tracking
  (.start-operation progress-tracker "test_operation")
  (.update-operation progress-tracker "test_operation" 5 10 "Halfway done")
  (.update-operation progress-tracker "test_operation" 10 10 "Almost done")
  (.complete-operation progress-tracker "test_operation" True "All done")

  ;; Test system info logging
  (.log-system-info error-handler {"version" "1.0.0"
                                   "python_version" "3.11"
                                   "platform" "macOS"})

  ;; Test performance metrics
  (.log-performance-metrics error-handler {"articles_processed" 10
                                           "avg_processing_time" 2.5
                                           "memory_usage" "50MB"})

  ;; Get operation summary
  (setv summary (.get-operation-summary progress-tracker))
  (print f"Operation summary: {summary}")

  (print "Logging system test completed"))


(when (= __name__ "__main__")
  (main))
