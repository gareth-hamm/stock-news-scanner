import pytz
from datetime import datetime, time
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import logging
from src.services.simple_scanner import SimpleNewsScanner
from src.models.news import db, ScanLog

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MarketScheduler:
    def __init__(self, app=None):
        self.app = app
        self.scheduler = BackgroundScheduler()
        self.scanner = SimpleNewsScanner()
        self.eastern_tz = pytz.timezone('US/Eastern')
        
    def init_app(self, app):
        """Initialize the scheduler with Flask app context."""
        self.app = app
        
    def is_market_open(self):
        """Check if the US stock market is currently open."""
        et_now = datetime.now(self.eastern_tz)
        
        # Check if it's a weekday (Monday=0, Sunday=6)
        if et_now.weekday() >= 5:  # Saturday or Sunday
            return False
        
        # Market hours: 9:30 AM - 4:00 PM ET
        market_open = time(9, 30)
        market_close = time(16, 0)
        current_time = et_now.time()
        
        return market_open <= current_time <= market_close
    
    def is_trading_day(self):
        """Check if today is a trading day (excludes weekends and major holidays)."""
        et_now = datetime.now(self.eastern_tz)
        
        # Basic check for weekends
        if et_now.weekday() >= 5:
            return False
        
        # TODO: Add holiday calendar check for more accuracy
        # For now, we'll just exclude weekends
        return True
    
    def scheduled_reddit_scan(self):
        """Perform scheduled Reddit scan during market hours."""
        try:
            # Double-check market hours before scanning
            if not self.is_market_open() or not self.is_trading_day():
                logger.info("Market is closed, skipping scheduled scan")
                return
            
            logger.info("Starting scheduled Reddit scan")
            
            with self.app.app_context():
                # Create scan log
                scan_log = ScanLog(
                    scan_type='reddit_scheduled',
                    status='running',
                    started_at=datetime.utcnow()
                )
                db.session.add(scan_log)
                db.session.commit()
                
                start_time = datetime.utcnow()
                
                try:
                    # Scan multiple financial subreddits
                    subreddits = ['stocks', 'investing', 'SecurityAnalysis', 'StockMarket', 'ValueInvesting']
                    posts = self.scanner.scan_reddit_posts(subreddits=subreddits, limit=30)
                    
                    # Process and save posts
                    saved_count = 0
                    errors_count = 0
                    
                    for post_data in posts:
                        try:
                            # Check if post already exists
                            from src.models.news import SocialPost
                            existing_post = SocialPost.query.filter_by(
                                platform='reddit',
                                post_id=post_data['post_id']
                            ).first()
                            
                            if not existing_post:
                                import json
                                social_post = SocialPost(
                                    platform=post_data['platform'],
                                    post_id=post_data['post_id'],
                                    title=post_data['title'],
                                    content=post_data['content'],
                                    author=post_data['author'],
                                    score=post_data['score'],
                                    comments_count=post_data['comments_count'],
                                    url=post_data['url'],
                                    subreddit=post_data['subreddit'],
                                    posted_at=post_data['posted_at'],
                                    sentiment_score=post_data['sentiment_score'],
                                    sentiment_label=post_data['sentiment_label'],
                                    mentioned_tickers=json.dumps(post_data['mentioned_tickers'])
                                )
                                db.session.add(social_post)
                                saved_count += 1
                                
                        except Exception as e:
                            logger.error(f"Error saving post {post_data.get('post_id')}: {str(e)}")
                            errors_count += 1
                            continue
                    
                    # Commit all posts
                    db.session.commit()
                    
                    # Update scan log
                    end_time = datetime.utcnow()
                    execution_time = (end_time - start_time).total_seconds()
                    
                    scan_log.status = 'success' if errors_count == 0 else 'partial'
                    scan_log.articles_found = saved_count
                    scan_log.errors_count = errors_count
                    scan_log.execution_time = execution_time
                    scan_log.completed_at = end_time
                    db.session.commit()
                    
                    logger.info(f"Scheduled scan completed: {saved_count} posts saved, {errors_count} errors")
                    
                except Exception as e:
                    logger.error(f"Error in scheduled scan: {str(e)}")
                    
                    # Update scan log with error
                    scan_log.status = 'error'
                    scan_log.error_details = str(e)
                    scan_log.completed_at = datetime.utcnow()
                    db.session.commit()
                    
        except Exception as e:
            logger.error(f"Critical error in scheduled scan: {str(e)}")
    
    def cleanup_old_data(self):
        """Clean up old data to prevent database bloat."""
        try:
            with self.app.app_context():
                from src.models.news import SocialPost, ScanLog
                from datetime import timedelta
                
                # Delete posts older than 7 days
                cutoff_date = datetime.utcnow() - timedelta(days=7)
                old_posts = SocialPost.query.filter(SocialPost.scraped_at < cutoff_date).all()
                
                for post in old_posts:
                    db.session.delete(post)
                
                # Delete scan logs older than 30 days
                log_cutoff_date = datetime.utcnow() - timedelta(days=30)
                old_logs = ScanLog.query.filter(ScanLog.completed_at < log_cutoff_date).all()
                
                for log in old_logs:
                    db.session.delete(log)
                
                db.session.commit()
                logger.info(f"Cleanup completed: {len(old_posts)} posts, {len(old_logs)} logs removed")
                
        except Exception as e:
            logger.error(f"Error in cleanup: {str(e)}")
    
    def start_scheduler(self):
        """Start the background scheduler with market hours jobs."""
        if self.scheduler.running:
            logger.warning("Scheduler is already running")
            return
        
        try:
            # Schedule Reddit scans every 10 minutes during market hours
            # Monday-Friday, 9:30 AM - 4:00 PM ET
            self.scheduler.add_job(
                func=self.scheduled_reddit_scan,
                trigger=CronTrigger(
                    minute='*/10',  # Every 10 minutes
                    hour='9-15',    # 9 AM to 3:59 PM (market closes at 4 PM)
                    day_of_week='mon-fri',  # Monday to Friday
                    timezone=self.eastern_tz
                ),
                id='reddit_scan_market_hours',
                name='Reddit Scan (Market Hours)',
                replace_existing=True
            )
            
            # Additional scan at market open (9:30 AM)
            self.scheduler.add_job(
                func=self.scheduled_reddit_scan,
                trigger=CronTrigger(
                    minute=30,
                    hour=9,
                    day_of_week='mon-fri',
                    timezone=self.eastern_tz
                ),
                id='reddit_scan_market_open',
                name='Reddit Scan (Market Open)',
                replace_existing=True
            )
            
            # Additional scan at market close (4:00 PM)
            self.scheduler.add_job(
                func=self.scheduled_reddit_scan,
                trigger=CronTrigger(
                    minute=0,
                    hour=16,
                    day_of_week='mon-fri',
                    timezone=self.eastern_tz
                ),
                id='reddit_scan_market_close',
                name='Reddit Scan (Market Close)',
                replace_existing=True
            )
            
            # Daily cleanup at 2 AM ET
            self.scheduler.add_job(
                func=self.cleanup_old_data,
                trigger=CronTrigger(
                    minute=0,
                    hour=2,
                    timezone=self.eastern_tz
                ),
                id='daily_cleanup',
                name='Daily Data Cleanup',
                replace_existing=True
            )
            
            # Start the scheduler
            self.scheduler.start()
            logger.info("Market scheduler started successfully")
            
            # Log scheduled jobs
            for job in self.scheduler.get_jobs():
                logger.info(f"Scheduled job: {job.name} - {job.trigger}")
                
        except Exception as e:
            logger.error(f"Error starting scheduler: {str(e)}")
    
    def stop_scheduler(self):
        """Stop the background scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Market scheduler stopped")
        else:
            logger.warning("Scheduler is not running")
    
    def get_scheduler_status(self):
        """Get current scheduler status and job information."""
        jobs = []
        if self.scheduler.running:
            for job in self.scheduler.get_jobs():
                jobs.append({
                    'id': job.id,
                    'name': job.name,
                    'next_run': job.next_run_time.isoformat() if job.next_run_time else None,
                    'trigger': str(job.trigger)
                })
        
        return {
            'running': self.scheduler.running,
            'market_open': self.is_market_open(),
            'trading_day': self.is_trading_day(),
            'jobs': jobs,
            'current_time_et': datetime.now(self.eastern_tz).isoformat()
        }

