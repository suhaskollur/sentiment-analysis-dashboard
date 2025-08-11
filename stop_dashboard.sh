#!/bin/bash

echo "🛑 Stopping Sentiment Analysis Dashboard..."

# Kill Python processes
pkill -f "python main.py"
pkill -f "data_simulator.py"

# Kill Node.js processes
pkill -f "next dev"

echo "✅ Dashboard stopped successfully!"
