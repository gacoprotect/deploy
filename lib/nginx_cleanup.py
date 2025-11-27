"""
Nginx Cleanup Module - Functions untuk menghapus config nginx yang tidak terpakai
"""

import os
import sys

# Add parent directory to path untuk import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.nginx import run_sudo_command, read_nginx_config
from lib.ui import Colors
from utils.helpers import input_with_default


def list_conflicting_configs(domains_in_use: dict) -> list:
    """List semua config yang konflik dengan domain yang akan digunakan
    
    Args:
        domains_in_use: Dictionary dari check_domains_in_use
    
    Returns:
        List of unique config files yang konflik
    """
    configs = []
    seen = set()
    
    for domain, config_list in domains_in_use.items():
        for config in config_list:
            config_file = config['config_file']
            if config_file not in seen:
                seen.add(config_file)
                configs.append({
                    'file': config_file,
                    'domains': config['server_names'],
                    'root': config['root']
                })
    
    return configs


def delete_nginx_config(config_file: str, sudo_password: str = None) -> bool:
    """Hapus nginx config file dan semua symlink terkait di sites-enabled
    
    Args:
        config_file: Path ke config file
        sudo_password: Password sudo (optional)
    
    Returns:
        True jika berhasil, False jika gagal
    """
    try:
        from lib.nginx import run_sudo_command
        
        # Extract site name dari config file
        site_name = os.path.basename(config_file)
        enabled_link = f"/etc/nginx/sites-enabled/{site_name}"
        
        # Hapus symlink dengan nama yang sama
        if os.path.exists(enabled_link) or os.path.islink(enabled_link):
            unlink_cmd = f"rm -f {enabled_link}"
            result = run_sudo_command(unlink_cmd, sudo_password)
            if result and result.returncode != 0:
                return False
        
        # Hapus config file di sites-available
        if os.path.exists(config_file):
            rm_cmd = f"rm -f {config_file}"
            result = run_sudo_command(rm_cmd, sudo_password)
            if result and result.returncode != 0:
                return False
        
        # Hapus semua broken symlinks setelah hapus config
        # Ini akan menghapus semua symlink yang mengarah ke file yang tidak ada lagi
        cleanup_cmd = "find /etc/nginx/sites-enabled/ -type l ! -exec test -e {} \\; -delete 2>/dev/null || true"
        run_sudo_command(cleanup_cmd, sudo_password)
        
        return True
    except Exception:
        return False


def handle_domain_conflicts(domains_in_use: dict, sudo_password: str = None) -> tuple:
    """Handle domain conflicts dengan memberikan opsi ke user
    
    Args:
        domains_in_use: Dictionary dari check_domains_in_use
        sudo_password: Password sudo (optional)
    
    Returns:
        Tuple (action, result)
        - action: 'retry' (input domain lagi), 'continue' (lanjutkan), 'cancel' (batal)
        - result: domains list (jika retry), True/False (jika continue/cancel)
    """
    configs = list_conflicting_configs(domains_in_use)
    
    print(f"\n⚠️  {Colors.BOLD}Domain sudah dipakai di konfigurasi lain:{Colors.RESET}")
    print(f"\n📋 {Colors.BOLD}Konfigurasi yang konflik:{Colors.RESET}")
    
    for i, config in enumerate(configs, 1):
        print(f"\n   {Colors.NUMBER}{i}.{Colors.RESET} {config['file']}")
        print(f"      Domain: {', '.join(config['domains'])}")
        print(f"      Root: {config['root']}")
    
    print(f"\n{Colors.BOLD}Pilihan:{Colors.RESET}")
    print("  1. Input domain lagi")
    print("  2. Hapus konfigurasi yang konflik (pilih nomor, ex: 1,2)")
    print("  3. Lanjutkan (overwrite domain di config yang sama)")
    print("  4. Batal")
    
    choice = input_with_default("\nPilih opsi (1/2/3/4)", "4").strip()
    
    if choice == "1":
        # Input domain lagi
        print(f"\n{Colors.BOLD}💡 Tips:{Colors.RESET} Bisa input lebih dari 1 domain, pisahkan dengan koma")
        print("   Contoh: domain.com, sub.domain.com, gaco.my.id")
        domains_input = input(f"\n{Colors.BOLD}Masukkan domain baru (ex: domain.com, sub.domain.com):{Colors.RESET} ").strip()
        
        if domains_input:
            from utils.domain_parser import parse_domains
            new_domains = parse_domains(domains_input)
            if new_domains:
                return ('retry', new_domains)
            else:
                print("⚠️  Tidak ada domain yang valid")
                return ('cancel', False)
        else:
            print("⚠️  Domain tidak diisi")
            return ('cancel', False)
    
    elif choice == "2":
        # Hapus config yang dipilih
        indices_input = input(f"\n{Colors.BOLD}Masukkan nomor config yang akan dihapus (ex: 1,2):{Colors.RESET} ").strip()
        
        if not indices_input:
            print("⚠️  Tidak ada config yang dipilih")
            return ('cancel', False)
        
        try:
            indices = [int(x.strip()) - 1 for x in indices_input.split(",")]
            deleted_count = 0
            
            for idx in indices:
                if 0 <= idx < len(configs):
                    config_file = configs[idx]['file']
                    print(f"\n🗑️  Menghapus: {config_file}...", end=" ", flush=True)
                    
                    if delete_nginx_config(config_file, sudo_password):
                        print("✅")
                        deleted_count += 1
                    else:
                        print("❌")
                else:
                    print(f"⚠️  Nomor {idx + 1} tidak valid")
            
            if deleted_count > 0:
                print(f"\n✅ {deleted_count} config berhasil dihapus")
                # Cek ulang domain conflicts setelah hapus
                from lib.nginx import check_domains_in_use, parse_domains
                # Ambil domain dari configs yang masih ada
                remaining_domains = []
                for idx, config in enumerate(configs):
                    if idx not in indices:
                        remaining_domains.extend(config['domains'])
                
                # Cek ulang dengan domain yang akan digunakan
                # Kita perlu tahu domain apa yang akan digunakan, tapi kita belum punya
                # Jadi return continue untuk cek ulang
                return ('continue', True)
            else:
                print("⚠️  Tidak ada config yang dihapus")
                return ('cancel', False)
        except ValueError:
            print("❌ Format input tidak valid. Gunakan format: 1,2")
            return ('cancel', False)
    
    elif choice == "3":
        # Lanjutkan dengan overwrite
        print(f"\n{Colors.BOLD}⚠️  Peringatan:{Colors.RESET} Domain akan di-overwrite di config yang sama.")
        confirm = input_with_default("   Lanjutkan? (y/n)", "n").strip().lower()
        if confirm == 'y' or confirm == '':
            return ('continue', True)
        else:
            return ('cancel', False)
    
    else:
        # Batal
        print("⚠️  Setup nginx dibatalkan")
        return ('cancel', False)

