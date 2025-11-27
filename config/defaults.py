"""
Default Configuration - Default items untuk link dan copy
"""

# Base path untuk aplikasi di production
BASE_WWW_PATH = "/home/webserver-1/www"


def get_default_items_to_link() -> list:
    """
    Rekomendasi folder/file yang perlu di-link (shared antara dev dan production)
    Folder ini biasanya berisi kode yang sama antara dev dan production
    
    Returns:
        List default items untuk di-link
    """
    return [
        "app",           # Kode aplikasi utama
        "bootstrap",     # Bootstrap Laravel
        "config",        # Konfigurasi (bisa juga di-copy jika ada perbedaan)
        "database",      # Migrations, seeders, factories
        "resources",     # Views, assets source
        "routes",        # Route definitions
        "vendor",        # Composer dependencies
        "node_modules",  # Node modules
        "artisan",       # Laravel CLI
        # "tests",         # Test files
    ]


def get_default_items_to_copy() -> list:
    """
    Rekomendasi folder/file yang perlu di-copy (production-specific)
    Folder ini biasanya berbeda antara dev dan production
    
    Returns:
        List default items untuk di-copy
    """
    return [
        "public",        # Web root (mungkin ada .htaccess atau config khusus)
        "storage",       # Storage folder (perlu writable, mungkin berbeda permissions)
        ".env",          # Environment file (pasti berbeda dev vs prod)
        "composer.json", # Composer config
        "composer.lock", # Composer lock file
        "package-lock.json", # Node modules lock file
        "package.json", # Node modules package file
        "vite.config.ts", # Vite config file
    ]

