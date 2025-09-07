from flask import Blueprint, jsonify
import logging
from src.services.scheduler import MarketScheduler

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler_bp = Blueprint('scheduler', __name__)

# Global scheduler instance
market_scheduler = None

def init_scheduler(app):
    """Initialize the market scheduler with the Flask app."""
    global market_scheduler
    market_scheduler = MarketScheduler(app)
    market_scheduler.start_scheduler()

@scheduler_bp.route('/status', methods=['GET'])
def get_scheduler_status():
    """Get current scheduler status."""
    try:
        if market_scheduler is None:
            return jsonify({
                'success': False,
                'error': 'Scheduler not initialized'
            }), 500
        
        status = market_scheduler.get_scheduler_status()
        return jsonify({
            'success': True,
            'scheduler_status': status
        })
        
    except Exception as e:
        logger.error(f"Error getting scheduler status: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@scheduler_bp.route('/start', methods=['POST'])
def start_scheduler():
    """Start the scheduler."""
    try:
        if market_scheduler is None:
            return jsonify({
                'success': False,
                'error': 'Scheduler not initialized'
            }), 500
        
        market_scheduler.start_scheduler()
        return jsonify({
            'success': True,
            'message': 'Scheduler started successfully'
        })
        
    except Exception as e:
        logger.error(f"Error starting scheduler: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@scheduler_bp.route('/stop', methods=['POST'])
def stop_scheduler():
    """Stop the scheduler."""
    try:
        if market_scheduler is None:
            return jsonify({
                'success': False,
                'error': 'Scheduler not initialized'
            }), 500
        
        market_scheduler.stop_scheduler()
        return jsonify({
            'success': True,
            'message': 'Scheduler stopped successfully'
        })
        
    except Exception as e:
        logger.error(f"Error stopping scheduler: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

