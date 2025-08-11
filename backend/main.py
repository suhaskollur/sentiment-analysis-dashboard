from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Dict, Any
import asyncio
import json
import logging
from datetime import datetime
import uvicorn

from sentiment_analyzer import SentimentAnalyzer
from data_processor import DataProcessor
from websocket_manager import WebSocketManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Social Media Sentiment Analysis Dashboard",
    description="Real-time sentiment analysis for social media posts",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
sentiment_analyzer = SentimentAnalyzer()
data_processor = DataProcessor()
websocket_manager = WebSocketManager()

# Pydantic models
class SentimentRequest(BaseModel):
    text: str
    source: str = "twitter"
    user_id: str = None
    timestamp: str = None

class SentimentResponse(BaseModel):
    text: str
    sentiment: str
    confidence: float
    compound_score: float
    positive_score: float
    negative_score: float
    neutral_score: float
    timestamp: str
    source: str

class BatchSentimentRequest(BaseModel):
    texts: List[str]
    source: str = "twitter"

class BatchSentimentResponse(BaseModel):
    results: List[SentimentResponse]
    total_processed: int
    processing_time: float

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting Sentiment Analysis Dashboard...")
    await sentiment_analyzer.initialize()
    await data_processor.initialize()
    logger.info("Dashboard started successfully!")

@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint with dashboard info"""
    return """
    <html>
        <head>
            <title>Sentiment Analysis Dashboard</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                .container { max-width: 800px; margin: 0 auto; }
                .endpoint { background: #f5f5f5; padding: 10px; margin: 10px 0; border-radius: 5px; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🚀 Social Media Sentiment Analysis Dashboard</h1>
                <p>Real-time sentiment analysis for social media posts</p>
                
                <h2>Available Endpoints:</h2>
                <div class="endpoint">
                    <strong>POST /analyze</strong> - Analyze single text sentiment
                </div>
                <div class="endpoint">
                    <strong>POST /analyze-batch</strong> - Analyze multiple texts
                </div>
                <div class="endpoint">
                    <strong>GET /stats</strong> - Get processing statistics
                </div>
                <div class="endpoint">
                    <strong>WS /ws</strong> - Real-time WebSocket connection
                </div>
                <div class="endpoint">
                    <strong>GET /docs</strong> - API Documentation
                </div>
                
                <h2>Features:</h2>
                <ul>
                    <li>VADER and BERT-based sentiment analysis</li>
                    <li>Real-time processing of 10,000+ tweets/hour</li>
                    <li>WebSocket support for live updates</li>
                    <li>Batch processing capabilities</li>
                    <li>Comprehensive sentiment metrics</li>
                </ul>
            </div>
        </body>
    </html>
    """

@app.post("/analyze", response_model=SentimentResponse)
async def analyze_sentiment(request: SentimentRequest):
    """Analyze sentiment of a single text"""
    try:
        start_time = datetime.now()
        
        # Analyze sentiment
        sentiment_result = await sentiment_analyzer.analyze_text(request.text)
        
        # Create response
        response = SentimentResponse(
            text=request.text,
            sentiment=sentiment_result["sentiment"],
            confidence=sentiment_result["confidence"],
            compound_score=sentiment_result["compound_score"],
            positive_score=sentiment_result["positive_score"],
            negative_score=sentiment_result["negative_score"],
            neutral_score=sentiment_result["neutral_score"],
            timestamp=datetime.now().isoformat(),
            source=request.source
        )
        
        # Update statistics
        processing_time = (datetime.now() - start_time).total_seconds()
        data_processor.update_stats(processing_time, sentiment_result["sentiment"])
        
        # Broadcast to WebSocket clients
        await websocket_manager.broadcast_sentiment(response.dict())
        
        return response
        
    except Exception as e:
        logger.error(f"Error analyzing sentiment: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze-batch", response_model=BatchSentimentResponse)
async def analyze_batch_sentiment(request: BatchSentimentRequest):
    """Analyze sentiment of multiple texts"""
    try:
        start_time = datetime.now()
        results = []
        
        # Process texts in parallel
        tasks = [sentiment_analyzer.analyze_text(text) for text in request.texts]
        sentiment_results = await asyncio.gather(*tasks)
        
        # Create responses
        for i, (text, sentiment_result) in enumerate(zip(request.texts, sentiment_results)):
            response = SentimentResponse(
                text=text,
                sentiment=sentiment_result["sentiment"],
                confidence=sentiment_result["confidence"],
                compound_score=sentiment_result["compound_score"],
                positive_score=sentiment_result["positive_score"],
                negative_score=sentiment_result["negative_score"],
                neutral_score=sentiment_result["neutral_score"],
                timestamp=datetime.now().isoformat(),
                source=request.source
            )
            results.append(response)
            
            # Update statistics
            data_processor.update_stats(0, sentiment_result["sentiment"])
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return BatchSentimentResponse(
            results=results,
            total_processed=len(results),
            processing_time=processing_time
        )
        
    except Exception as e:
        logger.error(f"Error analyzing batch sentiment: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_stats():
    """Get processing statistics"""
    return data_processor.get_stats()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
                
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        websocket_manager.disconnect(websocket)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "sentiment_analyzer": sentiment_analyzer.is_ready(),
            "data_processor": data_processor.is_ready(),
            "websocket_manager": True
        }
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
