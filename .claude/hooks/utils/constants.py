#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.8"
# ///

"""
Constants for Claude Code Hooks.
"""

import os
from pathlib import Path

# Base directory for all logs
# Default is 'logs' in the current working directory
LOG_BASE_DIR = os.environ.get("CLAUDE_HOOKS_LOG_DIR", "logs")

def get_session_log_dir(session_id: str) -> Path:
    """
    Get the log directory for a specific session.

    Args:
        session_id: The Claude session ID

    Returns:
        Path object for the session's log directory
    """
    return Path(LOG_BASE_DIR) / session_id

def ensure_session_log_dir(session_id: str) -> Path:
    """
    Ensure the log directory for a session exists.

    Args:
        session_id: The Claude session ID

    Returns:
        Path object for the session's log directory
    """
    log_dir = get_session_log_dir(session_id)
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir

# Prime numbers constants for mathematical utilities
SMALL_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]

def get_first_n_primes(n: int) -> list[int]:
    """
    Get the first n prime numbers.
    
    Args:
        n: Number of primes to return
        
    Returns:
        List of first n prime numbers
    """
    if n <= 0:
        return []
    if n <= len(SMALL_PRIMES):
        return SMALL_PRIMES[:n]
    
    primes = SMALL_PRIMES.copy()
    candidate = SMALL_PRIMES[-1] + 2
    
    while len(primes) < n:
        is_prime = True
        for p in primes:
            if p * p > candidate:
                break
            if candidate % p == 0:
                is_prime = False
                break
        
        if is_prime:
            primes.append(candidate)
        
        candidate += 2
    
    return primes[:n]

def is_prime(num: int) -> bool:
    """
    Check if a number is prime.
    
    Args:
        num: Number to check
        
    Returns:
        True if prime, False otherwise
    """
    if num < 2:
        return False
    if num in SMALL_PRIMES:
        return True
    if num % 2 == 0:
        return False
    
    for i in range(3, int(num ** 0.5) + 1, 2):
        if num % i == 0:
            return False
    
    return True
