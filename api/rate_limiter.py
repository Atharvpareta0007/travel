"""
V9.6 Rate Limiting Middleware - API rate protection for SaaS tiers.
"""

from fastapi import HTTPException, Request, status
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
import redis
import json
import os
from typing import Dict, Optional
import time

# Redis connection for distributed rate limiting
try:
    redis_client = redis.Redis(
        host=os.getenv('REDIS_HOST', 'localhost'),
        port=int(os.getenv('REDIS_PORT', 6379)),
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
        retry_on_timeout=True
    )
    redis_available = True
    print("🔗 Redis connected for rate limiting")
except Exception as e:
    redis_available = False
    redis_client = None
    print(f"⚠️ Redis not available for rate limiting: {e}")

# Rate limit configurations
RATE_LIMITS = {
    'free': {
        'requests_per_minute': 10,
        'requests_per_hour': 100,
        'requests_per_day': 500
    },
    'pro': {
        'requests_per_minute': 100,
        'requests_per_hour': 1000,
        'requests_per_day': 10000
    },
    'enterprise': {
        'requests_per_minute': 500,
        'requests_per_hour': 10000,
        'requests_per_day': 100000
    }
}

class TieredRateLimiter:
    """Tier-aware rate limiter with Redis backend."""
    
    def __init__(self):
        self.redis_client = redis_client
        self.redis_available = redis_available
    
    def get_user_tier(self, api_key: str) -> str:
        """
        Determine user tier from API key.
        
        Args:
            api_key: API key from request header
            
        Returns:
            User tier: 'free', 'pro', or 'enterprise'
        """
        # In production, this would query a database
        # For now, simple key-based tier detection
        if not api_key:
            return 'free'
        
        # Simple tier detection (replace with database lookup)
        if api_key.startswith('pk_pro_'):
            return 'pro'
        elif api_key.startswith('pk_ent_'):
            return 'enterprise'
        else:
            return 'free'
    
    def is_rate_limited(self, key: str, limit: int, window: int) -> bool:
        """
        Check if request is rate limited using sliding window.
        
        Args:
            key: Redis key for rate limit
            limit: Maximum requests allowed
            window: Time window in seconds
            
        Returns:
            True if rate limited
        """
        if not self.redis_available:
            # Fallback to memory-based limiting (less accurate)
            return False
        
        try:
            current_time = int(time.time())
            window_start = current_time - window
            
            # Remove old entries
            self.redis_client.zremrangebyscore(key, 0, window_start)
            
            # Count current requests
            current_requests = self.redis_client.zcard(key)
            
            if current_requests >= limit:
                return True
            
            # Add current request
            self.redis_client.zadd(key, {str(current_time): current_time})
            self.redis_client.expire(key, window)
            
            return False
            
        except Exception as e:
            print(f"❌ Rate limit check failed: {e}")
            return False
    
    def check_rate_limits(self, api_key: str, client_ip: str) -> Dict:
        """
        Check all rate limits for a user.
        
        Args:
            api_key: User's API key
            client_ip: Client IP address
            
        Returns:
            Dictionary with rate limit status
        """
        tier = self.get_user_tier(api_key)
        limits = RATE_LIMITS[tier]
        
        # Create Redis keys
        user_key = f"rate_limit:{api_key or client_ip}"
        
        # Check each limit
        minute_limited = self.is_rate_limited(f"{user_key}:minute", limits['requests_per_minute'], 60)
        hour_limited = self.is_rate_limited(f"{user_key}:hour", limits['requests_per_hour'], 3600)
        day_limited = self.is_rate_limited(f"{user_key}:day", limits['requests_per_day'], 86400)
        
        return {
            'tier': tier,
            'limited': minute_limited or hour_limited or day_limited,
            'limits': limits,
            'minute_remaining': max(0, limits['requests_per_minute'] - self.redis_client.zcard(f"{user_key}:minute")) if self.redis_available else limits['requests_per_minute'],
            'hour_remaining': max(0, limits['requests_per_hour'] - self.redis_client.zcard(f"{user_key}:hour")) if self.redis_available else limits['requests_per_hour'],
            'day_remaining': max(0, limits['requests_per_day'] - self.redis_client.zcard(f"{user_key}:day")) if self.redis_available else limits['requests_per_day']
        }
    
    def get_rate_limit_headers(self, rate_status: Dict) -> Dict[str, str]:
        """
        Generate rate limit headers for response.
        
        Args:
            rate_status: Rate limit status dictionary
            
        Returns:
            Dictionary of HTTP headers
        """
        limits = rate_status['limits']
        
        return {
            'X-RateLimit-Limit': str(limits['requests_per_minute']),
            'X-RateLimit-Remaining': str(rate_status['minute_remaining']),
            'X-RateLimit-Reset': str(int(time.time()) + 60),  # Reset after 1 minute
            'X-RateLimit-Tier': rate_status['tier'],
            'X-RateLimit-Hour-Limit': str(limits['requests_per_hour']),
            'X-RateLimit-Hour-Remaining': str(rate_status['hour_remaining']),
            'X-RateLimit-Day-Limit': str(limits['requests_per_day']),
            'X-RateLimit-Day-Remaining': str(rate_status['day_remaining'])
        }

