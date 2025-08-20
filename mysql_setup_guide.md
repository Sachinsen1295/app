# MySQL News Search Setup Guide

## 1. 📝 Environment Configuration

Update your `/app/backend/.env` file with your MySQL credentials:

```env
# Existing MongoDB settings (keep these)
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"
CORS_ORIGINS="*"

# MySQL Configuration for News Database
MYSQL_HOST=your_mysql_host          # e.g., localhost or your server IP
MYSQL_PORT=3306                     # default MySQL port
MYSQL_USER=your_mysql_username      # your MySQL username
MYSQL_PASSWORD=your_mysql_password  # your MySQL password
MYSQL_DATABASE=your_database_name   # your database name
```

## 2. 🏗️ Required Database Structure

Your `news` table should have these columns:

```sql
CREATE TABLE news (
    Id INT PRIMARY KEY,
    NewsDate DATE,
    Source VARCHAR(255),
    `Type` VARCHAR(100),
    Title TEXT,
    City VARCHAR(100),
    Description TEXT
);
```

## 3. 🧪 Test Your Connection

Run the test script to verify everything works:

```bash
cd /app
python test_mysql_connection.py
```

This will:
- ✅ Test your MySQL connection
- ✅ Verify the `news` table exists
- ✅ Show table structure and sample data
- ✅ Create sample data if needed

## 4. 🔄 Restart Backend Service

After updating your `.env` file:

```bash
sudo supervisorctl restart backend
```

## 5. 📊 Expected Data Format

Your news data should look like this:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| Id | INT | Unique identifier | 1, 2, 3... |
| NewsDate | DATE | Publication date | 2024-01-15 |
| Source | VARCHAR | News source | Times of India |
| Type | VARCHAR | News category | Legal, Business |
| Title | TEXT | News headline | DLF Court Case Update |
| City | VARCHAR | Location | Delhi, Mumbai |
| Description | TEXT | Full article (HTML) | `<p>Article content...</p>` |

## 6. 🔍 Search Features

Once configured, your app will support:

### Smart Keyword Expansion
- **"court"** → finds: legal, lawsuit, litigation, judge, trial
- **"illegal"** → finds: unlawful, violation, breach, fraud
- **"property"** → finds: real estate, land, building, construction
- **"dlf"** → finds: developer, builder, construction company

### Search Capabilities
- ✅ Multi-field search (title, description, city, source, type)
- ✅ Case-insensitive matching
- ✅ Partial word matching
- ✅ HTML to clean text conversion
- ✅ Results sorted by date (newest first)

## 7. 🐛 Troubleshooting

### Common Issues:

**Connection Failed:**
- Check MySQL server is running
- Verify credentials are correct
- Ensure user has database permissions

**Table Not Found:**
- Make sure table is named exactly `news`
- Check column names match (case-sensitive)
- Verify you're connecting to the right database

**No Search Results:**
- Check if data exists in the table
- Verify Description column has content
- Try simpler search terms first

### Test API Endpoints:

```bash
# Test basic connection
curl http://localhost:8001/api/

# Test search (after configuring MySQL)
curl -X POST http://localhost:8001/api/search-news \
  -H "Content-Type: application/json" \
  -d '{"query": "court case"}'
```

## 8. 🚀 Once Everything Works

Your news search app will provide:
- 🔍 Intelligent search with keyword expansion
- 📱 Clean, responsive UI
- 📰 Easy-to-read results with metadata
- 🔍 Full article view in modal popup
- ⚡ Fast MySQL-based search

Enjoy your smart news search chatbot! 🎉