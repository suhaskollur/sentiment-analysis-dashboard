#!/usr/bin/env python3
"""
Test script for the Sentiment Analysis API
"""

import requests
import json
import time

def test_api():
    base_url = "http://localhost:8000"
    
    print("🧪 Testing Sentiment Analysis API...")
    
    # Test health endpoint
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✅ Health check passed")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return
    except Exception as e:
        print(f"❌ Cannot connect to API: {e}")
        return
    
    # Test single sentiment analysis
    test_texts = [
        "I love this product! It's amazing! 😍",
        "This is terrible, worst experience ever! 😠",
        "The weather is okay today, nothing special",
        "Absolutely fantastic movie! Must watch! ⭐⭐⭐⭐⭐",
        "Disappointed with the quality. Not worth the money"
    ]
    
    print("\n📊 Testing single sentiment analysis...")
    for text in test_texts:
        try:
            payload = {"text": text, "source": "test"}
            response = requests.post(f"{base_url}/analyze", json=payload)
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ '{text[:30]}...' -> {result['sentiment']} (confidence: {result['confidence']:.2f})")
            else:
                print(f"❌ Failed to analyze: {text[:30]}...")
                
        except Exception as e:
            print(f"❌ Error analyzing text: {e}")
    
    # Test batch sentiment analysis
    print("\n📊 Testing batch sentiment analysis...")
    try:
        payload = {"texts": test_texts, "source": "test"}
        response = requests.post(f"{base_url}/analyze-batch", json=payload)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Batch processed {result['total_processed']} texts in {result['processing_time']:.2f}s")
            
            for i, sentiment_result in enumerate(result['results']):
                print(f"   {i+1}. '{test_texts[i][:30]}...' -> {sentiment_result['sentiment']}")
        else:
            print(f"❌ Batch analysis failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error in batch analysis: {e}")
    
    # Test statistics endpoint
    print("\n📊 Testing statistics endpoint...")
    try:
        response = requests.get(f"{base_url}/stats")
        if response.status_code == 200:
            stats = response.json()
            print(f"✅ Total processed: {stats.get('total_processed', 0)}")
            print(f"✅ Current rate: {stats.get('current_processing_rate', 0)}/hour")
        else:
            print(f"❌ Stats endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Error getting stats: {e}")
    
    print("\n🎉 API testing completed!")

if __name__ == "__main__":
    test_api()
