"""
Helper Functions - Utility functions untuk berbagai keperluan
"""

import os
import sys

# Add parent directory to path untuk import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.defaults import BASE_WWW_PATH


def input_with_default(prompt: str, default: str = "") -> str:
    """Input dengan default value (jika Enter ditekan, gunakan default)
    
    Args:
        prompt: Prompt untuk input
        default: Default value jika user tekan Enter
    
    Returns:
        Input dari user atau default value
    """
    if default:
        full_prompt = f"{prompt} [{default}]: "
    else:
        full_prompt = f"{prompt}: "
    
    result = input(full_prompt).strip()
    return result if result else default


def validate_path(path: str) -> bool:
    """Validasi apakah path ada
    
    Args:
        path: Path yang akan divalidasi
    
    Returns:
        True jika path ada, False jika tidak
    """
    if not os.path.exists(path):
        print(f"❌ Path tidak ditemukan: {path}")
        return False
    return True


def pause(message: str = "Tekan Enter untuk melanjutkan..."):
    """Pause execution dan tunggu user tekan Enter
    
    Args:
        message: Pesan yang ditampilkan sebelum pause
    """
    input(f"\n{message}")


def resolve_app_path(input_path: str) -> str:
    """Resolve path aplikasi dari input user
    
    Jika input adalah path lengkap (dimulai dengan /), gunakan langsung.
    Jika input adalah nama aplikasi saja, gabungkan dengan BASE_WWW_PATH.
    
    Args:
        input_path: Path atau nama aplikasi dari user
    
    Returns:
        Path lengkap ke aplikasi
    """
    if not input_path:
        return ""
    
    input_path = input_path.strip()
    
    # Jika sudah path lengkap (dimulai dengan /), gunakan langsung
    if input_path.startswith('/'):
        return os.path.abspath(os.path.expanduser(input_path))
    
    # Jika hanya nama aplikasi, gabungkan dengan base path
    return os.path.join(BASE_WWW_PATH, input_path)

