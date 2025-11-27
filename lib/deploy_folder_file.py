"""
Deploy Folder/File Module - Functions untuk deploy folder/file saja
"""

import os
import sys
import time
import shutil

# Add parent directory to path untuk import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.ui import Colors, clear, print_header, print_list
from lib.history import input_with_history
from lib.file_operations import create_symlink, copy_item, rollback_operations, sync_build_assets
from lib.validation import check_duplicates, edit_list
from config.defaults import get_default_items_to_link, get_default_items_to_copy
from utils.helpers import input_with_default, validate_path


def deploy_folder_file_process(target_path: str, www_path: str):
    """Proses deploy folder/file (symlink & copy)
    
    Args:
        target_path: Path source (dev)
        www_path: Path destination (www)
    """
    # Setup items to link dan copy
    items_to_link = get_default_items_to_link()
    items_to_copy = get_default_items_to_copy()
    
    # Hapus duplikasi awal dari items_to_copy
    initial_duplicates = [item for item in items_to_copy if item in items_to_link]
    if initial_duplicates:
        for dup in initial_duplicates:
            items_to_copy.remove(dup)
    
    while True:
        clear()
        time.sleep(1)
        print_header("Konfirmasi Folder/File Deploy")
        print(f"\n📁 {Colors.BOLD}Path target:{Colors.RESET} {Colors.FOLDER}{target_path}{Colors.RESET}")
        print(f"📁 {Colors.BOLD}Path destination:{Colors.RESET} {Colors.FOLDER}{www_path}{Colors.RESET}")
        
        # Tampilkan kedua list sekaligus
        print_list(items_to_link, "Folder/file yang akan di-link", base_path=target_path)
        print_list(items_to_copy, "Folder/file yang akan di-copy", base_path=target_path)
        
        # Tampilkan warning jika ada duplikasi
        duplicates = check_duplicates(items_to_link, items_to_copy)
        if duplicates:
            print(f"\n{Colors.BOLD}⚠️  Warning:{Colors.RESET} Item berikut ada di kedua list:")
            for dup in duplicates:
                print(f"   • {Colors.FILE}{dup}{Colors.RESET}")
        
        print("\nPilihan:")
        print("  y - Lanjutkan")
        print("  n - Batal")
        print("  e - Edit folder/file")
        
        confirm = input_with_default("\nLanjut deploy? (y/n/e)", "y").strip().lower()
        
        if confirm == 'y' or confirm == '':
            # Validasi final sebelum break
            duplicates = check_duplicates(items_to_link, items_to_copy)
            if duplicates:
                print(f"\n{Colors.BOLD}❌ Error:{Colors.RESET} Masih ada duplikasi:")
                for dup in duplicates:
                    print(f"   • {Colors.FILE}{dup}{Colors.RESET}")
                print("\nSilakan edit list untuk menghapus duplikasi.")
                input("Tekan Enter untuk melanjutkan...")
                continue
            break
        elif confirm == 'n':
            print("❌ Deploy dibatalkan")
            return False
        elif confirm == 'e':
            # Menu edit sederhana
            clear()
            print_header("Menu Edit")
            print("\n1. Folder/file yang akan di-link")
            print("2. Folder/file yang akan di-copy")
            
            edit_choice = input_with_default("\nPilih menu (1/2)", "1").strip()
            
            if edit_choice == "1":
                edit_list(items_to_link, "link", base_path=target_path, other_list=items_to_copy)
            elif edit_choice == "2":
                edit_list(items_to_copy, "copy", base_path=target_path, other_list=items_to_link)
            else:
                print("❌ Pilihan tidak valid")
                input("Tekan Enter untuk melanjutkan...")
        else:
            print("❌ Pilihan tidak valid")
            input("Tekan Enter untuk melanjutkan...")
    
    # Proses deploy dengan error handling dan rollback
    print_header("Proses Deploy")
    
    # Track semua operasi yang sudah dilakukan untuk rollback
    created_items = []
    www_path_created = False
    
    try:
        # Buat directory www jika belum ada
        if not os.path.exists(www_path):
            os.makedirs(www_path, exist_ok=True)
            www_path_created = True
        
        success_count = 0
        fail_count = 0
        
        # 1. Buat symlink untuk items_to_link
        print("\n📌 Membuat symlink...")
        for i, item in enumerate(items_to_link, 1):
            source_item = os.path.join(target_path, item)
            dest_item = os.path.join(www_path, item)
            
            if not os.path.exists(source_item):
                print(f"  {i}. ⚠️  {item} tidak ditemukan di source, dilewati")
                continue
            
            print(f"  {i}. Membuat symlink: {item}...", end=" ", flush=True)
            try:
                success, is_user_cancel = create_symlink(source_item, dest_item)
                if success:
                    print("✅")
                    created_items.append(dest_item)
                    success_count += 1
                elif is_user_cancel:
                    print("⚠️  Dibatalkan oleh user")
                    fail_count += 1
                    continue_choice = input_with_default("  Lanjutkan deploy? (y/n)", "y").strip().lower()
                    if continue_choice != 'y' and continue_choice != '':
                        raise Exception("Deploy dibatalkan oleh user")
                else:
                    print("❌")
                    fail_count += 1
                    raise Exception(f"Gagal membuat symlink untuk: {item}")
            except (PermissionError, OSError) as e:
                print("❌")
                raise Exception(f"Error kritis saat membuat symlink {item}: {e}")
        
        # 2. Copy items_to_copy
        print("\n📋 Copy folder/file...")
        for i, item in enumerate(items_to_copy, 1):
            source_item = os.path.join(target_path, item)
            dest_item = os.path.join(www_path, item)
            
            if not os.path.exists(source_item):
                print(f"  {i}. ⚠️  {item} tidak ditemukan di source, dilewati")
                continue
            
            print(f"  {i}. Copy: {item}...", end=" ", flush=True)
            try:
                success, is_user_cancel = copy_item(source_item, dest_item)
                if success:
                    print("✅")
                    created_items.append(dest_item)
                    success_count += 1
                elif is_user_cancel:
                    print("⚠️  Dibatalkan oleh user")
                    fail_count += 1
                    continue_choice = input_with_default("  Lanjutkan deploy? (y/n)", "y").strip().lower()
                    if continue_choice != 'y' and continue_choice != '':
                        raise Exception("Deploy dibatalkan oleh user")
                else:
                    print("❌")
                    fail_count += 1
                    raise Exception(f"Gagal copy: {item}")
            except (PermissionError, OSError, shutil.Error) as e:
                print("❌")
                raise Exception(f"Error kritis saat copy {item}: {e}")
        
        # Sync build assets dari production ke source directory
        # Ini diperlukan karena symlink menyebabkan Laravel membaca dari source directory
        production_build = os.path.join(www_path, "public", "build")
        if os.path.exists(production_build):
            print("\n🔄 Sync build assets ke source directory...", end=" ", flush=True)
            print(f"\n   (Diperlukan karena symlink - Laravel membaca dari source directory)")
            if sync_build_assets(www_path, target_path):
                print("✅")
                print(f"   Manifest.json dan assets sudah di-sync ke: {target_path}/public/build")
            else:
                print("⚠️  Gagal sync (tidak kritis)")
                print(f"   ⚠️  Peringatan: Build assets mungkin tidak sinkron antara production dan source")
        else:
            print(f"\n💡 Info: Folder build tidak ditemukan di {production_build}")
            print(f"   Jika menggunakan Vite, jalankan 'npm run build' setelah deploy")
        
        # Summary
        print_header("Deploy Selesai")
        print(f"✅ Berhasil: {success_count}")
        print(f"❌ Gagal: {fail_count}")
        print(f"\n📁 Aplikasi tersedia di: {www_path}")
        
        # Catatan penting
        print("\n📝 Catatan penting:")
        print("  1. Pastikan file .env di production sudah dikonfigurasi dengan benar")
        print("     • APP_ENV=production untuk domain production")
        print("     • APP_URL=https://domain.com (gunakan HTTPS untuk production)")
        print("  2. Pastikan storage folder memiliki permissions yang benar (chmod -R 775 storage)")
        print("  3. Pastikan web server (nginx/apache) mengarah ke folder public")
        print("  4. Jalankan: php artisan config:cache dan php artisan route:cache untuk production")
        print("  5. ⚠️  PENTING: Setelah npm run build di production, build assets akan otomatis")
        print("     di-sync ke source directory pada deploy berikutnya")
        print("     Jika perlu sync manual: deploy script akan sync otomatis saat deploy")
        print("  6. Pastikan app.blade.php menggunakan asset() helper, bukan config('app.url')")
        print("     untuk menghindari CORS error saat akses dari domain berbeda")
        
        return True
    
    except KeyboardInterrupt:
        # User membatalkan dengan Ctrl+C, lakukan rollback
        print_header("❌ DEPLOY DIBATALKAN - ROLLBACK")
        print("\nMembatalkan semua operasi dan menghapus folder yang sudah dibuat...")
        
        rollback_operations(created_items, www_path, www_path_created)
        
        print("\n❌ Deploy dibatalkan oleh user. Semua perubahan sudah di-rollback.")
        return False
    except Exception as e:
        # Error terjadi, lakukan rollback
        print_header("❌ ERROR TERJADI - ROLLBACK")
        print(f"Error: {e}")
        print("\nMembatalkan semua operasi dan menghapus folder yang sudah dibuat...")
        
        rollback_operations(created_items, www_path, www_path_created)
        
        print("\n❌ Deploy dibatalkan. Semua perubahan sudah di-rollback.")
        return False

