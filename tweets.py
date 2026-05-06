import os
import json
import time
from datetime import datetime
import schedule  # pip install schedule
import openai            # Uncomment if using OpenAI API
import tweepy    

from dotenv import load_dotenv
load_dotenv()# Uncomment if using Tweepy or Twitter API

# Gemini setup: pip install google-generativeai
try:
    import google.generativeai as genai
except ImportError:
    genai = None
    
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

# ------------------------
# SETUP & CONFIGURATION
# ------------------------

CONFIG_FILE = 'tweetbot_config.json'

# Placeholder for Twitter/X API authentication (fill in your credentials)
TWITTER_API_KEY = os.environ.get('TWITTER_API_KEY')
TWITTER_API_SECRET = os.environ.get('TWITTER_API_SECRET')
TWITTER_ACCESS_TOKEN = os.environ.get('TWITTER_ACCESS_TOKEN')
TWITTER_ACCESS_SECRET = os.environ.get('TWITTER_ACCESS_SECRET')

# ------------------------
# CONTEXT/INSTRUCTION INPUT
# ------------------------
def get_user_instructions():
    """Load or prompt user for context, topics, and instructions."""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        instructions = input("Enter preferred context, topics, or instructions for your tweets: ")
        config = {"instructions": instructions}
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f)
        return config

# ------------------------
# TWEET GENERATION
# ------------------------

AI_PROVIDER = 'gemini'

def generate_tweet(instructions):
    """Generate a tweet using OpenAI or Gemini API."""
    if AI_PROVIDER == 'openai':
        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a creative assistant that writes engaging, relevant, and concise tweets.",
                    },
                    {
                        "role": "user",
                        "content": f"Write a tweet based on the following instructions or themes: {instructions}",
                    }
                ],
                max_tokens=56,
                temperature=0.9,
                n=1,
            )
            tweet_text = response.choices[0].message.content.strip()
            return tweet_text
        except Exception as e:
            print(f"OpenAI error: {e} . Falling back to Gemini if available.")
            if genai and GEMINI_API_KEY:
                # will fall through to Gemini
                pass
            else:
                return f"[Error generating tweet with OpenAI: {e}]"

    if AI_PROVIDER == 'gemini' and genai and GEMINI_API_KEY:
        try:
            model = genai.GenerativeModel('gemini-2.5-flash')
            prompt = f"Write a tweet based on the following instructions or themes: {instructions}"
            response = model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            print(f"Gemini error: {e}")
            return f"[Error generating tweet with Gemini: {e}]"

    # fallback dummy tweet
    return f"[AI tweet placeholder] {instructions} - {datetime.now().isoformat()}"

# ------------------------
# POST TO TWITTER
# ------------------------
import tweepy
import os

def post_to_twitter(tweet):
    """Post the tweet using Twitter/X API (OAuth 1.0a User authentication)."""
    TWITTER_API_KEY = os.environ.get('TWITTER_API_KEY')
    TWITTER_API_SECRET = os.environ.get('TWITTER_API_SECRET')
    TWITTER_ACCESS_TOKEN = os.environ.get('TWITTER_ACCESS_TOKEN')
    TWITTER_ACCESS_SECRET = os.environ.get('TWITTER_ACCESS_SECRET')

    auth = tweepy.OAuth1UserHandler(
        TWITTER_API_KEY, TWITTER_API_SECRET,
        TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET
    )
    api = tweepy.API(auth)
    try:
        api.update_status(tweet)
        print("Tweet posted successfully!")
    except Exception as e:
        print("Tweepy error:", e)

# ------------------------
# DAILY SCHEDULER
# ------------------------
def daily_tweeting_loop(instructions, tweets_per_day=9):
    """Schedule and send 9 tweets per day, posting one tweet immediately on startup."""
    def job():
        tweet = generate_tweet(instructions)
        post_to_twitter(tweet)

    # Immediately post the first tweet on startup
    job()

    for i in range(tweets_per_day):
        # Distribute tweets across the day (every 24/tweets_per_day hours)
        hour = int(24 / tweets_per_day * i)
        schedule.every().day.at(f"{hour:02d}:00").do(job)
    print(f"Scheduled {tweets_per_day} tweets per day.")

    while True:
        schedule.run_pending()
        time.sleep(60)

# ------------------------
# MAIN SCRIPT
# ------------------------
if __name__ == '__main__':
    config = get_user_instructions()
    instructions = config['instructions']
    daily_tweeting_loop(instructions)
