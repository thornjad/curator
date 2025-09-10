# Content fetching module using curl

import subprocess
import tempfile
import typing
import urllib.parse


class ContentFetcher:
    """Fetches article content using curl"""

    def __init__(self):
        self.timeout = 30
        self.max_size = 1024 * 1024

    def fetch_content(self, url: str) -> str:
        parsed = urllib.parse.urlparse(url)
        domain = parsed.netloc
        cmd = ["curl", "-s", "-L", "--max-time", str(self.timeout), 
               "--max-filesize", str(self.max_size), "--compressed", url]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout + 5)
        if result.returncode == 0:
            return result.stdout
        else:
            return None

    def fetch_to_file(self, url: str, filepath: str) -> bool:
        parsed = urllib.parse.urlparse(url)
        domain = parsed.netloc
        cmd = ["curl", "-s", "-L", "--max-time", str(self.timeout), 
               "--max-filesize", str(self.max_size), "--compressed", url]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout + 5)
        if result.returncode == 0:
            with open(filepath, "w") as f:
                f.write(result.stdout)
            return True
        else:
            return False

    def get_content_info(self, url: str) -> str:
        """Get content information (headers, content-type, etc.) without fetching full content"""
        cmd = ["curl", "-s", "-I", "--max-time", str(self.timeout), url]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout)
        if result.returncode == 0:
            return result.stdout
        else:
            return ""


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