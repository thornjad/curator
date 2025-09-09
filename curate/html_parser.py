"""
HTML parsing and content stripping module
Uses BeautifulSoup4 to clean and extract article content
"""

from bs4 import BeautifulSoup, Comment
import re
from typing import Optional, Dict, List
from urllib.parse import urlparse


class HTMLParser:
    """Parses and cleans HTML content for article extraction"""
    
    def __init__(self, remove_ads: bool = True, remove_navigation: bool = True):
        """
        Initialize HTML parser
        
        Args:
            remove_ads: Whether to remove ad-related content
            remove_navigation: Whether to remove navigation elements
        """
        self.remove_ads = remove_ads
        self.remove_navigation = remove_navigation
        
        # Tags to remove completely
        self.remove_tags = [
            'script', 'style', 'noscript', 'iframe', 'object', 'embed',
            'form', 'input', 'button', 'select', 'textarea'
        ]
        
        # Classes/IDs that typically contain ads or navigation
        self.ad_patterns = [
            r'ad[s]?', r'banner', r'popup', r'modal', r'overlay',
            r'sidebar', r'widget', r'sponsor', r'promo'
        ]
        
        self.nav_patterns = [
            r'nav', r'menu', r'header', r'footer', r'breadcrumb',
            r'pagination', r'toolbar', r'controls'
        ]
    
    def clean_html(self, html_content: str, url: str = "") -> str:
        """
        Clean HTML content by removing unwanted elements
        
        Args:
            html_content: Raw HTML content
            url: Source URL for context
            
        Returns:
            Cleaned HTML content
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Remove comments
            for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
                comment.extract()
            
            # Remove unwanted tags
            for tag in self.remove_tags:
                for element in soup.find_all(tag):
                    element.decompose()
            
            # Remove elements with ad-related classes/IDs
            if self.remove_ads:
                self._remove_elements_by_patterns(soup, self.ad_patterns)
            
            # Remove navigation elements
            if self.remove_navigation:
                self._remove_elements_by_patterns(soup, self.nav_patterns)
            
            # Remove empty elements
            self._remove_empty_elements(soup)
            
            return str(soup)
            
        except Exception as e:
            print(f"Error cleaning HTML: {e}")
            return html_content
    
    def extract_main_content(self, html_content: str, url: str = "") -> str:
        """
        Extract main article content from HTML
        
        Args:
            html_content: Cleaned HTML content
            url: Source URL for context
            
        Returns:
            Extracted text content
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Try to find main content using common selectors
            content_selectors = [
                'article',
                'main',
                '[role="main"]',
                '.content',
                '.post-content',
                '.article-content',
                '.entry-content',
                '.post-body',
                '.article-body',
                '#content',
                '#main',
                '#article'
            ]
            
            main_content = None
            for selector in content_selectors:
                elements = soup.select(selector)
                if elements:
                    main_content = elements[0]
                    break
            
            # If no main content found, try to find the largest text block
            if not main_content:
                main_content = self._find_largest_text_block(soup)
            
            # If still no content, use body
            if not main_content:
                main_content = soup.find('body') or soup
            
            # Extract text content
            text_content = self._extract_text_content(main_content)
            
            # Clean up the text
            text_content = self._clean_text_content(text_content)
            
            return text_content
            
        except Exception as e:
            print(f"Error extracting main content: {e}")
            return ""
    
    def _remove_elements_by_patterns(self, soup: BeautifulSoup, patterns: List[str]):
        """Remove elements matching given patterns"""
        for pattern in patterns:
            # Remove by class
            for element in soup.find_all(class_=re.compile(pattern, re.I)):
                element.decompose()
            
            # Remove by ID
            for element in soup.find_all(id=re.compile(pattern, re.I)):
                element.decompose()
            
            # Remove by data attributes
            for element in soup.find_all(attrs={'data-role': re.compile(pattern, re.I)}):
                element.decompose()
    
    def _remove_empty_elements(self, soup: BeautifulSoup):
        """Remove empty elements"""
        for element in soup.find_all():
            if not element.get_text(strip=True) and not element.find(['img', 'video', 'audio']):
                element.decompose()
    
    def _find_largest_text_block(self, soup: BeautifulSoup) -> Optional[BeautifulSoup]:
        """Find the element with the most text content"""
        max_text_length = 0
        largest_element = None
        
        for element in soup.find_all(['div', 'section', 'article']):
            text_length = len(element.get_text(strip=True))
            if text_length > max_text_length:
                max_text_length = text_length
                largest_element = element
        
        return largest_element
    
    def _extract_text_content(self, element) -> str:
        """Extract text content from element, preserving structure"""
        if not element:
            return ""
        
        # Get text with preserved line breaks
        text = element.get_text(separator='\n', strip=True)
        return text
    
    def _clean_text_content(self, text: str) -> str:
        """Clean extracted text content"""
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        
        # Remove common unwanted patterns
        unwanted_patterns = [
            r'Cookie\s*policy',
            r'Privacy\s*policy',
            r'Terms\s*of\s*service',
            r'Subscribe\s*to\s*newsletter',
            r'Follow\s*us\s*on',
            r'Share\s*this\s*article',
            r'Read\s*more',
            r'Continue\s*reading'
        ]
        
        for pattern in unwanted_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # Remove URLs (optional - might want to keep some)
        # text = re.sub(r'https?://\S+', '', text)
        
        return text.strip()
    
    def get_article_metadata(self, html_content: str, url: str = "") -> Dict[str, str]:
        """
        Extract article metadata from HTML
        
        Args:
            html_content: HTML content
            url: Source URL
            
        Returns:
            Dictionary with metadata
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            metadata = {}
            
            # Extract title
            title_selectors = ['title', 'h1', '[property="og:title"]', '[name="twitter:title"]']
            for selector in title_selectors:
                element = soup.select_one(selector)
                if element:
                    metadata['title'] = element.get_text(strip=True) or element.get('content', '')
                    break
            
            # Extract description
            desc_selectors = [
                '[name="description"]',
                '[property="og:description"]',
                '[name="twitter:description"]',
                'meta[name="description"]'
            ]
            for selector in desc_selectors:
                element = soup.select_one(selector)
                if element:
                    metadata['description'] = element.get('content', '')
                    break
            
            # Extract author
            author_selectors = [
                '[name="author"]',
                '[property="article:author"]',
                '[rel="author"]',
                '.author',
                '.byline'
            ]
            for selector in author_selectors:
                element = soup.select_one(selector)
                if element:
                    metadata['author'] = element.get_text(strip=True) or element.get('content', '')
                    break
            
            # Extract publish date
            date_selectors = [
                '[property="article:published_time"]',
                '[name="date"]',
                '[name="pubdate"]',
                'time[datetime]',
                '.date',
                '.published'
            ]
            for selector in date_selectors:
                element = soup.select_one(selector)
                if element:
                    metadata['publish_date'] = element.get('datetime') or element.get('content') or element.get_text(strip=True)
                    break
            
            return metadata
            
        except Exception as e:
            print(f"Error extracting metadata: {e}")
            return {}


def main():
    """Test the HTML parser"""
    parser = HTMLParser()
    
    # Test with a simple HTML
    test_html = """
    <html>
    <head>
        <title>Test Article</title>
        <meta name="description" content="A test article">
    </head>
    <body>
        <nav>Navigation</nav>
        <div class="ad">Advertisement</div>
        <article>
            <h1>Main Article Title</h1>
            <p>This is the main content of the article.</p>
            <p>More content here.</p>
        </article>
        <footer>Footer content</footer>
    </body>
    </html>
    """
    
    print("Testing HTML parser...")
    
    # Test cleaning
    cleaned = parser.clean_html(test_html)
    print(f"Cleaned HTML length: {len(cleaned)}")
    
    # Test content extraction
    content = parser.extract_main_content(cleaned)
    print(f"Extracted content: {content}")
    
    # Test metadata extraction
    metadata = parser.get_article_metadata(test_html)
    print(f"Metadata: {metadata}")


if __name__ == "__main__":
    main()
