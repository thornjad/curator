"""
Content summarization module using GPT-5 Nano and Cursor print mode
Generates comprehensive summaries optimized for RSS curation
"""

import subprocess
import tempfile
import os
from typing import Optional, Dict, List
from openai import OpenAI


class Summarizer:
    """Handles content summarization using multiple methods"""
    
    def __init__(self, api_key: str = "", model: str = "gpt-5-nano"):
        """
        Initialize summarizer
        
        Args:
            api_key: OpenAI API key
            model: GPT model to use
        """
        self.api_key = api_key
        self.model = model
        self.client = None
        
        if api_key:
            self.client = OpenAI(api_key=api_key)
    
    def summarize_with_gpt5_nano(self, content: str, title: str = "") -> Optional[str]:
        """
        Summarize content using GPT-5 Nano
        
        Args:
            content: Article content to summarize
            title: Article title for context
            
        Returns:
            Generated summary or None if error
        """
        if not self.client:
            print("OpenAI client not initialized - no API key provided")
            return None
        
        try:
            # Construct prompt
            prompt = self._build_summarization_prompt(content, title)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert at creating comprehensive summaries for RSS curation. Focus on main points, key insights, and technical details."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.3
            )
            
            summary = response.choices[0].message.content.strip()
            return summary
            
        except Exception as e:
            print(f"Error summarizing with GPT-5 Nano: {e}")
            return None
    
    def summarize_with_cursor_print_mode(self, content: str, title: str = "", 
                                       command: str = "cursor --print-mode",
                                       prompt_template: str = None) -> Optional[str]:
        """
        Summarize content using Cursor print mode
        
        Args:
            content: Article content to summarize
            title: Article title for context
            command: Cursor command to execute
            prompt_template: Custom prompt template
            
        Returns:
            Generated summary or None if error
        """
        try:
            # Build prompt
            if prompt_template:
                prompt = prompt_template.format(content=content, title=title)
            else:
                prompt = self._build_summarization_prompt(content, title)
            
            # Create temporary file with content and prompt
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
                f.write(f"PROMPT: {prompt}\n\n")
                f.write(f"CONTENT:\n{content}")
                temp_file = f.name
            
            try:
                # Execute Cursor command
                cmd = command.split() + [temp_file]
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=120  # 2 minute timeout
                )
                
                if result.returncode == 0:
                    summary = result.stdout.strip()
                    return summary
                else:
                    print(f"Cursor command failed: {result.stderr}")
                    return None
                    
            finally:
                # Clean up temp file
                try:
                    os.unlink(temp_file)
                except:
                    pass
                    
        except subprocess.TimeoutExpired:
            print("Cursor command timed out")
            return None
        except Exception as e:
            print(f"Error summarizing with Cursor: {e}")
            return None
    
    def summarize_content(self, content: str, title: str = "", 
                         method: str = "gpt-5-nano",
                         cursor_command: str = "cursor --print-mode",
                         cursor_prompt_template: str = None) -> Optional[str]:
        """
        Summarize content using specified method
        
        Args:
            content: Article content to summarize
            title: Article title for context
            method: Summarization method ("gpt-5-nano" or "cursor-print-mode")
            cursor_command: Cursor command for print mode
            cursor_prompt_template: Custom prompt template for Cursor
            
        Returns:
            Generated summary or None if error
        """
        if method == "gpt-5-nano":
            return self.summarize_with_gpt5_nano(content, title)
        elif method == "cursor-print-mode":
            return self.summarize_with_cursor_print_mode(
                content, title, cursor_command, cursor_prompt_template
            )
        else:
            print(f"Unknown summarization method: {method}")
            return None
    
    def _build_summarization_prompt(self, content: str, title: str = "") -> str:
        """
        Build summarization prompt
        
        Args:
            content: Article content
            title: Article title
            
        Returns:
            Formatted prompt
        """
        prompt = """Please provide a comprehensive summary of the following article that is true to the original content. Focus on the main points, key insights, and technical details. The summary should be suitable for RSS curation and embedding generation.

"""
        
        if title:
            prompt += f"Title: {title}\n\n"
        
        prompt += f"Article content:\n{content}"
        
        return prompt
    
    def extract_key_topics(self, content: str, summary: str = "") -> List[str]:
        """
        Extract key topics from content/summary
        
        Args:
            content: Article content
            summary: Article summary
            
        Returns:
            List of key topics
        """
        if not self.client:
            return []
        
        try:
            text_to_analyze = summary if summary else content[:1000]  # Limit content length
            
            prompt = f"""Extract the main topics and keywords from the following text. Return them as a comma-separated list of 3-5 key topics:

{text_to_analyze}"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert at extracting key topics from text. Return only the topics as a comma-separated list."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=100,
                temperature=0.1
            )
            
            topics_text = response.choices[0].message.content.strip()
            topics = [topic.strip() for topic in topics_text.split(',')]
            return topics
            
        except Exception as e:
            print(f"Error extracting topics: {e}")
            return []
    
    def analyze_sentiment(self, content: str, summary: str = "") -> Dict[str, str]:
        """
        Analyze sentiment and tone of content
        
        Args:
            content: Article content
            summary: Article summary
            
        Returns:
            Dictionary with sentiment analysis
        """
        if not self.client:
            return {}
        
        try:
            text_to_analyze = summary if summary else content[:1000]
            
            prompt = f"""Analyze the sentiment and tone of the following text. Provide:
1. Overall sentiment (positive/negative/neutral)
2. Tone (formal/informal/technical/academic)
3. Main themes (brief description)

Text: {text_to_analyze}"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing text sentiment and tone. Provide structured analysis."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=150,
                temperature=0.1
            )
            
            analysis = response.choices[0].message.content.strip()
            
            # Parse the analysis into structured format
            sentiment_data = {}
            lines = analysis.split('\n')
            for line in lines:
                if 'sentiment' in line.lower():
                    sentiment_data['sentiment'] = line.split(':')[-1].strip()
                elif 'tone' in line.lower():
                    sentiment_data['tone'] = line.split(':')[-1].strip()
                elif 'themes' in line.lower():
                    sentiment_data['themes'] = line.split(':')[-1].strip()
            
            return sentiment_data
            
        except Exception as e:
            print(f"Error analyzing sentiment: {e}")
            return {}


def main():
    """Test the summarizer"""
    # Test without API key (will show error handling)
    summarizer = Summarizer()
    
    test_content = """
    This is a test article about machine learning and artificial intelligence.
    It covers various topics including neural networks, deep learning, and natural language processing.
    The article discusses the recent advances in transformer models and their applications.
    """
    
    print("Testing summarizer...")
    
    # Test GPT-5 Nano (will fail without API key)
    summary = summarizer.summarize_with_gpt5_nano(test_content, "Test Article")
    if summary:
        print(f"GPT-5 Nano summary: {summary}")
    else:
        print("GPT-5 Nano summarization failed (no API key)")
    
    # Test topic extraction (will fail without API key)
    topics = summarizer.extract_key_topics(test_content)
    if topics:
        print(f"Extracted topics: {topics}")
    else:
        print("Topic extraction failed (no API key)")
    
    print("Summarizer test completed")


if __name__ == "__main__":
    main()
