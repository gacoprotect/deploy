"""
Nginx Module - Functions untuk konfigurasi dan manajemen Nginx
"""

import os
import re
import tempfile
import subprocess
import getpass
import sys

# Add parent directory to path untuk import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.ui import Colors, print_header
from utils.helpers import input_with_default
from utils.domain_parser import parse_domains


def run_sudo_command(command, password=None):
    """Jalankan command dengan sudo, minta password jika diperlukan
    
    Args:
        command: Command string atau list
        password: Password sudo (optional)
    
    Returns:
        CompletedProcess result atau None jika perlu password
    """
    try:
        # Parse command menjadi list
        if isinstance(command, str):
            use_shell = '|' in command or '>' in command or '<' in command or '&&' in command or '||' in command
            if use_shell:
                cmd_list = ['sudo', '-S', 'sh', '-c', command] if password else ['sudo', 'sh', '-c', command]
            else:
                cmd_list = ['sudo', '-S'] + command.split() if password else ['sudo'] + command.split()
        else:
            cmd_list = command
        
        if password:
            sudo_process = subprocess.Popen(
                cmd_list,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            stdout, stderr = sudo_process.communicate(input=password + '\n', timeout=30)
            
            result = subprocess.CompletedProcess(
                args=cmd_list,
                returncode=sudo_process.returncode,
                stdout=stdout,
                stderr=stderr
            )
        else:
            result = subprocess.run(
                cmd_list,
                capture_output=True,
                text=True,
                timeout=30
            )
        
        if result.returncode != 0:
            if not password and ("password" in result.stderr.lower() or "sudo" in result.stderr.lower()):
                return None
            return result
        
        return result
    except subprocess.TimeoutExpired:
        raise Exception("Command timeout")
    except Exception as e:
        raise Exception(f"Error menjalankan command: {e}")


def create_nginx_config(domain, www_path: str, php_version: str = "8.3") -> str:
    """Buat nginx config untuk domain
    
    Args:
        domain: Domain string atau list of domains
        www_path: Path ke aplikasi
        php_version: PHP version (default: 8.3)
    
    Returns:
        Nginx config content sebagai string
    """
    public_path = os.path.join(www_path, "public")
    
    # Format server_name
    if isinstance(domain, list):
        server_name = " ".join(domain)
        primary_domain = domain[0]
    else:
        server_name = domain
        primary_domain = domain
    
    # Template nginx config
    config = f"""server {{
    listen 80;
    server_name {server_name};
    
    root {public_path};
    index index.php index.html;
    
    client_max_body_size 100M;
    
    add_header X-Frame-Options "SAMEORIGIN";
    add_header X-XSS-Protection "1; mode=block";
    add_header X-Content-Type-Options "nosniff";
    
    charset utf-8;
    
    location / {{
        try_files $uri $uri/ /index.php?$query_string;
    }}
    
    location ~ \.php$ {{
        include snippets/fastcgi-php.conf;
        fastcgi_pass unix:/run/php/php{php_version}-fpm.sock;
        fastcgi_param SCRIPT_FILENAME $document_root$fastcgi_script_name;
        # Set APP_ENV berdasarkan domain (production jika mengandung .gaco.my.id atau .com)
        fastcgi_param APP_ENV {"production" if (".gaco.my.id" in primary_domain or ".com" in primary_domain or not primary_domain.endswith(".gaco")) else "local"};
        # Set headers untuk HTTPS detection
        fastcgi_param HTTPS on;
        fastcgi_param HTTP_X_FORWARDED_PROTO https;
        include fastcgi_params;
    }}
    
    location ~ /\.ht {{
        deny all;
    }}
    
    access_log /var/log/nginx/{primary_domain}-access.log;
    error_log  /var/log/nginx/{primary_domain}-error.log;
}}
"""
    
    return config


def parse_nginx_config(config_content: str) -> dict:
    """Parse nginx config untuk extract informasi penting
    
    Args:
        config_content: Content nginx config file
    
    Returns:
        Dictionary dengan info: server_name, root, php_version, listen
    """
    info = {
        'server_name': [],
        'root': '',
        'php_version': '',
        'listen': '80'
    }
    
    lines = config_content.split('\n')
    for line in lines:
        line = line.strip()
        if line.startswith('server_name'):
            names = line.replace('server_name', '').replace(';', '').strip()
            info['server_name'] = [n.strip() for n in names.split() if n.strip()]
        elif line.startswith('root'):
            info['root'] = line.replace('root', '').replace(';', '').strip()
        elif 'fastcgi_pass' in line and 'php' in line:
            match = re.search(r'php(\d+\.\d+)-fpm', line)
            if match:
                info['php_version'] = match.group(1)
        elif line.startswith('listen'):
            info['listen'] = line.replace('listen', '').replace(';', '').strip()
    
    return info


def find_nginx_config_for_domain(domain: str, sudo_password: str = None) -> tuple:
    """Cari config nginx yang menggunakan domain tertentu
    
    Args:
        domain: Domain yang dicari
        sudo_password: Password sudo (optional)
    
    Returns:
        Tuple (config_file_path, config_content) atau None
    """
    try:
        list_cmd = "ls /etc/nginx/sites-available/"
        result = run_sudo_command(list_cmd, sudo_password)
        
        if result is None or result.returncode != 0:
            return None
        
        config_files = result.stdout.strip().split('\n')
        
        for config_file in config_files:
            if not config_file.strip():
                continue
            
            full_path = f"/etc/nginx/sites-available/{config_file}"
            read_cmd = f"cat {full_path}"
            read_result = run_sudo_command(read_cmd, sudo_password)
            
            if read_result and read_result.returncode == 0:
                config_content = read_result.stdout
                if "server_name" in config_content and domain in config_content:
                    return full_path, config_content
        
        return None
    except Exception:
        return None


def check_domains_in_use(domains, sudo_password: str = None) -> dict:
    """Cek apakah domain sudah dipakai di konfigurasi nginx lain
    
    Args:
        domains: Domain string atau list of domains
        sudo_password: Password sudo (optional)
    
    Returns:
        Dictionary dengan domain sebagai key dan list configs sebagai value
    """
    domains_in_use = {}
    
    try:
        list_cmd = "ls /etc/nginx/sites-available/"
        result = run_sudo_command(list_cmd, sudo_password)
        
        if result is None or result.returncode != 0:
            return domains_in_use
        
        config_files = result.stdout.strip().split('\n')
        
        # Parse domains yang akan digunakan
        if isinstance(domains, str):
            domains_to_check = [d.strip() for d in domains.split(",")]
        else:
            domains_to_check = domains if isinstance(domains, list) else [domains]
        
        # Cek setiap config file
        for config_file in config_files:
            if not config_file.strip():
                continue
            
            full_path = f"/etc/nginx/sites-available/{config_file}"
            read_cmd = f"cat {full_path}"
            read_result = run_sudo_command(read_cmd, sudo_password)
            
            if read_result and read_result.returncode == 0:
                config_info = parse_nginx_config(read_result.stdout)
                
                for domain in domains_to_check:
                    if domain in config_info.get('server_name', []):
                        if domain not in domains_in_use:
                            domains_in_use[domain] = []
                        domains_in_use[domain].append({
                            'config_file': full_path,
                            'server_names': config_info.get('server_name', []),
                            'root': config_info.get('root', '')
                        })
        
        return domains_in_use
    except Exception:
        return domains_in_use


def read_nginx_config(config_file: str, sudo_password: str = None) -> str:
    """Baca isi nginx config file
    
    Args:
        config_file: Path ke config file
        sudo_password: Password sudo (optional)
    
    Returns:
        Config content atau None
    """
    try:
        read_cmd = f"cat {config_file}"
        result = run_sudo_command(read_cmd, sudo_password)
        
        if result and result.returncode == 0:
            return result.stdout
        return None
    except Exception:
        return None


def setup_nginx_site(domain, www_path: str, php_version: str = "8.3", sudo_password: str = None) -> bool:
    """Setup nginx site: buat config dan link ke sites-enabled
    
    Args:
        domain: Domain string atau list
        www_path: Path ke aplikasi
        php_version: PHP version
        sudo_password: Password sudo (optional)
    
    Returns:
        True jika berhasil, False jika gagal, None jika perlu password
    """
    try:
        # Parse domain dengan parser yang lebih robust
        if isinstance(domain, str):
            domains = parse_domains(domain)
        else:
            domains = domain if isinstance(domain, list) else [domain]
        
        if not domains:
            raise Exception("Tidak ada domain yang valid")
        
        # Gunakan domain pertama sebagai nama file (bersihkan karakter khusus)
        primary_domain = domains[0]
        # Replace dot dengan dash dan hapus karakter tidak valid untuk filename
        site_name = re.sub(r'[^a-zA-Z0-9\-_]', '-', primary_domain.replace(".", "-"))
        # Hapus multiple dashes
        site_name = re.sub(r'-+', '-', site_name).strip('-')
        config_file = f"/etc/nginx/sites-available/{site_name}"
        enabled_link = f"/etc/nginx/sites-enabled/{site_name}"
        
        # Buat config
        config_content = create_nginx_config(domains, www_path, php_version)
        
        # Tulis config ke temporary file
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.conf') as tmp_file:
            tmp_file.write(config_content)
            tmp_file_path = tmp_file.name
        
        # Copy ke sites-available dengan sudo
        copy_cmd = f"cp {tmp_file_path} {config_file}"
        result = run_sudo_command(copy_cmd, sudo_password)
        
        if result is None:
            os.unlink(tmp_file_path)
            return None
        
        if result.returncode != 0:
            os.unlink(tmp_file_path)
            raise Exception(f"Gagal membuat config: {result.stderr}")
        
        # Hapus temporary file
        os.unlink(tmp_file_path)
        
        # Hapus semua broken symlinks sebelum membuat symlink baru
        cleanup_cmd = "find /etc/nginx/sites-enabled/ -type l ! -exec test -e {} \\; -delete 2>/dev/null || true"
        run_sudo_command(cleanup_cmd, sudo_password)
        
        # Link ke sites-enabled
        link_cmd = f"ln -sf {config_file} {enabled_link}"
        result = run_sudo_command(link_cmd, sudo_password)
        
        if result is None:
            return None
        
        if result.returncode != 0:
            raise Exception(f"Gagal membuat link: {result.stderr}")
        
        # Test nginx config
        test_cmd = "nginx -t"
        result = run_sudo_command(test_cmd, sudo_password)
        
        if result is None:
            return None
        
        if result.returncode != 0:
            print(f"\n⚠️  Nginx config test gagal:")
            print(result.stderr)
            return False
        
        return True
        
    except Exception as e:
        raise Exception(f"Error setup nginx: {e}")


def edit_nginx_config(config_file: str, www_path: str, domains, php_version: str, sudo_password: str = None) -> bool:
    """Edit nginx config file dan pastikan symlink di sites-enabled ada
    
    Args:
        config_file: Path ke config file
        www_path: Path ke aplikasi
        domains: Domain string atau list
        php_version: PHP version
        sudo_password: Password sudo (optional)
    
    Returns:
        True jika berhasil, None jika perlu password
    """
    try:
        # Buat config baru
        config_content = create_nginx_config(domains, www_path, php_version)
        
        # Tulis ke temporary file
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.conf') as tmp_file:
            tmp_file.write(config_content)
            tmp_file_path = tmp_file.name
        
        # Copy ke config file dengan sudo
        copy_cmd = f"cp {tmp_file_path} {config_file}"
        result = run_sudo_command(copy_cmd, sudo_password)
        
        if result is None:
            os.unlink(tmp_file_path)
            return None
        
        if result.returncode != 0:
            os.unlink(tmp_file_path)
            raise Exception(f"Gagal update config: {result.stderr}")
        
        # Hapus temporary file
        os.unlink(tmp_file_path)
        
        # Pastikan symlink di sites-enabled ada
        site_name = os.path.basename(config_file)
        enabled_link = f"/etc/nginx/sites-enabled/{site_name}"
        
        # Buat symlink jika belum ada
        link_cmd = f"ln -sf {config_file} {enabled_link}"
        result = run_sudo_command(link_cmd, sudo_password)
        
        if result is None:
            return None
        
        if result.returncode != 0:
            raise Exception(f"Gagal membuat symlink: {result.stderr}")
        
        return True
    except Exception as e:
        raise Exception(f"Error edit config: {e}")


def check_and_setup_nginx(www_path: str, domains, php_version: str = "8.3") -> bool:
    """Cek folder dan setup nginx dengan validasi config yang sudah ada
    
    Args:
        www_path: Path ke aplikasi
        domains: Domain string atau list
        php_version: PHP version
    
    Returns:
        True jika berhasil, False jika gagal
    """
    # Parse domains dengan parser yang lebih robust
    if isinstance(domains, str):
        domains_list = parse_domains(domains)
    else:
        domains_list = domains if isinstance(domains, list) else [domains]
    
    if not domains_list:
        print("❌ Tidak ada domain yang valid")
        return False
    
    # Cek apakah perlu sudo
    sudo_password = None
    try:
        test_result = run_sudo_command("echo test", None)
        if test_result is None:
            print(f"\n🔐 {Colors.BOLD}Diperlukan password sudo:{Colors.RESET}")
            sudo_password = getpass.getpass("Masukkan password sudo: ")
            test_result = run_sudo_command("echo test", sudo_password)
            if test_result is None or test_result.returncode != 0:
                print("❌ Password salah atau sudo tidak tersedia")
                return False
    except Exception as e:
        print(f"⚠️  Error cek sudo: {e}")
        return False
    
    # Cek apakah domain sudah dipakai (loop sampai tidak ada konflik atau user cancel)
    max_retries = 5
    retry_count = 0
    
    while retry_count < max_retries:
        domains_in_use = check_domains_in_use(domains_list, sudo_password)
        
        if not domains_in_use:
            # Tidak ada konflik, lanjutkan
            break
        
        # Ada konflik, handle dengan opsi
        try:
            from lib.nginx_cleanup import handle_domain_conflicts
            action, result = handle_domain_conflicts(domains_in_use, sudo_password)
        except ImportError:
            # Fallback ke behavior lama jika module tidak ada
            print(f"\n⚠️  {Colors.BOLD}Domain sudah dipakai di konfigurasi lain:{Colors.RESET}")
            for domain, configs in domains_in_use.items():
                print(f"\n   Domain: {Colors.FILE}{domain}{Colors.RESET}")
                for config in configs:
                    print(f"      • Config: {config['config_file']}")
                    print(f"        Server names: {', '.join(config['server_names'])}")
                    print(f"        Root: {config['root']}")
            
            print(f"\n{Colors.BOLD}⚠️  Peringatan:{Colors.RESET} Domain yang sudah dipakai akan menyebabkan konflik.")
            continue_choice = input_with_default("   Lanjutkan? Domain akan di-overwrite di config yang sama (y/n)", "n").strip().lower()
            if continue_choice != 'y' and continue_choice != '':
                print("⚠️  Setup nginx dibatalkan")
                return False
            action, result = ('continue', True)
        
        if action == 'retry':
            # User ingin input domain lagi
            domains_list = result
            retry_count += 1
            continue
        elif action == 'continue':
            # User ingin lanjutkan (overwrite atau sudah hapus config)
            if result:
                # Cek ulang setelah hapus config
                domains_in_use = check_domains_in_use(domains_list, sudo_password)
                if not domains_in_use:
                    # Tidak ada konflik lagi setelah hapus, lanjutkan ke setup
                    break
                # Masih ada konflik, tapi user sudah confirm untuk overwrite, lanjutkan juga
                break
            else:
                return False
        else:
            # Cancel
            return False
    
    if retry_count >= max_retries:
        print("⚠️  Terlalu banyak percobaan, setup nginx dibatalkan")
        return False
    
    # Cek apakah config sudah ada
    primary_domain = domains_list[0]
    existing_config = find_nginx_config_for_domain(primary_domain, sudo_password)
    
    # Jika config ditemukan, pastikan file benar-benar ada
    if existing_config:
        config_file, config_content = existing_config
        # Verifikasi file benar-benar ada
        check_cmd = f"test -f {config_file}"
        check_result = run_sudo_command(check_cmd, sudo_password)
        if check_result and check_result.returncode != 0:
            # File tidak ada, anggap config belum ada
            existing_config = None
    
    if existing_config:
        config_file, config_content = existing_config
        print(f"\n📋 {Colors.BOLD}Config nginx sudah ada:{Colors.RESET} {config_file}")
        
        # Cek apakah config sudah di-link ke sites-enabled
        site_name = os.path.basename(config_file)
        enabled_link = f"/etc/nginx/sites-enabled/{site_name}"
        is_enabled = os.path.exists(enabled_link) or os.path.islink(enabled_link)
        
        if not is_enabled:
            print(f"\n⚠️  {Colors.BOLD}Config belum diaktifkan (tidak ada symlink di sites-enabled){Colors.RESET}")
            print(f"   Symlink yang diperlukan: {enabled_link}")
            enable_choice = input_with_default("   Aktifkan config ini sekarang? (y/n)", "y").strip().lower()
            
            if enable_choice == 'y' or enable_choice == '':
                print(f"\n🔗 Mengaktifkan config...", end=" ")
                try:
                    result = enable_nginx_site(config_file, sudo_password)
                    
                    if result is None:
                        print("\n🔐 Password diperlukan lagi...")
                        sudo_password = getpass.getpass("Masukkan password sudo: ")
                        result = enable_nginx_site(config_file, sudo_password)
                    
                    if result:
                        print("✅")
                        print(f"   Config berhasil diaktifkan: {enabled_link}")
                        
                        # Reload nginx
                        print(f"\n🔄 Reloading nginx...", end=" ")
                        reload_result = run_sudo_command("systemctl reload nginx", sudo_password)
                        
                        if reload_result is None:
                            print("\n🔐 Password diperlukan untuk reload...")
                            sudo_password = getpass.getpass("Masukkan password sudo: ")
                            reload_result = run_sudo_command("systemctl reload nginx", sudo_password)
                        
                        if reload_result and reload_result.returncode == 0:
                            print("✅")
                            print(f"\n🎉 Nginx berhasil di-reload! Config sudah aktif.")
                            return True
                        else:
                            print("❌")
                            if reload_result:
                                print(f"   Error: {reload_result.stderr}")
                            print(f"\n⚠️  Silakan reload manual: sudo systemctl reload nginx")
                            return True  # Config sudah diaktifkan, meskipun reload gagal
                    else:
                        print("❌")
                        return False
                except Exception as e:
                    print(f"❌ Error: {e}")
                    return False
            else:
                print("⚠️  Config tidak diaktifkan. Setup nginx dibatalkan.")
                return False
        
        # Parse config
        config_info = parse_nginx_config(config_content)
        
        # Tampilkan detail config
        print(f"\n📝 {Colors.BOLD}Detail konfigurasi saat ini:{Colors.RESET}")
        print(f"   Domain: {', '.join(config_info['server_name']) if config_info['server_name'] else 'Tidak ditemukan'}")
        print(f"   Root: {config_info['root']}")
        print(f"   PHP version: {config_info['php_version'] if config_info['php_version'] else 'Tidak ditemukan'}")
        print(f"   Listen: {config_info['listen']}")
        if is_enabled:
            print(f"   Status: ✅ Aktif (symlink: {enabled_link})")
        
        # Tampilkan config lengkap
        print(f"\n📄 {Colors.BOLD}Isi konfigurasi:{Colors.RESET}")
        print("=" * 60)
        print(config_content)
        print("=" * 60)
        
        # Tanya apakah perlu edit
        print(f"\n✏️  {Colors.BOLD}Edit konfigurasi?{Colors.RESET}")
        edit_choice = input_with_default("   Update config dengan domain/root/PHP version baru? (y/n)", "n").strip().lower()
        
        if edit_choice == 'y' or edit_choice == '':
            print(f"\n🔄 Mengupdate konfigurasi...", end=" ")
            try:
                result = edit_nginx_config(config_file, www_path, domains_list, php_version, sudo_password)
                
                if result is None:
                    print("\n🔐 Password diperlukan lagi...")
                    sudo_password = getpass.getpass("Masukkan password sudo: ")
                    result = edit_nginx_config(config_file, www_path, domains_list, php_version, sudo_password)
                
                if result:
                    print("✅")
                else:
                    print("❌")
                    return False
            except Exception as e:
                print(f"❌ Error: {e}")
                return False
            
            # Test nginx config
            print(f"\n🔍 Testing nginx configuration...", end=" ")
            test_result = run_sudo_command("nginx -t", sudo_password)
            
            if test_result is None:
                print("\n🔐 Password diperlukan untuk test...")
                sudo_password = getpass.getpass("Masukkan password sudo: ")
                test_result = run_sudo_command("nginx -t", sudo_password)
            
            if test_result and test_result.returncode == 0:
                print("✅")
                print(f"   {test_result.stdout.strip()}")
                
                # Reload nginx
                print(f"\n🔄 Reloading nginx...", end=" ")
                reload_result = run_sudo_command("systemctl reload nginx", sudo_password)
                
                if reload_result is None:
                    print("\n🔐 Password diperlukan untuk reload...")
                    sudo_password = getpass.getpass("Masukkan password sudo: ")
                    reload_result = run_sudo_command("systemctl reload nginx", sudo_password)
                
                if reload_result and reload_result.returncode == 0:
                    print("✅")
                    print(f"\n🎉 Nginx berhasil di-update dan di-reload!")
                    return True
                else:
                    print("❌")
                    if reload_result:
                        print(f"   Error: {reload_result.stderr}")
                    return False
            else:
                print("❌")
                if test_result:
                    print(f"\n❌ {Colors.BOLD}Nginx config test gagal:{Colors.RESET}")
                    print(f"   {test_result.stderr}")
                    print(f"\n⚠️  {Colors.BOLD}Yang perlu disesuaikan:{Colors.RESET}")
                    error_lines = test_result.stderr.split('\n')
                    for line in error_lines:
                        if 'error' in line.lower() or 'failed' in line.lower():
                            print(f"   • {line.strip()}")
                return False
        else:
            print("⚠️  Konfigurasi tidak diubah.")
            return False
    else:
        # Config belum ada, buat baru
        return setup_nginx_sites(domains_list, www_path, php_version)


def setup_nginx_sites(domains, www_path: str, php_version: str = "8.3") -> bool:
    """Setup nginx sites dengan input password jika diperlukan
    
    Args:
        domains: Domain string atau list
        www_path: Path ke aplikasi
        php_version: PHP version
    
    Returns:
        True jika berhasil, False jika gagal
    """
    print_header("Setup Nginx Configuration")
    
    # Parse domains dengan parser yang lebih robust
    if isinstance(domains, str):
        domain_list = parse_domains(domains)
    else:
        domain_list = domains if isinstance(domains, list) else [domains]
    
    if not domain_list:
        print("❌ Tidak ada domain yang valid")
        return False
    
    print(f"\n📋 Domain yang akan dikonfigurasi:")
    for i, domain in enumerate(domain_list, 1):
        print(f"   {i}. {domain}")
    
    print(f"\n📁 Path aplikasi: {www_path}")
    print(f"🐘 PHP version: {php_version}")
    
    # Cek apakah perlu sudo
    sudo_password = None
    try:
        test_result = run_sudo_command("echo test", None)
        if test_result is None:
            print(f"\n🔐 {Colors.BOLD}Diperlukan password sudo:{Colors.RESET}")
            sudo_password = getpass.getpass("Masukkan password sudo: ")
            
            test_result = run_sudo_command("echo test", sudo_password)
            if test_result is None or test_result.returncode != 0:
                print("❌ Password salah atau sudo tidak tersedia")
                return False
    except Exception as e:
        print(f"⚠️  Error cek sudo: {e}")
        return False
    
    # Setup nginx untuk semua domain dalam satu config file
    print(f"\n📝 Membuat config untuk semua domain...", end=" ", flush=True)
    try:
        result = setup_nginx_site(domain_list, www_path, php_version, sudo_password)
        
        if result is None:
            print("\n🔐 Password diperlukan lagi...")
            sudo_password = getpass.getpass("Masukkan password sudo: ")
            result = setup_nginx_site(domain_list, www_path, php_version, sudo_password)
        
        if result:
            # Tampilkan nama file dan path yang dibuat
            primary_domain = domain_list[0] if domain_list else ""
            site_name = re.sub(r'[^a-zA-Z0-9\-_]', '-', primary_domain.replace(".", "-"))
            site_name = re.sub(r'-+', '-', site_name).strip('-')
            config_file = f"/etc/nginx/sites-available/{site_name}"
            enabled_link = f"/etc/nginx/sites-enabled/{site_name}"
            print(f"✅")
            print(f"   📄 Config file: {config_file}")
            print(f"   🔗 Symlink: {enabled_link}")
            success_count = 1
        else:
            print("❌")
            success_count = 0
    except Exception as e:
        print(f"❌")
        print(f"   Error: {e}")
        success_count = 0
    
    if success_count == 1:
        print(f"\n✅ Semua nginx config berhasil dibuat!")
        
        # Test nginx config final
        print(f"\n🔍 Testing nginx configuration...", end=" ")
        test_result = run_sudo_command("nginx -t", sudo_password)
        
        if test_result is None:
            print("\n🔐 Password diperlukan untuk test nginx...")
            sudo_password = getpass.getpass("Masukkan password sudo: ")
            test_result = run_sudo_command("nginx -t", sudo_password)
        
        if test_result and test_result.returncode == 0:
            print("✅")
            
            # Reload nginx
            print(f"🔄 Reloading nginx...", end=" ")
            reload_result = run_sudo_command("systemctl reload nginx", sudo_password)
            
            if reload_result is None:
                print("\n🔐 Password diperlukan untuk reload nginx...")
                sudo_password = getpass.getpass("Masukkan password sudo: ")
                reload_result = run_sudo_command("systemctl reload nginx", sudo_password)
            
            if reload_result and reload_result.returncode == 0:
                print("✅")
                print(f"\n🎉 Nginx berhasil di-reload! Site sudah aktif.")
            else:
                print("❌")
                if reload_result:
                    print(f"   Error: {reload_result.stderr}")
                print(f"\n⚠️  Silakan reload manual: sudo systemctl reload nginx")
        else:
            print("❌")
            if test_result:
                print(f"   Error: {test_result.stderr}")
            print(f"\n⚠️  Nginx config test gagal. Silakan periksa config manual.")
            return False
        
        return True
    else:
        print(f"\n⚠️  Config gagal dibuat")
        print(f"   Silakan perbaiki error dan reload nginx manual: sudo systemctl reload nginx")
        return False


def enable_nginx_site(config_file: str, sudo_password: str = None) -> bool:
    """Aktifkan nginx site dengan membuat symlink di sites-enabled
    
    Args:
        config_file: Path ke config file di sites-available
        sudo_password: Password sudo (optional)
    
    Returns:
        True jika berhasil, False jika gagal, None jika perlu password
    """
    try:
        if not os.path.exists(config_file):
            raise Exception(f"Config file tidak ditemukan: {config_file}")
        
        site_name = os.path.basename(config_file)
        enabled_link = f"/etc/nginx/sites-enabled/{site_name}"
        
        # Buat symlink
        link_cmd = f"ln -sf {config_file} {enabled_link}"
        result = run_sudo_command(link_cmd, sudo_password)
        
        if result is None:
            return None
        
        if result.returncode != 0:
            raise Exception(f"Gagal membuat symlink: {result.stderr}")
        
        # Test nginx config
        test_cmd = "nginx -t"
        result = run_sudo_command(test_cmd, sudo_password)
        
        if result is None:
            return None
        
        if result.returncode != 0:
            print(f"\n⚠️  Nginx config test gagal:")
            print(result.stderr)
            return False
        
        return True
    except Exception as e:
        raise Exception(f"Error enable nginx site: {e}")

