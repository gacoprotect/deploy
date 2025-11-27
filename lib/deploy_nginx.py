"""
Deploy Nginx Module - Functions untuk setup nginx configuration saja
"""

import os
import sys
import time

# Add parent directory to path untuk import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.ui import Colors, clear, print_header
from lib.nginx import check_and_setup_nginx
from utils.helpers import input_with_default, validate_path, resolve_app_path
from utils.domain_parser import parse_domains


def setup_nginx_only():
    """Setup nginx configuration saja tanpa deploy folder/file"""
    print_header("Setup Nginx Configuration")
    
    # Input path aplikasi
    print(f"\n{Colors.BOLD}💡 Tips:{Colors.RESET} Masukkan path lengkap atau nama aplikasi")
    print("   Contoh path lengkap: /home/webserver-1/www/siswa")
    print("   Contoh nama aplikasi: siswa")
    www_path_input = input(f"\n{Colors.BOLD}Masukkan path aplikasi (folder di www):{Colors.RESET} ").strip()
    
    if not www_path_input:
        print("❌ Path aplikasi tidak boleh kosong")
        return
    
    # Resolve path (handle nama aplikasi atau path lengkap)
    www_path = resolve_app_path(www_path_input)
    
    if not validate_path(www_path):
        return
    
    # Cek apakah folder public ada
    public_path = os.path.join(www_path, "public")
    if not os.path.exists(public_path):
        print(f"⚠️  Folder 'public' tidak ditemukan di {www_path}")
        print("   Pastikan ini adalah folder aplikasi Laravel yang benar")
        confirm = input_with_default("   Lanjutkan? (y/n)", "n").strip().lower()
        if confirm != 'y' and confirm != '':
            return
    
    # Input domain
    print(f"\n{Colors.BOLD}💡 Tips:{Colors.RESET} Bisa input lebih dari 1 domain, pisahkan dengan koma")
    print("   Contoh: domain.com, sub.domain.com, gaco.my.id")
    domains_input = input(f"\n{Colors.BOLD}Masukkan domain (ex: domain.com, sub.domain.com):{Colors.RESET} ").strip()
    
    if not domains_input:
        print("⚠️  Domain tidak diisi, setup nginx dibatalkan")
        return
    
    # Parse domains
    domains_list = parse_domains(domains_input)
    
    if not domains_list:
        print("⚠️  Tidak ada domain yang valid, setup nginx dibatalkan")
        return
    
    # Tanya PHP version
    php_version = input_with_default("PHP version (default: 8.3)", "8.3").strip() or "8.3"
    
    # Cek dan setup nginx
    clear()
    time.sleep(1)
    success = check_and_setup_nginx(www_path, domains_list, php_version)
    
    if success:
        print("\n✅ Setup nginx selesai!")
        print("\n📝 Catatan penting:")
        print("  1. Nginx config sudah include HTTPS headers untuk production")
        print("  2. APP_ENV otomatis di-set berdasarkan domain:")
        print("     • Domain dengan .gaco.my.id atau .com → production")
        print("     • Domain berakhir dengan .gaco → local")
        print("  3. Pastikan SSL certificate sudah dikonfigurasi untuk HTTPS")
        print("  4. Reload nginx: sudo systemctl reload nginx")
    else:
        print("\n⚠️  Setup nginx gagal atau dibatalkan")