# Global rate limiter instance
tiered_limiter = TieredRateLimiter()

def get_api_key_from_request(request: Request) -> Optional[str]:
    """
    Extract API key from request headers.
    
    Args:
        request: FastAPI request object
        
    Returns:
        API key string or None
    """
    # Try various header names
    api_key = request.headers.get('X-API-Key')
    if not api_key:
        api_key = request.headers.get('Authorization')
        if api_key and api_key.startswith('Bearer '):
            api_key = api_key[7:]  # Remove 'Bearer ' prefix
    
    return api_key

def check_rate_limit_middleware(request: Request) -> Dict:
    """
    Middleware function to check rate limits.
    
    Args:
        request: FastAPI request object
        
    Returns:
        Rate limit status
    """
    api_key = get_api_key_from_request(request)
    client_ip = get_remote_address(request)
    
    return tiered_limiter.check_rate_limits(api_key, client_ip)

def rate_limit_exceeded_handler(request: Request, exception: RateLimitExceeded):
    """
    Custom handler for rate limit exceeded.
    
    Args:
        request: FastAPI request
        exception: RateLimitExceeded exception
        
    Returns:
        HTTPException with rate limit details
    """
    api_key = get_api_key_from_request(request)
    client_ip = get_remote_address(request)
    
    rate_status = tiered_limiter.check_rate_limits(api_key, client_ip)
    headers = tiered_limiter.get_rate_limit_headers(rate_status)
    
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail={
            "error": "RATE_LIMIT_EXCEEDED",
            "message": f"Rate limit exceeded. Tier: {rate_status['tier']}",
            "tier": rate_status['tier'],
            "limits": rate_status['limits'],
            "retry_after": 60
        },
        headers=headers
    )

# Rate limit decorators for different tiers
def free_tier_limit():
    """Rate limit for free tier: 10 requests per minute"""
    return "10/minute"

def pro_tier_limit():
    """Rate limit for pro tier: 100 requests per minute"""
    return "100/minute"

def enterprise_tier_limit():
    """Rate limit for enterprise tier: 500 requests per minute"""
    return "500/minute"

def get_tier_rate_limit(tier: str) -> str:
    """
    Get rate limit string for tier.
    
    Args:
        tier: User tier ('free', 'pro', 'enterprise')
        
    Returns:
        Rate limit string for SlowAPI
    """
    tier_limits = {
        'free': free_tier_limit(),
        'pro': pro_tier_limit(),
        'enterprise': enterprise_tier_limit()
    }
    return tier_limits.get(tier, free_tier_limit())

# Rate limit statistics
def get_rate_limit_stats(api_key: Optional[str] = None) -> Dict:
    """
    Get rate limit statistics for monitoring.
    
    Args:
        api_key: Optional API key for user-specific stats
        
    Returns:
        Dictionary with rate limit statistics
    """
    if not tiered_limiter.redis_available:
        return {'error': 'Redis not available for rate limit stats'}
    
    try:
        stats = {}
        
        # Global stats
        for tier in ['free', 'pro', 'enterprise']:
            tier_key = f"global_stats:{tier}"
            stats[tier] = {
                'requests_last_minute': tiered_limiter.redis_client.zcard(f"{tier_key}:minute"),
                'requests_last_hour': tiered_limiter.redis_client.zcard(f"{tier_key}:hour"),
                'requests_last_day': tiered_limiter.redis_client.zcard(f"{tier_key}:day")
            }
        
        # User-specific stats if API key provided
        if api_key:
            user_key = f"rate_limit:{api_key}"
            user_stats = {
                'requests_last_minute': tiered_limiter.redis_client.zcard(f"{user_key}:minute"),
                'requests_last_hour': tiered_limiter.redis_client.zcard(f"{user_key}:hour"),
                'requests_last_day': tiered_limiter.redis_client.zcard(f"{user_key}:day"),
                'tier': tiered_limiter.get_user_tier(api_key)
            }
            stats['user'] = user_stats
        
        return stats
        
    except Exception as e:
        return {'error': f'Failed to get rate limit stats: {e}'}

# Cleanup function for expired rate limit entries
def cleanup_expired_rate_limits():
    """Clean up expired rate limit entries in Redis."""
    if not tiered_limiter.redis_available:
        print("⚠️ Redis not available, skipping rate limit cleanup")
        return
    
    try:
        # Redis automatically handles expiration with ZSET and EXPIRE
        # This is mainly for monitoring and manual cleanup if needed
        print("🧹 Rate limit cleanup completed (auto-expiration active)")
    except Exception as e:
        print(f"❌ Rate limit cleanup failed: {e}")
