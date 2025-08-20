#!/usr/bin/env python3
"""
MySQL Connection Test Script
Run this script to test your MySQL connection and verify your news table structure
"""

import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / 'backend/.env')

def test_mysql_connection():
    """Test MySQL connection with your credentials"""
    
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
    
    print("=" * 50)
    print("MySQL Connection Test")
    print("=" * 50)
    
    # Display configuration (hide password)
    config_display = mysql_config.copy()
    config_display['password'] = '***' if config_display['password'] else 'NOT SET'
    
    for key, value in config_display.items():
        print(f"{key}: {value}")
    
    print("\n" + "=" * 50)
    
    connection = None
    try:
        print("🔄 Attempting to connect to MySQL...")
        connection = mysql.connector.connect(**mysql_config)
        
        if connection.is_connected():
            print("✅ Successfully connected to MySQL!")
            
            cursor = connection.cursor()
            
            # Test database info
            cursor.execute("SELECT DATABASE();")
            database_name = cursor.fetchone()
            print(f"Connected to database: {database_name[0]}")
            
            # Check if news table exists
            cursor.execute("SHOW TABLES LIKE 'news';")
            table_exists = cursor.fetchone()
            
            if table_exists:
                print("✅ 'news' table found!")
                
                # Get table structure
                cursor.execute("DESCRIBE news;")
                columns = cursor.fetchall()
                
                print("\n📋 Table Structure:")
                print("-" * 40)
                for column in columns:
                    print(f"  {column[0]} | {column[1]} | {column[2]}")
                
                # Count total records
                cursor.execute("SELECT COUNT(*) FROM news;")
                count = cursor.fetchone()
                print(f"\n📊 Total news records: {count[0]}")
                
                # Show sample record
                cursor.execute("SELECT Id, NewsDate, Source, `Type`, Title, City FROM news LIMIT 1;")
                sample = cursor.fetchone()
                
                if sample:
                    print("\n📰 Sample Record:")
                    print("-" * 40)
                    print(f"  ID: {sample[0]}")
                    print(f"  Date: {sample[1]}")
                    print(f"  Source: {sample[2]}")
                    print(f"  Type: {sample[3]}")
                    print(f"  Title: {sample[4]}")
                    print(f"  City: {sample[5]}")
                
                print("\n🎉 Your database is ready for the news search app!")
                
            else:
                print("❌ 'news' table not found!")
                print("Please make sure your table is named 'news' and has the required columns:")
                print("  - Id, NewsDate, Source, Type, Title, City, Description")
                
    except Error as e:
        print(f"❌ MySQL Connection Error: {e}")
        print("\n🔧 Troubleshooting Tips:")
        print("1. Check your MySQL credentials in backend/.env")
        print("2. Ensure MySQL server is running")
        print("3. Verify the database name is correct")
        print("4. Check if the user has proper permissions")
        
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")
        
    finally:
        if connection and connection.is_connected():
            cursor.close()
            connection.close()
            print("\n🔌 MySQL connection closed.")

def create_sample_data():
    """Create sample news data for testing (optional)"""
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
    
    connection = None
    try:
        connection = mysql.connector.connect(**mysql_config)
        cursor = connection.cursor()
        
        # Sample data
        sample_news = [
            (1, '2024-01-15', 'Times of India', 'Legal', 'DLF Court Case: High Court Orders Investigation', 'Delhi', '<p>The Delhi High Court has ordered a comprehensive investigation into DLF\'s alleged illegal construction practices. The court noted serious violations in building permissions and environmental clearances.</p>'),
            (2, '2024-01-14', 'Economic Times', 'Business', 'Property Dispute Escalates in Gurgaon', 'Gurgaon', '<p>A major property dispute involving multiple builders has escalated, with residents filing complaints about illegal construction and violation of approved plans.</p>'),
            (3, '2024-01-13', 'Hindu', 'Legal', 'Government Cracks Down on Illegal Buildings', 'Mumbai', '<p>The municipal corporation has launched a major crackdown on illegal constructions, with over 200 buildings facing demolition notices for violating building codes.</p>')
        ]
        
        # Create table if it doesn't exist
        create_table_query = """
        CREATE TABLE IF NOT EXISTS news (
            Id INT PRIMARY KEY,
            NewsDate DATE,
            Source VARCHAR(255),
            `Type` VARCHAR(100),
            Title TEXT,
            City VARCHAR(100),
            Description TEXT
        );
        """
        
        cursor.execute(create_table_query)
        
        # Insert sample data
        insert_query = """
        INSERT IGNORE INTO news (Id, NewsDate, Source, `Type`, Title, City, Description)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        
        cursor.executemany(insert_query, sample_news)
        connection.commit()
        
        print("✅ Sample data created successfully!")
        print("You can now test the news search functionality.")
        
    except Error as e:
        print(f"❌ Error creating sample data: {e}")
    finally:
        if connection and connection.is_connected():
            cursor.close()
            connection.close()

if __name__ == "__main__":
    print("News Search MySQL Test Script")
    print("=" * 50)
    
    choice = input("\nChoose an option:\n1. Test MySQL connection\n2. Create sample data\n3. Both\nEnter choice (1-3): ")
    
    if choice in ['1', '3']:
        test_mysql_connection()
    
    if choice in ['2', '3']:
        print("\n" + "=" * 50)
        create_sample = input("\nDo you want to create sample news data? (y/n): ")
        if create_sample.lower() == 'y':
            create_sample_data()