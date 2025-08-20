import streamlit as st
import chromadb
from sentence_transformers import SentenceTransformer
import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv
import pandas as pd
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import json

# Load environment variables
load_dotenv('.env')

# Page config
st.set_page_config(
    page_title="News Search Assistant",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
    }
    
    .search-container {
        background: #f8f9fa;
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        border: 1px solid #e9ecef;
    }
    
    .news-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        margin-bottom: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .news-meta {
        color: #6c757d;
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
    }
    
    .news-title {
        font-size: 1.2rem;
        font-weight: bold;
        color: #2c3e50;
        margin-bottom: 0.5rem;
    }
    
    .news-content {
        color: #495057;
        line-height: 1.6;
    }
    
    .similarity-score {
        background: #e7f3ff;
        color: #0066cc;
        padding: 0.2rem 0.5rem;
        border-radius: 5px;
        font-size: 0.8rem;
        font-weight: bold;
    }
    
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        border: none;
        color: white;
        font-weight: bold;
        border-radius: 8px;
        padding: 0.5rem 2rem;
    }
    
    .status-success {
        background: #d4edda;
        color: #155724;
        padding: 1rem;
        border-radius: 5px;
        border: 1px solid #c3e6cb;
    }
    
    .status-error {
        background: #f8d7da;
        color: #721c24;
        padding: 1rem;
        border-radius: 5px;
        border: 1px solid #f5c6cb;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def load_models():
    """Load sentence transformer and ChromaDB client"""
    try:
        # Load sentence transformer
        model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Initialize ChromaDB
        chroma_client = chromadb.PersistentClient(path="./chroma_db")
        
        return model, chroma_client
    except Exception as e:
        st.error(f"Error loading models: {e}")
        return None, None

def clean_html_text(html_content):
    """Convert HTML content to clean text"""
    if not html_content:
        return ""
    
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        for script in soup(["script", "style"]):
            script.decompose()
        
        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text
    except Exception as e:
        st.error(f"HTML cleaning error: {e}")
        return html_content

def get_mysql_connection():
    """Create MySQL connection"""
    try:
        mysql_config = {
            'host': os.environ.get('MYSQL_HOST', 'localhost'),
            'port': int(os.environ.get('MYSQL_PORT', 3306)),
            'user': os.environ.get('MYSQL_USER', ''),
            'password': os.environ.get('MYSQL_PASSWORD', ''),
            'database': os.environ.get('MYSQL_DATABASE', ''),
            'charset': 'utf8mb4',
            'use_unicode': True,
            'autocommit': True
        }
        
        connection = mysql.connector.connect(**mysql_config)
        if connection.is_connected():
            return connection
    except Error as e:
        st.error(f"MySQL connection error: {e}")
        return None

def search_news(query, limit=10):
    """Search news using vector similarity"""
    model, chroma_client = load_models()
    
    if not model or not chroma_client:
        return []
    
    try:
        # Get or create collection
        collection = chroma_client.get_or_create_collection(
            name="news_collection",
            metadata={"description": "News articles with embeddings"}
        )
        
        # Generate query embedding
        query_embedding = model.encode([query]).tolist()
        
        # Search similar documents
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=limit,
            include=['documents', 'metadatas', 'distances']
        )
        
        return results
        
    except Exception as e:
        st.error(f"Search error: {e}")
        return []

def format_date(date_str):
    """Format date string for display"""
    if not date_str:
        return "N/A"
    try:
        if isinstance(date_str, str):
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        else:
            date_obj = date_str
        return date_obj.strftime('%B %d, %Y')
    except:
        return str(date_str)

