"""APScheduler configuration and job management"""
import asyncio
from typing import Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime

from src.config.settings import settings
from src.utils.logger import logger
from src.utils.database import db
from src.crawler.scraper import BookScraper
from src.scheduler.detector import ChangeDetector
from src.scheduler.report import ReportGenerator


class CrawlerScheduler:
    """Scheduler for periodic crawling and change detection"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.scraper = BookScraper()
        self.detector = ChangeDetector()
        self.report_generator = ReportGenerator()
        self.is_running = False
    
    async def daily_crawl_job(self):
        """
        Daily crawl job that:
        1. Crawls all books
        2. Detects changes
        3. Generates report
        """
        logger.info("=" * 80)
        logger.info(f"Starting scheduled crawl job at {datetime.utcnow()}")
        logger.info("=" * 80)
        
        try:
            # Ensure database connection
            if not db.db:
                await db.connect()
            
            # Step 1: Crawl all books
            logger.info("Step 1: Crawling books...")
            crawl_stats = await self.scraper.crawl_all_books(resume=True)
            
            # Step 2: Detect changes (already done during crawl, but generate summary)
            logger.info("Step 2: Generating change summary...")
            change_summary = await self.detector.generate_change_summary(hours=24)
            
            # Step 3: Generate reports
            logger.info("Step 3: Generating reports...")
            
            # JSON report
            report_data = {
                'crawl_timestamp': datetime.utcnow().isoformat(),
                'crawl_stats': crawl_stats,
                'change_summary': change_summary
            }
            json_report = self.report_generator.generate_json_report(report_data)
            
            # CSV report
            if change_summary.get('changes'):
                csv_report = self.report_generator.generate_csv_report(change_summary['changes'])
            
            # Log summary
            summary_text = self.report_generator.generate_summary_report(change_summary)
            logger.info("\n" + summary_text)
            
            # Send alert if enabled
            if settings.enable_email_alerts:
                await self.send_email_alert(summary_text)
            
            logger.info("=" * 80)
            logger.info("Scheduled crawl job completed successfully")
            logger.info("=" * 80)
            
        except Exception as e:
            logger.error(f"Error in scheduled crawl job: {e}", exc_info=True)
    
    async def send_email_alert(self, message: str):
        """
        Send email alert about changes
        
        Args:
            message: Alert message
        """
        if not settings.enable_email_alerts:
            return
        
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            msg = MIMEMultipart()
            msg['From'] = settings.smtp_user
            msg['To'] = settings.alert_email
            msg['Subject'] = f"Book Crawler Alert - {datetime.utcnow().strftime('%Y-%m-%d')}"
            
            msg.attach(MIMEText(message, 'plain'))
            
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
            
            logger.info(f"Email alert sent to {settings.alert_email}")
            
        except Exception as e:
            logger.error(f"Error sending email alert: {e}")
    
    def start(self):
        """Start the scheduler"""
        if not settings.scheduler_enabled:
            logger.info("Scheduler is disabled in configuration")
            return
        
        # Add daily crawl job
        trigger = CronTrigger(
            hour=settings.scheduler_hour,
            minute=settings.scheduler_minute
        )
        
        self.scheduler.add_job(
            self.daily_crawl_job,
            trigger=trigger,
            id='daily_crawl',
            name='Daily Book Crawl and Change Detection',
            replace_existing=True
        )
        
        logger.info(f"Scheduled daily crawl at {settings.scheduler_hour:02d}:{settings.scheduler_minute:02d} UTC")
        
        self.scheduler.start()
        self.is_running = True
        logger.info("Scheduler started successfully")
    
    def stop(self):
        """Stop the scheduler"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            self.is_running = False
            logger.info("Scheduler stopped")
    
    async def trigger_manual_crawl(self):
        """Trigger a manual crawl immediately"""
        logger.info("Manual crawl triggered")
        await self.daily_crawl_job()
    
    def get_next_run_time(self) -> Optional[datetime]:
        """Get the next scheduled run time"""
        job = self.scheduler.get_job('daily_crawl')
        if job:
            return job.next_run_time
        return None
    
    def get_job_status(self) -> dict:
        """Get scheduler status information"""
        return {
            'running': self.is_running,
            'enabled': settings.scheduler_enabled,
            'next_run': self.get_next_run_time(),
            'schedule': f"{settings.scheduler_hour:02d}:{settings.scheduler_minute:02d} UTC"
        }


# Global scheduler instance
crawler_scheduler = CrawlerScheduler()


async def run_scheduler():
    """Run the scheduler (for standalone operation)"""
    logger.info("Starting Book Crawler Scheduler")
    
    # Connect to database
    await db.connect()
    
    try:
        # Start scheduler
        crawler_scheduler.start()
        
        # Keep running
        while True:
            await asyncio.sleep(60)  # Check every minute
            
    except KeyboardInterrupt:
        logger.info("Scheduler interrupted by user")
    finally:
        crawler_scheduler.stop()
        await db.disconnect()


if __name__ == "__main__":
    # Run scheduler from command line
    asyncio.run(run_scheduler())

