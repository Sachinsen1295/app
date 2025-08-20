from fastapi import FastAPI, APIRouter, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import mysql.connector
from mysql.connector import Error
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import re
from bs4 import BeautifulSoup


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection (keeping existing)
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# MySQL connection configuration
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

# Create the main app without a prefix
app = FastAPI(title="News Search API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class StatusCheckCreate(BaseModel):
    client_name: str

class NewsItem(BaseModel):
    id: int
    news_date: str
    source: str
    type: str
    title: str
    city: str
    description: str
    clean_description: str

class SearchRequest(BaseModel):
    query: str

class SearchResponse(BaseModel):
    results: List[NewsItem]
    total_count: int
    query: str


# Keyword expansion for smart search
KEYWORD_EXPANSIONS = {
    'court': ['court', 'legal', 'lawsuit', 'litigation', 'judge', 'trial', 'hearing', 'verdict', 'case'],
    'illegal': ['illegal', 'unlawful', 'violation', 'breach', 'fraud', 'scam', 'criminal'],
    'property': ['property', 'real estate', 'land', 'building', 'construction', 'development'],
    'dlf': ['dlf', 'developer', 'builder', 'construction company'],
    'government': ['government', 'authority', 'municipal', 'administration', 'official', 'ministry'],
    'business': ['business', 'company', 'corporate', 'commercial', 'industry', 'firm'],
    'finance': ['finance', 'financial', 'money', 'investment', 'loan', 'bank', 'economic'],
    'environment': ['environment', 'pollution', 'green', 'eco', 'waste', 'clean'],
    'technology': ['technology', 'tech', 'digital', 'software', 'innovation', 'startup'],
    'health': ['health', 'medical', 'hospital', 'doctor', 'treatment', 'healthcare'],
    'education': ['education', 'school', 'university', 'student', 'academic', 'learning'],
    'transport': ['transport', 'traffic', 'road', 'metro', 'airport', 'railway']
}


def get_mysql_connection():
    """Create MySQL connection"""
    try:
        connection = mysql.connector.connect(**mysql_config)
        if connection.is_connected():
            return connection
    except Error as e:
        logging.error(f"MySQL connection error: {e}")
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")
    return None


def clean_html_text(html_content):
    """Convert HTML content to clean text"""
    if not html_content:
        return ""
    
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Get text and clean it
        text = soup.get_text()
        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text
    except Exception as e:
        logging.error(f"HTML cleaning error: {e}")
        return html_content


def expand_search_terms(query):
    """Expand search terms with related keywords"""
    query_lower = query.lower()
    expanded_terms = set(query_lower.split())
    
    for term in query_lower.split():
        for key, expansions in KEYWORD_EXPANSIONS.items():
            if term in key or key in term:
                expanded_terms.update(expansions)
    
    return list(expanded_terms)


def build_search_query(search_terms):
    """Build MySQL search query with expanded terms"""
    if not search_terms:
        return "", []
    
    conditions = []
    params = []
    
    for term in search_terms:
        term_condition = """
        (LOWER(title) LIKE %s OR 
         LOWER(description) LIKE %s OR 
         LOWER(city) LIKE %s OR
         LOWER(source) LIKE %s OR
         LOWER(type) LIKE %s)
        """
        conditions.append(term_condition)
        like_term = f"%{term}%"
        params.extend([like_term, like_term, like_term, like_term, like_term])
    
    where_clause = " OR ".join(conditions)
    
    query = f"""
    SELECT Id, NewsDate, Source, `Type`, Title, City, Description
    FROM news 
    WHERE {where_clause}
    ORDER BY NewsDate DESC
    LIMIT 50
    """
    
    return query, params


# API Routes
@api_router.get("/")
async def root():
    return {"message": "News Search API is running"}


@api_router.post("/search-news", response_model=SearchResponse)
async def search_news(request: SearchRequest):
    """Search news with smart keyword expansion"""
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Search query cannot be empty")
    
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Expand search terms
        expanded_terms = expand_search_terms(request.query)
        
        # Build and execute search query
        search_query, params = build_search_query(expanded_terms)
        cursor.execute(search_query, params)
        
        results = cursor.fetchall()
        
        # Process results
        news_items = []
        for row in results:
            clean_desc = clean_html_text(row['Description'])
            news_item = NewsItem(
                id=row['Id'],
                news_date=str(row['NewsDate']) if row['NewsDate'] else "",
                source=row['Source'] or "",
                type=row['Type'] or "",
                title=row['Title'] or "",
                city=row['City'] or "",
                description=row['Description'] or "",
                clean_description=clean_desc[:300] + "..." if len(clean_desc) > 300 else clean_desc
            )
            news_items.append(news_item)
        
        return SearchResponse(
            results=news_items,
            total_count=len(news_items),
            query=request.query
        )
        
    except Error as e:
        logging.error(f"MySQL query error: {e}")
        raise HTTPException(status_code=500, detail=f"Database query failed: {str(e)}")
    except Exception as e:
        logging.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")
    finally:
        if connection and connection.is_connected():
            cursor.close()
            connection.close()


@api_router.get("/news/{news_id}")
async def get_news_detail(news_id: int):
    """Get full news details by ID"""
    connection = None
    try:
        connection = get_mysql_connection()
        cursor = connection.cursor(dictionary=True)
        
        query = "SELECT * FROM news WHERE Id = %s"
        cursor.execute(query, (news_id,))
        result = cursor.fetchone()
        
        if not result:
            raise HTTPException(status_code=404, detail="News not found")
        
        clean_desc = clean_html_text(result['Description'])
        
        news_item = NewsItem(
            id=result['Id'],
            news_date=str(result['NewsDate']) if result['NewsDate'] else "",
            source=result['Source'] or "",
            type=result['Type'] or "",
            title=result['Title'] or "",
            city=result['City'] or "",
            description=result['Description'] or "",
            clean_description=clean_desc
        )
        
        return news_item
        
    except Error as e:
        logging.error(f"MySQL query error: {e}")
        raise HTTPException(status_code=500, detail=f"Database query failed: {str(e)}")
    finally:
        if connection and connection.is_connected():
            cursor.close()
            connection.close()


# Existing routes (keeping for compatibility)
@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.dict()
    status_obj = StatusCheck(**status_dict)
    _ = await db.status_checks.insert_one(status_obj.dict())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**status_check) for status_check in status_checks]


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()