def main():
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🔍 News Search Assistant</h1>
        <p>Intelligent semantic search powered by AI vectors</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar for settings
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # Database status
        st.subheader("📊 Database Status")
        if st.button("Check Vector DB Status"):
            model, chroma_client = load_models()
            if chroma_client:
                try:
                    collection = chroma_client.get_or_create_collection(name="news_collection")
                    count = collection.count()
                    st.success(f"✅ Vector DB: {count} articles indexed")
                except Exception as e:
                    st.error(f"❌ Vector DB Error: {e}")
            else:
                st.error("❌ Vector DB not available")
        
        # Manual sync option
        st.subheader("🔄 Data Sync")
        if st.button("Sync from MySQL Now"):
            with st.spinner("Syncing data from MySQL..."):
                try:
                    from sync_vectors import sync_mysql_to_vectors
                    result = sync_mysql_to_vectors()
                    if result:
                        st.success("✅ Sync completed successfully!")
                        st.rerun()
                    else:
                        st.error("❌ Sync failed")
                except Exception as e:
                    st.error(f"❌ Sync error: {e}")
    
    # Search interface
    st.markdown('<div class="search-container">', unsafe_allow_html=True)
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        query = st.text_input(
            "🔍 Search for news articles...",
            placeholder="e.g., 'DLF court case', 'illegal construction', 'property dispute'",
            label_visibility="collapsed"
        )
    
    with col2:
        search_clicked = st.button("Search", use_container_width=True)
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Search examples
    st.markdown("**Try these searches:** `DLF court case` • `illegal construction` • `property dispute` • `government policy`")
    
    # Perform search
    if search_clicked and query:
        with st.spinner("🔍 Searching through news articles..."):
            results = search_news(query, limit=20)
            
            if results and len(results['documents'][0]) > 0:
                st.success(f"Found {len(results['documents'][0])} relevant articles")
                
                # Display results
                for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0], 
                    results['metadatas'][0], 
                    results['distances'][0]
                )):
                    # Calculate similarity score (1 - distance for cosine similarity)
                    similarity = max(0, (1 - distance) * 100)
                    
                    st.markdown(f"""
                    <div class="news-card">
                        <div class="news-meta">
                            📅 {format_date(metadata.get('news_date', ''))} • 
                            📰 {metadata.get('source', 'Unknown')} • 
                            📍 {metadata.get('city', 'Unknown')} • 
                            🏷️ {metadata.get('type', 'News')} •
                            <span class="similarity-score">{similarity:.1f}% match</span>
                        </div>
                        <div class="news-title">{metadata.get('title', 'No Title')}</div>
                        <div class="news-content">{doc[:400]}{'...' if len(doc) > 400 else ''}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Read more option
                    with st.expander("📖 Read Full Article"):
                        st.markdown(f"**Title:** {metadata.get('title', 'No Title')}")
                        st.markdown(f"**Date:** {format_date(metadata.get('news_date', ''))}")
                        st.markdown(f"**Source:** {metadata.get('source', 'Unknown')}")
                        st.markdown(f"**City:** {metadata.get('city', 'Unknown')}")
                        st.markdown(f"**Type:** {metadata.get('type', 'News')}")
                        st.markdown("**Content:**")
                        st.write(doc)
                    
                    st.markdown("---")
            
            else:
                st.warning("No articles found. Try different keywords or check if data is synced.")
    
    elif query and not search_clicked:
        st.info("👆 Click 'Search' button to find articles")
    
    # Welcome message
    if not query:
        st.markdown("""
        ### 🎯 How to Use
        
        1. **Enter your search query** in the search box above
        2. **Click Search** to find relevant news articles
        3. **View results** with similarity scores showing relevance
        4. **Expand articles** to read full content
        
        ### 🚀 Features
        
        - **Semantic Search**: Understands meaning, not just keywords
        - **Smart Matching**: Finds related articles even with different words
        - **Fast Results**: Vector-based search for instant results
        - **Daily Updates**: Automatically syncs with your MySQL database
        
        ### 📊 Search Tips
        
        - Use natural language: "court cases involving builders"
        - Try different phrasings: "legal issues" vs "court problems"
        - Be specific: "DLF Gurgaon construction" vs just "construction"
        """)

if __name__ == "__main__":
    main()