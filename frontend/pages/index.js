import { useState, useEffect } from 'react';
import Head from 'next/head';
import SentimentChart from '../components/SentimentChart';
import StatsCards from '../components/StatsCards';
import RealTimeFeed from '../components/RealTimeFeed';
import PerformanceMetrics from '../components/PerformanceMetrics';

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [recentSentiments, setRecentSentiments] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState('Connecting...');

  useEffect(() => {
    // Fetch initial stats
    fetchStats();
    
    // Set up WebSocket connection
    const ws = new WebSocket('ws://localhost:8000/ws');
    
    ws.onopen = () => {
      setIsConnected(true);
      setConnectionStatus('Connected');
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'sentiment_update') {
        setRecentSentiments(prev => [data.data, ...prev.slice(0, 99)]);
      } else if (data.type === 'stats_update') {
        setStats(data.data);
      }
    };
    
    ws.onclose = () => {
      setIsConnected(false);
      setConnectionStatus('Disconnected');
    };
    
    ws.onerror = () => {
      setIsConnected(false);
      setConnectionStatus('Error');
    };
    
    // Poll for stats every 5 seconds
    const interval = setInterval(fetchStats, 5000);
    
    return () => {
      ws.close();
      clearInterval(interval);
    };
  }, []);

  const fetchStats = async () => {
    try {
      const response = await fetch('http://localhost:8000/stats');
      const data = await response.json();
      setStats(data);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Head>
        <title>Sentiment Analysis Dashboard</title>
        <meta name="description" content="Real-time social media sentiment analysis" />
        <link rel="icon" href="/favicon.ico" />
      </Head>

      <div className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                Sentiment Analysis Dashboard
              </h1>
              <p className="mt-1 text-sm text-gray-500">
                Real-time analysis of social media sentiment
              </p>
            </div>
            <div className="flex items-center space-x-4">
              <div className={`flex items-center space-x-2 px-3 py-2 rounded-full text-sm font-medium ${
                isConnected 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-red-100 text-red-800'
              }`}>
                <div className={`w-2 h-2 rounded-full ${
                  isConnected ? 'bg-green-400' : 'bg-red-400'
                }`}></div>
                <span>{connectionStatus}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        {stats && <StatsCards stats={stats} />}
        
        <div className="mt-8 grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="px-4 py-5 sm:p-6">
              <h3 className="text-lg leading-6 font-medium text-gray-900">
                Sentiment Distribution
              </h3>
              <div className="mt-4">
                <SentimentChart stats={stats} />
              </div>
            </div>
          </div>
          
          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="px-4 py-5 sm:p-6">
              <h3 className="text-lg leading-6 font-medium text-gray-900">
                Performance Metrics
              </h3>
              <div className="mt-4">
                <PerformanceMetrics stats={stats} />
              </div>
            </div>
          </div>
        </div>
        
        <div className="mt-8">
          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="px-4 py-5 sm:p-6">
              <h3 className="text-lg leading-6 font-medium text-gray-900">
                Real-Time Sentiment Feed
              </h3>
              <div className="mt-4">
                <RealTimeFeed sentiments={recentSentiments} />
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
