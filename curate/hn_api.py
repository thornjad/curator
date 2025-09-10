# Hacker News API integration

import requests
import time
import typing


class HackerNewsAPI:
    """Client for Hacker News Firebase API"""

    BASE_URL = "https://hacker-news.firebaseio.com/v0"
    TOP_STORIES_URL = BASE_URL + "/topstories.json"
    ITEM_URL = BASE_URL + "/item/{item_id}.json"

    def __init__(self):
        self.delay = 0.1
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "Curator RSS System/1.0"})

    def get_top_story_ids(self, limit=10) -> list:
        response = self.session.get(self.TOP_STORIES_URL)
        response.raise_for_status()
        all_ids = response.json()
        return all_ids[:limit]

    def get_story_details(self, story_id: int) -> dict:
        url = self.ITEM_URL.format(item_id=story_id)
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()

    def get_top_stories(self, limit=10) -> list:
        story_ids = self.get_top_story_ids(limit)
        stories = []
        for story_id in story_ids:
            time.sleep(self.delay)
            story = self.get_story_details(story_id)
            if story:
                stories.append(story)
        return stories

    def format_story(self, story: dict) -> dict:
        formatted = {
            "id": story.get("id"),
            "title": story.get("title", "No title"),
            "url": story.get("url", ""),
            "score": story.get("score", 0),
            "by": story.get("by", "Unknown"),
            "time": story.get("time", 0),
            "descendants": story.get("descendants", 0)
        }
        return formatted


def main():
    """Test the Hacker News API"""
    api = HackerNewsAPI()
    stories = api.get_top_stories()
    print("Fetched stories:")
    for i, story in enumerate(stories):
        print("Story details")


if __name__ == "__main__":
    main()