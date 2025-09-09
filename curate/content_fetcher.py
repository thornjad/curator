"""
Content fetching module using curl
"""

import subprocess
import tempfile
import os
from typing import Optional, Dict
from urllib.parse import urlparse


class ContentFetcher:
    """Fetches article content using curl"""
    
    def __init__(self, timeout: int = 30, max_size: int = 1024 * 1024):
        self.timeout = timeout
        self.max_size = max_size
    
    def fetch_content(self, url: str) -> Optional[str]:
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            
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
        """Get content information (headers, content-type, etc.) without fetching full content"""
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
