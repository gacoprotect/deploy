"""
Domain Parser - Utility untuk parse domain input dari user
"""

import re


def parse_domains(domains_input: str) -> list:
    """Parse domain input dari user
    Handle berbagai format: koma, spasi, atau kombinasi
    
    Args:
        domains_input: Input domain dari user (bisa dipisah koma atau spasi)
    
    Returns:
        List of domains yang sudah dibersihkan
    """
    if not domains_input:
        return []
    
    # Normalize: replace multiple spaces dengan single space
    domains_input = re.sub(r'\s+', ' ', domains_input.strip())
    
    # Split by comma first, then by space
    domains = []
    
    # Split by comma
    comma_parts = [part.strip() for part in domains_input.split(',')]
    
    for part in comma_parts:
        if not part:
            continue
        
        # Jika ada spasi di dalam part, split lagi
        space_parts = [p.strip() for p in part.split() if p.strip()]
        domains.extend(space_parts)
    
    # Remove duplicates while preserving order
    seen = set()
    unique_domains = []
    for domain in domains:
        if domain and domain not in seen:
            seen.add(domain)
            unique_domains.append(domain)
    
    return unique_domains

