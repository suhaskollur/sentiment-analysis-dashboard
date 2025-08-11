import asyncio
import logging
from typing import Dict, Any
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
import torch
import numpy as np

logger = logging.getLogger(__name__)

class SentimentAnalyzer:
    def __init__(self):
        self.vader_analyzer = None
        self.bert_pipeline = None
        self.bert_tokenizer = None
        self.bert_model = None
        self.is_initialized = False
        
    async def initialize(self):
        """Initialize sentiment analysis models"""
        try:
            logger.info("Initializing VADER sentiment analyzer...")
            self.vader_analyzer = SentimentIntensityAnalyzer()
            
            logger.info("Loading BERT model for sentiment analysis...")
            # Use a pre-trained sentiment analysis model
            model_name = "cardiffnlp/twitter-roberta-base-sentiment-latest"
            
            self.bert_tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.bert_model = AutoModelForSequenceClassification.from_pretrained(model_name)
            
            # Create pipeline for easier inference
            self.bert_pipeline = pipeline(
                "sentiment-analysis",
                model=self.bert_model,
                tokenizer=self.bert_tokenizer,
                device=0 if torch.cuda.is_available() else -1
            )
            
            self.is_initialized = True
            logger.info("Sentiment analyzer initialized successfully!")
            
        except Exception as e:
            logger.error(f"Error initializing sentiment analyzer: {str(e)}")
            raise
    
    def is_ready(self) -> bool:
        """Check if the analyzer is ready"""
        return self.is_initialized
    
    async def analyze_text(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of text using both VADER and BERT"""
        if not self.is_initialized:
            raise RuntimeError("Sentiment analyzer not initialized")
        
        try:
            # Run both analyses concurrently
            vader_task = asyncio.create_task(self._analyze_vader(text))
            bert_task = asyncio.create_task(self._analyze_bert(text))
            
            vader_result, bert_result = await asyncio.gather(vader_task, bert_task)
            
            # Combine results for better accuracy
            combined_result = self._combine_results(vader_result, bert_result)
            
            return combined_result
            
        except Exception as e:
            logger.error(f"Error analyzing text: {str(e)}")
            # Fallback to VADER only
            return await self._analyze_vader(text)
    
    async def _analyze_vader(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment using VADER"""
        try:
            scores = self.vader_analyzer.polarity_scores(text)
            
            # Determine sentiment based on compound score
            compound = scores['compound']
            if compound >= 0.05:
                sentiment = 'positive'
            elif compound <= -0.05:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'
            
            return {
                'method': 'vader',
                'sentiment': sentiment,
                'confidence': abs(compound),
                'compound_score': compound,
                'positive_score': scores['pos'],
                'negative_score': scores['neg'],
                'neutral_score': scores['neu']
            }
            
        except Exception as e:
            logger.error(f"VADER analysis error: {str(e)}")
            return {
                'method': 'vader',
                'sentiment': 'neutral',
                'confidence': 0.0,
                'compound_score': 0.0,
                'positive_score': 0.0,
                'negative_score': 0.0,
                'neutral_score': 1.0
            }
    
    async def _analyze_bert(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment using BERT"""
        try:
            # Truncate text if too long for BERT
            max_length = 512
            if len(text) > max_length:
                text = text[:max_length]
            
            result = self.bert_pipeline(text)[0]
            
            # Map BERT labels to our sentiment categories
            label_mapping = {
                'LABEL_0': 'negative',
                'LABEL_1': 'neutral', 
                'LABEL_2': 'positive'
            }
            
            sentiment = label_mapping.get(result['label'], 'neutral')
            confidence = result['score']
            
            # Convert to our format
            if sentiment == 'positive':
                positive_score = confidence
                negative_score = 0.0
                neutral_score = 0.0
                compound_score = confidence
            elif sentiment == 'negative':
                positive_score = 0.0
                negative_score = confidence
                neutral_score = 0.0
                compound_score = -confidence
            else:  # neutral
                positive_score = 0.0
                negative_score = 0.0
                neutral_score = confidence
                compound_score = 0.0
            
            return {
                'method': 'bert',
                'sentiment': sentiment,
                'confidence': confidence,
                'compound_score': compound_score,
                'positive_score': positive_score,
                'negative_score': negative_score,
                'neutral_score': neutral_score
            }
            
        except Exception as e:
            logger.error(f"BERT analysis error: {str(e)}")
            return {
                'method': 'bert',
                'sentiment': 'neutral',
                'confidence': 0.0,
                'compound_score': 0.0,
                'positive_score': 0.0,
                'negative_score': 0.0,
                'neutral_score': 1.0
            }
    
    def _combine_results(self, vader_result: Dict[str, Any], bert_result: Dict[str, Any]) -> Dict[str, Any]:
        """Combine VADER and BERT results for better accuracy"""
        # Weight the results (BERT is generally more accurate for social media)
        bert_weight = 0.7
        vader_weight = 0.3
        
        # Combine compound scores
        combined_compound = (
            bert_result['compound_score'] * bert_weight +
            vader_result['compound_score'] * vader_weight
        )
        
        # Combine confidence scores
        combined_confidence = (
            bert_result['confidence'] * bert_weight +
            vader_result['confidence'] * vader_weight
        )
        
        # Determine final sentiment
        if combined_compound >= 0.05:
            final_sentiment = 'positive'
        elif combined_compound <= -0.05:
            final_sentiment = 'negative'
        else:
            final_sentiment = 'neutral'
        
        # Combine individual scores
        combined_positive = (
            bert_result['positive_score'] * bert_weight +
            vader_result['positive_score'] * vader_weight
        )
        combined_negative = (
            bert_result['negative_score'] * bert_weight +
            vader_result['negative_score'] * vader_weight
        )
        combined_neutral = (
            bert_result['neutral_score'] * bert_weight +
            vader_result['neutral_score'] * vader_weight
        )
        
        return {
            'sentiment': final_sentiment,
            'confidence': combined_confidence,
            'compound_score': combined_compound,
            'positive_score': combined_positive,
            'negative_score': combined_negative,
            'neutral_score': combined_neutral,
            'vader_result': vader_result,
            'bert_result': bert_result
        }
    
    async def analyze_batch(self, texts: list) -> list:
        """Analyze multiple texts in parallel"""
        tasks = [self.analyze_text(text) for text in texts]
        return await asyncio.gather(*tasks)
