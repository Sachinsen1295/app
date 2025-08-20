#!/usr/bin/env python3
"""
Daily sync scheduler for MySQL to Vector Database
Runs the sync process automatically every day
"""

import schedule
import time
import logging
from datetime import datetime
from sync_vectors import sync_mysql_to_vectors

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('daily_sync.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def run_daily_sync():
    """Run the daily sync job"""
    logger.info("🔄 Starting scheduled daily sync...")
    
    try:
        success = sync_mysql_to_vectors()
        
        if success:
            logger.info("✅ Daily sync completed successfully!")
        else:
            logger.error("❌ Daily sync failed!")
            
    except Exception as e:
        logger.error(f"❌ Daily sync error: {e}")

def main():
    """Main scheduler function"""
    logger.info("🚀 Starting daily sync scheduler...")
    
    # Schedule daily sync at 2:00 AM
    schedule.every().day.at("02:00").do(run_daily_sync)
    
    # Also allow running sync every hour for testing
    # schedule.every().hour.do(run_daily_sync)
    
    logger.info("📅 Scheduled daily sync at 2:00 AM")
    logger.info("⏰ Scheduler is running... Press Ctrl+C to stop")
    
    # Run initial sync
    logger.info("🔄 Running initial sync...")
    run_daily_sync()
    
    # Keep scheduler running
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("🛑 Daily sync scheduler stopped by user")
    except Exception as e:
        logger.error(f"❌ Scheduler error: {e}")