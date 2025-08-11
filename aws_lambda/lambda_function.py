import json
import logging
from datetime import datetime
import boto3
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize sentiment analyzer
vader_analyzer = SentimentIntensityAnalyzer()

# Initialize AWS services
s3 = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('sentiment-analysis-results')

def lambda_handler(event, context):
    """AWS Lambda handler for sentiment analysis"""
    try:
        # Parse input
        if 'body' in event:
            body = json.loads(event['body'])
        else:
            body = event
        
        text = body.get('text', '')
        source = body.get('source', 'unknown')
        user_id = body.get('user_id', 'unknown')
        
        if not text:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Text is required'})
            }
        
        # Analyze sentiment
        start_time = datetime.now()
        scores = vader_analyzer.polarity_scores(text)
        
        # Determine sentiment
        compound = scores['compound']
        if compound >= 0.05:
            sentiment = 'positive'
        elif compound <= -0.05:
            sentiment = 'negative'
        else:
            sentiment = 'neutral'
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Create result
        result = {
            'text': text,
            'sentiment': sentiment,
            'confidence': abs(compound),
            'compound_score': compound,
            'positive_score': scores['pos'],
            'negative_score': scores['neg'],
            'neutral_score': scores['neu'],
            'source': source,
            'user_id': user_id,
            'timestamp': datetime.now().isoformat(),
            'processing_time': processing_time
        }
        
        # Store in DynamoDB
        try:
            table.put_item(Item=result)
        except Exception as e:
            logger.error(f"Error storing in DynamoDB: {str(e)}")
        
        # Return response
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(result)
        }
        
    except Exception as e:
        logger.error(f"Error in lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def batch_lambda_handler(event, context):
    """AWS Lambda handler for batch sentiment analysis"""
    try:
        # Parse input
        if 'body' in event:
            body = json.loads(event['body'])
        else:
            body = event
        
        texts = body.get('texts', [])
        source = body.get('source', 'unknown')
        
        if not texts:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Texts array is required'})
            }
        
        results = []
        start_time = datetime.now()
        
        # Process each text
        for i, text in enumerate(texts):
            try:
                scores = vader_analyzer.polarity_scores(text)
                
                compound = scores['compound']
                if compound >= 0.05:
                    sentiment = 'positive'
                elif compound <= -0.05:
                    sentiment = 'negative'
                else:
                    sentiment = 'neutral'
                
                result = {
                    'text': text,
                    'sentiment': sentiment,
                    'confidence': abs(compound),
                    'compound_score': compound,
                    'positive_score': scores['pos'],
                    'negative_score': scores['neg'],
                    'neutral_score': scores['neu'],
                    'source': source,
                    'index': i,
                    'timestamp': datetime.now().isoformat()
                }
                
                results.append(result)
                
            except Exception as e:
                logger.error(f"Error processing text {i}: {str(e)}")
                results.append({
                    'text': text,
                    'sentiment': 'neutral',
                    'confidence': 0.0,
                    'compound_score': 0.0,
                    'positive_score': 0.0,
                    'negative_score': 0.0,
                    'neutral_score': 1.0,
                    'source': source,
                    'index': i,
                    'timestamp': datetime.now().isoformat(),
                    'error': str(e)
                })
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'results': results,
                'total_processed': len(results),
                'processing_time': processing_time
            })
        }
        
    except Exception as e:
        logger.error(f"Error in batch_lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
