"""
Content fetching module using curl
Fetches full article content from URLs obtained via Hacker News API
"""

import subprocess
import tempfile
import os
from typing import Optional, Dict
from urllib.parse import urlparse


class ContentFetcher:
    """Fetches article content using curl"""
    
    def __init__(self, timeout: int = 30, max_size: int = 1024 * 1024):
        """
        Initialize content fetcher
        
        Args:
            timeout: Request timeout in seconds
            max_size: Maximum content size in bytes
        """
        self.timeout = timeout
        self.max_size = max_size
    
    def fetch_content(self, url: str) -> Optional[str]:
        """
        Fetch content from URL using curl
        
        Args:
            url: URL to fetch content from
            
        Returns:
            Raw content as string or None if error
        """
        try:
            # Parse URL to extract domain for user agent
            parsed = urlparse(url)
            domain = parsed.netloc
            
            # Use curl to fetch content
            cmd = [
                'curl',
                '-s',  # Silent mode
                '-L',  # Follow redirects
                '--max-time', str(self.timeout),
                '--max-filesize', str(self.max_size),
                '--user-agent', f'Curator RSS System/1.0 (Domain: {domain})',
                '--compressed',  # Accept compressed content
                url
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout + 5  # Add buffer for subprocess timeout
            )
            
            if result.returncode == 0:
                return result.stdout
            else:
                print(f"curl failed for {url}: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            print(f"Timeout fetching {url}")
            return None
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def fetch_to_file(self, url: str, filepath: str) -> bool:
        """
        Fetch content from URL and save to file
        
        Args:
            url: URL to fetch content from
            filepath: Path to save content
            
        Returns:
            True if successful, False otherwise
        """
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            
            cmd = [
                'curl',
                '-s',
                '-L',
                '--max-time', str(self.timeout),
                '--max-filesize', str(self.max_size),
                '--user-agent', f'Curator RSS System/1.0 (Domain: {domain})',
                '--compressed',
                '-o', filepath,  # Output to file
                url
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout + 5
            )
            
            return result.returncode == 0
            
        except Exception as e:
            print(f"Error fetching {url} to file: {e}")
            return False
    
    def get_content_info(self, url: str) -> Dict[str, str]:
        """
        Get content information (headers, content-type, etc.) without fetching full content
        
        Args:
            url: URL to get info for
            
        Returns:
            Dictionary with content information
        """
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            
            cmd = [
                'curl',
                '-s',
                '-I',  # Head only
                '-L',
                '--max-time', str(self.timeout),
                '--user-agent', f'Curator RSS System/1.0 (Domain: {domain})',
                url
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout + 5
            )
            
            if result.returncode == 0:
                headers = {}
                for line in result.stdout.split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        headers[key.strip().lower()] = value.strip()
                
                return headers
            else:
                return {}
                
        except Exception as e:
            print(f"Error getting content info for {url}: {e}")
            return {}


def main():
    """Test the content fetcher"""
    fetcher = ContentFetcher()
    
    # Test with a simple URL
    test_url = "https://httpbin.org/html"
    print(f"Fetching content from {test_url}...")
    
    content = fetcher.fetch_content(test_url)
    if content:
        print(f"Successfully fetched {len(content)} characters")
        print(f"First 200 characters: {content[:200]}...")
    else:
        print("Failed to fetch content")


if __name__ == "__main__":
    main()
