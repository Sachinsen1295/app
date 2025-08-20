#!/usr/bin/env python3
"""
Create demo vector data for testing the search functionality
This creates sample embeddings without requiring MySQL connection
"""

import chromadb
from sentence_transformers import SentenceTransformer
import json
from datetime import datetime

def create_demo_data():
    """Create demo news data with vectors for testing"""
    
    print("🚀 Creating demo vector data...")
    
    # Sample news articles
    demo_articles = [
        {
            'id': '1',
            'title': 'DLF Court Case: High Court Orders Investigation',
            'description': 'The Delhi High Court has ordered a comprehensive investigation into DLF\'s alleged illegal construction practices. The court noted serious violations in building permissions and environmental clearances. Residents have complained about unauthorized floors and commercial activities in residential areas.',
            'metadata': {
                'id': 1,
                'news_date': '2024-01-15',
                'source': 'Times of India',
                'type': 'Legal',
                'title': 'DLF Court Case: High Court Orders Investigation',
                'city': 'Delhi',
                'sync_date': datetime.now().isoformat()
            }
        },
        {
            'id': '2',
            'title': 'Property Dispute Escalates in Gurgaon',
            'description': 'A major property dispute involving multiple builders has escalated, with residents filing complaints about illegal construction and violation of approved plans. The municipal corporation has issued notices to several developers for unauthorized modifications to building structures.',
            'metadata': {
                'id': 2,
                'news_date': '2024-01-14',
                'source': 'Economic Times',
                'type': 'Business',
                'title': 'Property Dispute Escalates in Gurgaon',
                'city': 'Gurgaon',
                'sync_date': datetime.now().isoformat()
            }
        },
        {
            'id': '3',
            'title': 'Government Cracks Down on Illegal Buildings',
            'description': 'The municipal corporation has launched a major crackdown on illegal constructions, with over 200 buildings facing demolition notices for violating building codes. Officials have identified structures with unauthorized floors, commercial use in residential zones, and lack of proper approvals.',
            'metadata': {
                'id': 3,
                'news_date': '2024-01-13',
                'source': 'Hindu',
                'type': 'Legal',
                'title': 'Government Cracks Down on Illegal Buildings',
                'city': 'Mumbai',
                'sync_date': datetime.now().isoformat()
            }
        },
        {
            'id': '4',
            'title': 'Builder Faces Legal Action for Project Delays',
            'description': 'A prominent real estate developer is facing legal action from homebuyers over significant project delays and quality issues. The consumer court has directed the company to provide compensation and complete pending construction work within specified timelines.',
            'metadata': {
                'id': 4,
                'news_date': '2024-01-12',
                'source': 'Business Standard',
                'type': 'Legal',
                'title': 'Builder Faces Legal Action for Project Delays',
                'city': 'Bangalore',
                'sync_date': datetime.now().isoformat()
            }
        },
        {
            'id': '5',
            'title': 'Environmental Violations in Construction Projects',
            'description': 'Environmental authorities have identified multiple violations in ongoing construction projects, including illegal tree cutting, groundwater extraction without permits, and construction in ecologically sensitive areas. Several projects have been ordered to halt operations.',
            'metadata': {
                'id': 5,
                'news_date': '2024-01-11',
                'source': 'Environment Times',
                'type': 'Environment',
                'title': 'Environmental Violations in Construction Projects',
                'city': 'Pune',
                'sync_date': datetime.now().isoformat()
            }
        }
    ]
    
    try:
        # Load sentence transformer model
        print("📚 Loading AI model...")
        model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Initialize ChromaDB
        print("💾 Setting up vector database...")
        chroma_client = chromadb.PersistentClient(path="./chroma_db")
        
        # Delete existing collection if it exists
        try:
            chroma_client.delete_collection(name="news_collection")
        except:
            pass
        
        # Create new collection
        collection = chroma_client.create_collection(
            name="news_collection",
            metadata={"description": "Demo news articles with embeddings"}
        )
        
        # Prepare data
        documents = []
        metadatas = []
        ids = []
        
        for article in demo_articles:
            documents.append(article['description'])
            metadatas.append(article['metadata'])
            ids.append(article['id'])
        
        # Generate embeddings
        print("🧠 Creating AI embeddings...")
        embeddings = model.encode(documents).tolist()
        
        # Add to collection
        collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids,
            embeddings=embeddings
        )
        
        print(f"✅ Successfully created demo data with {len(documents)} articles!")
        print("\n🎯 Try these demo searches:")
        print("• 'court case'")
        print("• 'illegal construction'") 
        print("• 'property dispute'")
        print("• 'environmental violations'")
        print("• 'builder problems'")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating demo data: {e}")
        return False

if __name__ == "__main__":
    create_demo_data()