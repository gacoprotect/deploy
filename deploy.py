#!/usr/bin/env python3
"""
Script untuk deploy aplikasi Laravel ke production
Membuat symlink untuk folder/file yang shared dan copy untuk yang production-specific

Struktur modular mengikuti standar ISO untuk memudahkan maintenance
"""

import os
import sys
import time
import shutil

# Import modules
from lib.ui import Colors, clear, print_header, print_list
from lib.history import input_with_history, get_history_path, save_readline_history, READLINE_AVAILABLE
from lib.file_operations import create_symlink, copy_item, rollback_operations
from lib.validation import check_duplicates, edit_list
from lib.nginx import check_and_setup_nginx, setup_nginx_sites
from config.defaults import get_default_items_to_link, get_default_items_to_copy
from utils.helpers import input_with_default, validate_path, pause, resolve_app_path, resolve_app_path
from utils.domain_parser import parse_domains


def deploy_app():
    """Main function untuk deploy aplikasi"""
    clear()
    time.sleep(1)
    print_header("Deploy Aplikasi Laravel ke Production")
    
    # Menu awal untuk memilih mode operasi
    print(f"\n{Colors.BOLD}Pilih mode operasi:{Colors.RESET}")
    print("  1. Setup Nginx Configuration saja")
    print("  2. Setup Folder/File Deploy (symlink & copy)")
    print("  3. Setup Nginx + Deploy Folder/File (keduanya)")
    
    mode_choice = input_with_default("\nPilih mode (1/2/3)", "2").strip()
    
    if mode_choice == "1":
        # Mode 1: Setup Nginx saja
        from lib.deploy_nginx import setup_nginx_only
        setup_nginx_only()
        return
    elif mode_choice == "2":
        # Mode 2: Deploy folder/file saja
        deploy_folder_file_only()
        return
    elif mode_choice == "3":
        # Mode 3: Keduanya (nginx + deploy)
        deploy_with_nginx()
        return
    else:
        print("❌ Pilihan tidak valid")
        return


def deploy_folder_file_only():
    """Deploy folder/file saja tanpa setup nginx"""
    print_header("Setup Folder/File Deploy")
    
    # Input path target (dev) dengan history support
    print(f"\n{Colors.BOLD}💡 Tips:{Colors.RESET}")
    print("   • Gunakan tombol ↑/↓ untuk melihat history path sebelumnya")
    print("   • Gunakan Tab untuk auto-complete path")
    target_path = input_with_history(f"\n{Colors.BOLD}Masukkan path target (folder dev yang akan dituju):{Colors.RESET} ").strip()
    if not target_path:
        print("❌ Path target tidak boleh kosong")
        return
    
    target_path = os.path.abspath(os.path.expanduser(target_path))
    
    if not validate_path(target_path):
        return
    
    # Input nama app
    app_name = input(f"\n{Colors.BOLD}Masukkan nama app:{Colors.RESET} ").strip()
    if not app_name:
        print("❌ Nama app tidak boleh kosong")
        return
    
    # Path symlink destination (gunakan resolve_app_path untuk konsistensi)
    www_path = resolve_app_path(app_name)
    
    clear()
    time.sleep(1)
    print_header("Informasi Deploy")
    print(f"\n📁 {Colors.BOLD}Path target:{Colors.RESET} {Colors.FOLDER}{target_path}{Colors.RESET}")
    print(f"📁 {Colors.BOLD}Path destination:{Colors.RESET} {Colors.FOLDER}{www_path}{Colors.RESET}")
    
    # Proses deploy folder/file
    from lib.deploy_folder_file import deploy_folder_file_process
    deploy_folder_file_process(target_path, www_path)


def deploy_with_nginx():
    """Deploy folder/file dan setup nginx (keduanya)"""
    print_header("Setup Nginx + Deploy Folder/File")
    
    # Input path target (dev) dengan history support
    print(f"\n{Colors.BOLD}💡 Tips:{Colors.RESET}")
    print("   • Gunakan tombol ↑/↓ untuk melihat history path sebelumnya")
    print("   • Gunakan Tab untuk auto-complete path")
    target_path = input_with_history(f"\n{Colors.BOLD}Masukkan path target (folder dev yang akan dituju):{Colors.RESET} ").strip()
    if not target_path:
        print("❌ Path target tidak boleh kosong")
        return
    
    target_path = os.path.abspath(os.path.expanduser(target_path))
    
    if not validate_path(target_path):
        return
    
    # Input nama app
    app_name = input(f"\n{Colors.BOLD}Masukkan nama app:{Colors.RESET} ").strip()
    if not app_name:
        print("❌ Nama app tidak boleh kosong")
        return
    
    # Path symlink destination (gunakan resolve_app_path untuk konsistensi)
    www_path = resolve_app_path(app_name)
    
    clear()
    time.sleep(1)
    print_header("Informasi Deploy")
    print(f"\n📁 {Colors.BOLD}Path target:{Colors.RESET} {Colors.FOLDER}{target_path}{Colors.RESET}")
    print(f"📁 {Colors.BOLD}Path destination:{Colors.RESET} {Colors.FOLDER}{www_path}{Colors.RESET}")
    
    # 1. Deploy folder/file dulu
    from lib.deploy_folder_file import deploy_folder_file_process
    deploy_success = deploy_folder_file_process(target_path, www_path)
    
    if not deploy_success:
        print("\n⚠️  Deploy folder/file gagal atau dibatalkan. Setup nginx dilewati.")
        return
    pause()
    # 2. Setup nginx setelah deploy berhasil
    clear()
    time.sleep(1)
    print_header("Setup Nginx Configuration")
    
    print(f"\n{Colors.BOLD}💡 Tips:{Colors.RESET} Bisa input lebih dari 1 domain, pisahkan dengan koma")
    print("   Contoh: domain.com, sub.domain.com, gaco.my.id")
    domains_input = input(f"\n{Colors.BOLD}Masukkan domain (ex: domain.com, sub.domain.com):{Colors.RESET} ").strip()
    
    if not domains_input:
        print("⚠️  Domain tidak diisi, skip setup nginx")
        return
    
    # Parse domains
    domains_list = parse_domains(domains_input)
    
    if not domains_list:
        print("⚠️  Tidak ada domain yang valid, skip setup nginx")
        return
    
    # Tanya PHP version
    php_version = input_with_default("PHP version (default: 8.3)", "8.3").strip() or "8.3"
    
    # Setup nginx
    clear()
    time.sleep(1)
    nginx_success = check_and_setup_nginx(www_path, domains_list, php_version)
    
    if nginx_success:
        print("\n✅ Setup nginx selesai!")
    else:
        print("\n⚠️  Setup nginx gagal atau dibatalkan.")


if __name__ == "__main__":
    try:
        clear()
        time.sleep(1)
        deploy_app()   
        # Save history di akhir
        if READLINE_AVAILABLE:
            history_path = get_history_path()
            if history_path:
                save_readline_history(history_path)
    except (KeyboardInterrupt, Exception):
        # Save history sebelum exit
        if READLINE_AVAILABLE:
            history_path = get_history_path()
            if history_path:
                save_readline_history(history_path)
        # Error sudah di-handle di dalam deploy_app dengan rollback
        sys.exit(1)
    