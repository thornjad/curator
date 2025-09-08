"""
Hacker News API integration
Fetches top stories and story details from Hacker News Firebase API
"""

import requests
import time
from typing import List, Dict, Optional


class HackerNewsAPI:
    """Client for Hacker News Firebase API"""
    
    BASE_URL = "https://hacker-news.firebaseio.com/v0"
    TOP_STORIES_URL = f"{BASE_URL}/topstories.json"
    ITEM_URL = f"{BASE_URL}/item/{{item_id}}.json"
    
    def __init__(self, delay_between_requests: float = 0.1):
        """
        Initialize Hacker News API client
        
        Args:
            delay_between_requests: Delay in seconds between API requests
        """
        self.delay = delay_between_requests
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Curator RSS System/1.0'
        })
    
    def get_top_story_ids(self, limit: int = 10) -> List[int]:
        """
        Fetch top story IDs from Hacker News
        
        Args:
            limit: Maximum number of story IDs to return
            
        Returns:
            List of story IDs
        """
        try:
            response = self.session.get(self.TOP_STORIES_URL)
            response.raise_for_status()
            all_ids = response.json()
            return all_ids[:limit]
        except requests.RequestException as e:
            print(f"Error fetching top stories: {e}")
            return []
    
    def get_story_details(self, story_id: int) -> Optional[Dict]:
        """
        Fetch detailed information for a specific story
        
        Args:
            story_id: The ID of the story to fetch
            
        Returns:
            Dictionary with story details or None if error
        """
        try:
            url = self.ITEM_URL.format(item_id=story_id)
            response = self.session.get(url)
            response.raise_for_status()
            story_data = response.json()
            
            # Only return stories with URLs (skip Ask HN, Show HN, etc.)
            if story_data and story_data.get('type') == 'story' and story_data.get('url'):
                return story_data
            
            return None
            
        except requests.RequestException as e:
            print(f"Error fetching story {story_id}: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error fetching story {story_id}: {e}")
            return None
    
    def get_top_stories(self, limit: int = 10) -> List[Dict]:
        """
        Fetch top stories with full details
        
        Args:
            limit: Maximum number of stories to fetch
            
        Returns:
            List of story dictionaries with full details
        """
        story_ids = self.get_top_story_ids(limit)
        stories = []
        
        for story_id in story_ids:
            story = self.get_story_details(story_id)
            if story:
                stories.append(story)
            
            # Add delay between requests to be respectful
            time.sleep(self.delay)
        
        return stories
    
    def get_story_by_url(self, url: str) -> Optional[Dict]:
        """
        Find a story by its URL (searches recent top stories)
        
        Args:
            url: The URL to search for
            
        Returns:
            Story dictionary if found, None otherwise
        """
        stories = self.get_top_stories(50)  # Search in top 50
        for story in stories:
            if story.get('url') == url:
                return story
        return None


def main():
    """Test the Hacker News API integration"""
    api = HackerNewsAPI()
    
    print("Fetching top 5 stories from Hacker News...")
    stories = api.get_top_stories(5)
    
    for i, story in enumerate(stories, 1):
        print(f"\n{i}. {story.get('title', 'No title')}")
        print(f"   URL: {story.get('url', 'No URL')}")
        print(f"   Score: {story.get('score', 0)}")
        print(f"   Author: {story.get('by', 'Unknown')}")


if __name__ == "__main__":
    main()
