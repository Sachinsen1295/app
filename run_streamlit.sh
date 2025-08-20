#!/bin/bash
echo "🚀 Starting News Search Vector App..."

# Make sure we're in the right directory
cd /app

# Start Streamlit app
streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true --server.runOnSave true --browser.gatherUsageStats false