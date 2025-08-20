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

# Configuration
MIN_SIMILARITY_THRESHOLD = float(os.environ.get('MIN_SIMILARITY_THRESHOLD', 40))  # 40% minimum
MAX_RESULTS = int(os.environ.get('MAX_RESULTS', 20))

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
    
    .similarity-high {
        background: #d4edda;
        color: #155724;
    }
    
    .similarity-medium {
        background: #fff3cd;
        color: #856404;
    }
    
    .similarity-low {
        background: #f8d7da;
        color: #721c24;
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
    
    .similarity-filter-info {
        background: #e3f2fd;
        color: #1565c0;
        padding: 0.8rem;
        border-radius: 5px;
        border: 1px solid #bbdefb;
        margin-bottom: 1rem;
        font-size: 0.9rem;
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

def search_news(query, limit=MAX_RESULTS):
    """Search news using vector similarity with minimum threshold filtering"""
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
        
        # Search similar documents (get more results for filtering)
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=min(limit * 3, 100),  # Get more results to filter
            include=['documents', 'metadatas', 'distances']
        )
        
        # Filter results by similarity threshold
        filtered_results = {
            'documents': [[]],
            'metadatas': [[]],
            'distances': [[]]
        }
        
        if results and len(results['documents'][0]) > 0:
            for i, (doc, metadata, distance) in enumerate(zip(
                results['documents'][0], 
                results['metadatas'][0], 
                results['distances'][0]
            )):
                # Calculate similarity score (1 - distance for cosine similarity)
                similarity = max(0, (1 - distance) * 100)
                
                # Only include results above minimum threshold
                if similarity >= MIN_SIMILARITY_THRESHOLD:
                    filtered_results['documents'][0].append(doc)
                    filtered_results['metadatas'][0].append(metadata)
                    filtered_results['distances'][0].append(distance)
                    
                    # Stop when we have enough results
                    if len(filtered_results['documents'][0]) >= limit:
                        break
        
        return filtered_results
        
    except Exception as e:
        st.error(f"Search error: {e}")
        return []

def get_similarity_class(similarity):
    """Get CSS class based on similarity score"""
    if similarity >= 80:
        return "similarity-high"
    elif similarity >= 60:
        return "similarity-medium"
    else:
        return "similarity-low"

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
    st.markdown(f"""
    <div class="main-header">
        <h1>🔍 News Search Assistant</h1>
        <p>Intelligent semantic search with {MIN_SIMILARITY_THRESHOLD}% minimum relevance threshold</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar for settings
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # Display current threshold
        st.info(f"**Minimum Similarity:** {MIN_SIMILARITY_THRESHOLD}%")
        st.info(f"**Max Results:** {MAX_RESULTS}")
        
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
    
    # Similarity threshold info
    st.markdown(f"""
    <div class="similarity-filter-info">
        📊 <strong>Smart Filtering:</strong> Only showing results with <strong>{MIN_SIMILARITY_THRESHOLD}%+</strong> similarity. 
        Higher scores = more relevant results. Scores: 80%+ (Excellent), 60-79% (Good), 40-59% (Fair)
    </div>
    """, unsafe_allow_html=True)
    
    # Search examples
    st.markdown("**Try these searches:** `DLF court case` • `illegal construction` • `property dispute` • `government policy` • `environmental violations`")
    
    # Perform search
    if search_clicked and query:
        with st.spinner("🔍 Searching through news articles..."):
            results = search_news(query, limit=MAX_RESULTS)
            
            if results and len(results['documents'][0]) > 0:
                st.success(f"Found {len(results['documents'][0])} highly relevant articles (≥{MIN_SIMILARITY_THRESHOLD}% similarity)")
                
                # Display results
                for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0], 
                    results['metadatas'][0], 
                    results['distances'][0]
                )):
                    # Calculate similarity score (1 - distance for cosine similarity)
                    similarity = max(0, (1 - distance) * 100)
                    similarity_class = get_similarity_class(similarity)
                    
                    st.markdown(f"""
                    <div class="news-card">
                        <div class="news-meta">
                            📅 {format_date(metadata.get('news_date', ''))} • 
                            📰 {metadata.get('source', 'Unknown')} • 
                            📍 {metadata.get('city', 'Unknown')} • 
                            🏷️ {metadata.get('type', 'News')} •
                            <span class="similarity-score {similarity_class}">{similarity:.1f}% match</span>
                        </div>
                        <div class="news-title">{metadata.get('title', 'No Title')}</div>
                        <div class="news-content">{doc[:400]}{'...' if len(doc) > 400 else ''}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Read more option
                    with st.expander("📖 Read Full Article"):
                        col1, col2 = st.columns([1, 1])
                        
                        with col1:
                            st.markdown(f"**Title:** {metadata.get('title', 'No Title')}")
                            st.markdown(f"**Date:** {format_date(metadata.get('news_date', ''))}")
                            st.markdown(f"**Source:** {metadata.get('source', 'Unknown')}")
                        
                        with col2:
                            st.markdown(f"**City:** {metadata.get('city', 'Unknown')}")
                            st.markdown(f"**Type:** {metadata.get('type', 'News')}")
                            st.markdown(f"**Similarity:** {similarity:.1f}%")
                        
                        st.markdown("**Full Content:**")
                        st.write(doc)
                        
                        # Quality indicator
                        if similarity >= 80:
                            st.success("🎯 Excellent match - highly relevant content")
                        elif similarity >= 60:
                            st.info("👍 Good match - relevant content")
                        else:
                            st.warning("⚠️ Fair match - somewhat relevant content")
                    
                    st.markdown("---")
            
            else:
                st.warning(f"No articles found with ≥{MIN_SIMILARITY_THRESHOLD}% similarity. Try different keywords or check if data is synced.")
                
                # Suggestions for better results
                st.markdown("""
                **💡 Tips for better results:**
                - Try broader terms: "court" instead of "court case"
                - Use synonyms: "legal" instead of "lawsuit"
                - Check different spellings or variations
                - Ensure your data is synced from MySQL
                """)
    
    elif query and not search_clicked:
        st.info("👆 Click 'Search' button to find articles")
    
    # Welcome message
    if not query:
        st.markdown(f"""
        ### 🎯 How to Use
        
        1. **Enter your search query** in the search box above
        2. **Click Search** to find relevant news articles
        3. **View results** with similarity scores (minimum {MIN_SIMILARITY_THRESHOLD}%)
        4. **Expand articles** to read full content with quality indicators
        
        ### 🚀 Features
        
        - **Semantic Search**: Understands meaning, not just keywords
        - **Smart Filtering**: Only shows results ≥{MIN_SIMILARITY_THRESHOLD}% relevant
        - **Quality Scoring**: Color-coded similarity indicators
        - **Fast Results**: Vector-based search for instant results
        - **Daily Updates**: Automatically syncs with your MySQL database
        
        ### 📊 Search Quality Levels
        
        - **🎯 80%+ (Excellent)**: Perfect match, highly relevant
        - **👍 60-79% (Good)**: Strong relevance, related concepts  
        - **⚠️ 40-59% (Fair)**: Moderate relevance, tangential topics
        - **❌ <40%**: Filtered out (not shown)
        
        ### 🔍 Search Tips
        
        - Use natural language: "court cases involving builders"
        - Try different phrasings: "legal issues" vs "court problems"
        - Be specific: "DLF Gurgaon construction" vs just "construction"
        - Broader terms often work better than very specific ones
        """)

if __name__ == "__main__":
    main()