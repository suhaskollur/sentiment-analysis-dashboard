import asyncio
import logging
from typing import Dict, Any, List
from datetime import datetime, timedelta
from collections import defaultdict, deque
import json

logger = logging.getLogger(__name__)

class DataProcessor:
    def __init__(self):
        self.is_initialized = False
        self.stats = {
            'total_processed': 0,
            'positive_count': 0,
            'negative_count': 0,
            'neutral_count': 0,
            'avg_processing_time': 0.0,
            'total_processing_time': 0.0,
            'hourly_stats': defaultdict(lambda: {
                'count': 0,
                'positive': 0,
                'negative': 0,
                'neutral': 0,
                'avg_time': 0.0
            }),
            'recent_sentiments': deque(maxlen=1000),  # Keep last 1000 sentiments
            'sentiment_trends': deque(maxlen=24),  # Keep last 24 hours
            'peak_processing_rate': 0,
            'current_hour_count': 0,
            'last_hour_reset': datetime.now().replace(minute=0, second=0, microsecond=0)
        }
        
    async def initialize(self):
        """Initialize the data processor"""
        try:
            logger.info("Initializing data processor...")
            self.is_initialized = True
            
            # Start background tasks
            asyncio.create_task(self._hourly_stats_reset())
            asyncio.create_task(self._update_trends())
            
            logger.info("Data processor initialized successfully!")
            
        except Exception as e:
            logger.error(f"Error initializing data processor: {str(e)}")
            raise
    
    def is_ready(self) -> bool:
        """Check if the processor is ready"""
        return self.is_initialized
    
    def update_stats(self, processing_time: float, sentiment: str):
        """Update processing statistics"""
        if not self.is_initialized:
            return
        
        try:
            # Update total counts
            self.stats['total_processed'] += 1
            self.stats['total_processing_time'] += processing_time
            self.stats['avg_processing_time'] = (
                self.stats['total_processing_time'] / self.stats['total_processed']
            )
            
            # Update sentiment counts
            if sentiment == 'positive':
                self.stats['positive_count'] += 1
            elif sentiment == 'negative':
                self.stats['negative_count'] += 1
            else:
                self.stats['neutral_count'] += 1
            
            # Update hourly stats
            current_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
            hour_key = current_hour.isoformat()
            
            self.stats['hourly_stats'][hour_key]['count'] += 1
            self.stats['hourly_stats'][hour_key]['avg_time'] = (
                (self.stats['hourly_stats'][hour_key]['avg_time'] * 
                 (self.stats['hourly_stats'][hour_key]['count'] - 1) + processing_time) /
                self.stats['hourly_stats'][hour_key]['count']
            )
            
            if sentiment == 'positive':
                self.stats['hourly_stats'][hour_key]['positive'] += 1
            elif sentiment == 'negative':
                self.stats['hourly_stats'][hour_key]['negative'] += 1
            else:
                self.stats['hourly_stats'][hour_key]['neutral'] += 1
            
            # Update current hour count for rate calculation
            self.stats['current_hour_count'] += 1
            
            # Update peak processing rate
            if self.stats['current_hour_count'] > self.stats['peak_processing_rate']:
                self.stats['peak_processing_rate'] = self.stats['current_hour_count']
            
            # Add to recent sentiments
            self.stats['recent_sentiments'].append({
                'sentiment': sentiment,
                'timestamp': datetime.now().isoformat(),
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Error updating stats: {str(e)}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current processing statistics"""
        if not self.is_initialized:
            return {'error': 'Data processor not initialized'}
        
        try:
            # Calculate current processing rate (posts per hour)
            current_rate = self.stats['current_hour_count']
            
            # Calculate sentiment distribution
            total = self.stats['total_processed']
            if total > 0:
                positive_pct = (self.stats['positive_count'] / total) * 100
                negative_pct = (self.stats['negative_count'] / total) * 100
                neutral_pct = (self.stats['neutral_count'] / total) * 100
            else:
                positive_pct = negative_pct = neutral_pct = 0.0
            
            # Get recent sentiment distribution (last 100)
            recent_sentiments = list(self.stats['recent_sentiments'])[-100:]
            recent_positive = sum(1 for s in recent_sentiments if s['sentiment'] == 'positive')
            recent_negative = sum(1 for s in recent_sentiments if s['sentiment'] == 'negative')
            recent_neutral = sum(1 for s in recent_sentiments if s['sentiment'] == 'neutral')
            
            return {
                'total_processed': self.stats['total_processed'],
                'current_processing_rate': current_rate,
                'peak_processing_rate': self.stats['peak_processing_rate'],
                'avg_processing_time': round(self.stats['avg_processing_time'], 4),
                'sentiment_distribution': {
                    'positive': {
                        'count': self.stats['positive_count'],
                        'percentage': round(positive_pct, 2)
                    },
                    'negative': {
                        'count': self.stats['negative_count'],
                        'percentage': round(negative_pct, 2)
                    },
                    'neutral': {
                        'count': self.stats['neutral_count'],
                        'percentage': round(neutral_pct, 2)
                    }
                },
                'recent_sentiment_distribution': {
                    'positive': recent_positive,
                    'negative': recent_negative,
                    'neutral': recent_neutral
                },
                'hourly_stats': dict(self.stats['hourly_stats']),
                'sentiment_trends': list(self.stats['sentiment_trends']),
                'last_updated': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting stats: {str(e)}")
            return {'error': str(e)}
    
    async def _hourly_stats_reset(self):
        """Reset hourly stats every hour"""
        while True:
            try:
                await asyncio.sleep(3600)  # Wait 1 hour
                current_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
                
                if current_hour > self.stats['last_hour_reset']:
                    # Reset current hour count
                    self.stats['current_hour_count'] = 0
                    self.stats['last_hour_reset'] = current_hour
                    
                    logger.info("Hourly stats reset completed")
                    
            except Exception as e:
                logger.error(f"Error in hourly stats reset: {str(e)}")
    
    async def _update_trends(self):
        """Update sentiment trends every 5 minutes"""
        while True:
            try:
                await asyncio.sleep(300)  # Wait 5 minutes
                
                # Calculate current sentiment distribution
                recent_sentiments = list(self.stats['recent_sentiments'])[-100:]
                if recent_sentiments:
                    positive_count = sum(1 for s in recent_sentiments if s['sentiment'] == 'positive')
                    negative_count = sum(1 for s in recent_sentiments if s['sentiment'] == 'negative')
                    neutral_count = sum(1 for s in recent_sentiments if s['sentiment'] == 'neutral')
                    
                    total = len(recent_sentiments)
                    trend = {
                        'timestamp': datetime.now().isoformat(),
                        'positive_pct': (positive_count / total) * 100 if total > 0 else 0,
                        'negative_pct': (negative_count / total) * 100 if total > 0 else 0,
                        'neutral_pct': (neutral_count / total) * 100 if total > 0 else 0,
                        'processing_rate': self.stats['current_hour_count']
                    }
                    
                    self.stats['sentiment_trends'].append(trend)
                    
            except Exception as e:
                logger.error(f"Error updating trends: {str(e)}")
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for monitoring"""
        return {
            'throughput': {
                'current_rate_per_hour': self.stats['current_hour_count'],
                'peak_rate_per_hour': self.stats['peak_processing_rate'],
                'total_processed': self.stats['total_processed']
            },
            'latency': {
                'avg_processing_time': round(self.stats['avg_processing_time'], 4),
                'total_processing_time': round(self.stats['total_processing_time'], 2)
            },
            'accuracy': {
                'sentiment_distribution': {
                    'positive': self.stats['positive_count'],
                    'negative': self.stats['negative_count'],
                    'neutral': self.stats['neutral_count']
                }
            }
        }
