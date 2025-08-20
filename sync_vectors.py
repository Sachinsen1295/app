#!/usr/bin/env python3
"""
MySQL to Vector Database Sync Script
Reads news data from MySQL, creates embeddings, and updates ChromaDB
"""

import mysql.connector
from mysql.connector import Error
import chromadb
from sentence_transformers import SentenceTransformer
import os
from dotenv import load_dotenv
from bs4 import BeautifulSoup
import json
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sync_vectors.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv('.env')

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
        logger.error(f"HTML cleaning error: {e}")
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
        logger.error(f"MySQL connection error: {e}")
        return None

def fetch_news_from_mysql():
    """Fetch all news from MySQL database"""
    connection = get_mysql_connection()
    if not connection:
        return []
    
    try:
        cursor = connection.cursor(dictionary=True)
        
        # Fetch all news articles
        query = """
        SELECT Id, NewsDate, Source, `Type`, Title, City, Description
        FROM news 
        ORDER BY NewsDate DESC
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        logger.info(f"Fetched {len(results)} news articles from MySQL")
        return results
        
    except Error as e:
        logger.error(f"MySQL query error: {e}")
        return []
    finally:
        if connection and connection.is_connected():
            cursor.close()
            connection.close()

def sync_mysql_to_vectors():
    """Main sync function - reads from MySQL and updates ChromaDB"""
    logger.info("Starting MySQL to Vector sync...")
    
    try:
        # Load sentence transformer model
        logger.info("Loading sentence transformer model...")
        model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Initialize ChromaDB
        logger.info("Initializing ChromaDB...")
        chroma_client = chromadb.PersistentClient(path="./chroma_db")
        
        # Get or create collection
        collection = chroma_client.get_or_create_collection(
            name="news_collection",
            metadata={"description": "News articles with embeddings"}
        )
        
        # Fetch news from MySQL
        news_articles = fetch_news_from_mysql()
        
        if not news_articles:
            logger.warning("No news articles found in MySQL")
            return False
        
        # Prepare data for vector storage
        documents = []
        metadatas = []
        ids = []
        
        logger.info("Processing articles and creating embeddings...")
        
        for article in news_articles:
            # Clean HTML description
            clean_description = clean_html_text(article['Description'])
            
            # Combine title and description for better search
            combined_text = f"{article['Title']} {clean_description}"
            
            # Prepare metadata
            metadata = {
                'id': article['Id'],
                'news_date': str(article['NewsDate']) if article['NewsDate'] else '',
                'source': article['Source'] or '',
                'type': article['Type'] or '',
                'title': article['Title'] or '',
                'city': article['City'] or '',
                'original_description': article['Description'] or '',
                'sync_date': datetime.now().isoformat()
            }
            
            documents.append(clean_description)  # Store clean text for search
            metadatas.append(metadata)
            ids.append(str(article['Id']))
        
        # Clear existing collection and add new data
        logger.info("Updating vector database...")
        
        # Delete existing collection and recreate to ensure clean data
        try:
            chroma_client.delete_collection(name="news_collection")
        except:
            pass  # Collection might not exist
        
        collection = chroma_client.create_collection(
            name="news_collection",
            metadata={"description": "News articles with embeddings"}
        )
        
        # Add documents in batches to avoid memory issues
        batch_size = 100
        total_batches = (len(documents) + batch_size - 1) // batch_size
        
        for i in range(0, len(documents), batch_size):
            batch_docs = documents[i:i+batch_size]
            batch_metadatas = metadatas[i:i+batch_size]
            batch_ids = ids[i:i+batch_size]
            
            # Generate embeddings for this batch
            embeddings = model.encode(batch_docs).tolist()
            
            # Add to collection
            collection.add(
                documents=batch_docs,
                metadatas=batch_metadatas,
                ids=batch_ids,
                embeddings=embeddings
            )
            
            batch_num = (i // batch_size) + 1
            logger.info(f"Processed batch {batch_num}/{total_batches}")
        
        logger.info(f"✅ Successfully synced {len(documents)} articles to vector database")
        
        # Log collection stats
        final_count = collection.count()
        logger.info(f"Final vector database count: {final_count}")
        
        return True
        
    except Exception as e:
        logger.error(f"Sync error: {e}")
        return False

def main():
    """Main function for running sync"""
    print("=" * 50)
    print("News Vector Database Sync")
    print("=" * 50)
    
    success = sync_mysql_to_vectors()
    
    if success:
        print("✅ Sync completed successfully!")
    else:
        print("❌ Sync failed - check logs for details")
    
    print("=" * 50)

if __name__ == "__main__":
    main()