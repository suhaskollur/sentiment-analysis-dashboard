import asyncio
import random
import json
from datetime import datetime
import httpx
import logging

logger = logging.getLogger(__name__)

class DataSimulator:
    def __init__(self, api_url="http://localhost:8000"):
        self.api_url = api_url
        self.sample_tweets = [
            "I love this new product! It's amazing! 😍",
            "This is the worst experience ever. Terrible service! 😠",
            "Just had a great day at the park with friends",
            "The weather is okay today, nothing special",
            "Absolutely fantastic movie! Must watch! ⭐⭐⭐⭐⭐",
            "Disappointed with the quality. Not worth the money",
            "Neutral about this decision, we'll see how it goes",
            "Incredible performance by the team! Champions! 🏆",
            "This food is disgusting, I can't eat it",
            "Pretty good restaurant, would recommend",
            "Amazing concert last night! Best night ever! 🎵",
            "The customer service was horrible, never again",
            "Interesting article, learned something new",
            "This game is boring, waste of time",
            "Excellent service, highly recommend! 👍",
            "The delivery was late and damaged",
            "Good value for money, satisfied customer",
            "This app keeps crashing, very frustrating",
            "Beautiful sunset today, perfect evening",
            "The product broke after one day, poor quality"
        ]
        
    async def simulate_tweet_stream(self, tweets_per_hour=10000):
        """Simulate a stream of tweets for sentiment analysis"""
        logger.info(f"Starting tweet simulation: {tweets_per_hour} tweets/hour")
        
        # Calculate delay between tweets
        delay = 3600 / tweets_per_hour  # seconds between tweets
        
        async with httpx.AsyncClient() as client:
            while True:
                try:
                    # Select random tweet
                    tweet = random.choice(self.sample_tweets)
                    
                    # Create request payload
                    payload = {
                        "text": tweet,
                        "source": "twitter",
                        "user_id": f"user_{random.randint(1000, 9999)}",
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # Send to API
                    response = await client.post(
                        f"{self.api_url}/analyze",
                        json=payload,
                        timeout=10.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        logger.info(f"Processed tweet: {tweet[:50]}... -> {result['sentiment']}")
                    else:
                        logger.error(f"API error: {response.status_code}")
                    
                    # Wait before next tweet
                    await asyncio.sleep(delay)
                    
                except Exception as e:
                    logger.error(f"Error in tweet simulation: {str(e)}")
                    await asyncio.sleep(1)
    
    async def simulate_batch_processing(self, batch_size=100, batches_per_hour=100):
        """Simulate batch processing of tweets"""
        logger.info(f"Starting batch simulation: {batch_size} tweets per batch, {batches_per_hour} batches/hour")
        
        delay = 3600 / batches_per_hour
        
        async with httpx.AsyncClient() as client:
            while True:
                try:
                    # Create batch of tweets
                    batch_tweets = random.choices(self.sample_tweets, k=batch_size)
                    
                    payload = {
                        "texts": batch_tweets,
                        "source": "twitter"
                    }
                    
                    # Send batch to API
                    response = await client.post(
                        f"{self.api_url}/analyze-batch",
                        json=payload,
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        logger.info(f"Processed batch: {result['total_processed']} tweets in {result['processing_time']:.2f}s")
                    else:
                        logger.error(f"Batch API error: {response.status_code}")
                    
                    await asyncio.sleep(delay)
                    
                except Exception as e:
                    logger.error(f"Error in batch simulation: {str(e)}")
                    await asyncio.sleep(5)

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        api_url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"
        
        simulator = DataSimulator(api_url)
        
        if mode == "stream":
            asyncio.run(simulator.simulate_tweet_stream())
        elif mode == "batch":
            asyncio.run(simulator.simulate_batch_processing())
        else:
            print("Usage: python data_simulator.py [stream|batch] [api_url]")
    else:
        print("Usage: python data_simulator.py [stream|batch] [api_url]")
