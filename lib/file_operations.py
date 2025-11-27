"""
File Operations Module - Functions untuk symlink, copy, dan rollback
"""

import os
import shutil
import sys
import subprocess

# Add parent directory to path untuk import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.helpers import input_with_default


def create_symlink(target_path: str, link_path: str) -> tuple:
    """Membuat symlink dari target ke link_path
    
    Args:
        target_path: Path target untuk symlink
        link_path: Path dimana symlink akan dibuat
    
    Returns:
        Tuple (success: bool, is_user_cancel: bool)
    """
    try:
        # Hapus jika sudah ada (symlink atau file)
        if os.path.exists(link_path) or os.path.islink(link_path):
            if os.path.islink(link_path):
                os.unlink(link_path)
            else:
                print(f"⚠️  File/folder sudah ada (bukan symlink): {link_path}")
                response = input_with_default("  Hapus dan ganti dengan symlink? (y/n)", "y").strip().lower()
                if response == 'y' or response == '':
                    if os.path.isdir(link_path):
                        shutil.rmtree(link_path)
                    else:
                        os.remove(link_path)
                else:
                    return (False, True)  # User cancel, bukan error
        
        # Buat parent directory jika belum ada
        os.makedirs(os.path.dirname(link_path), exist_ok=True)
        
        # Buat symlink
        os.symlink(target_path, link_path)
        return (True, False)
    
    except PermissionError as e:
        print(f"❌ Permission denied untuk: {link_path}")
        print("   Coba jalankan script dengan sudo atau pastikan permissions benar")
        raise
    except Exception as e:
        print(f"❌ Error membuat symlink: {e}")
        raise


def copy_tree_with_ignore(src: str, dst: str, ignore_errors: bool = True) -> tuple:
    """Copy directory tree dengan error handling yang lebih baik
    Skip file/folder yang tidak bisa diakses jika ignore_errors=True
    
    Args:
        src: Source directory
        dst: Destination directory
        ignore_errors: Skip error jika True
    
    Returns:
        Tuple (success: bool, errors: list)
    """
    errors = []
    copied_count = 0
    skipped_count = 0
    
    def copy_item_recursive(src_item, dst_item):
        """Recursive copy dengan error handling"""
        nonlocal copied_count, skipped_count
        
        try:
            if os.path.isdir(src_item):
                # Buat directory jika belum ada
                if not os.path.exists(dst_item):
                    try:
                        os.makedirs(dst_item, exist_ok=True)
                    except (PermissionError, OSError) as e:
                        errors.append((src_item, dst_item, str(e)))
                        skipped_count += 1
                        return
                
                # Copy isi directory
                try:
                    items = os.listdir(src_item)
                except (PermissionError, OSError) as e:
                    errors.append((src_item, dst_item, f"Cannot list directory: {e}"))
                    skipped_count += 1
                    return
                
                for item in items:
                    src_path = os.path.join(src_item, item)
                    dst_path = os.path.join(dst_item, item)
                    copy_item_recursive(src_path, dst_path)
            else:
                # Copy file
                try:
                    shutil.copy2(src_item, dst_item)
                    copied_count += 1
                except (PermissionError, OSError) as e:
                    if ignore_errors:
                        errors.append((src_item, dst_item, str(e)))
                        skipped_count += 1
                    else:
                        raise
        except Exception as e:
            if ignore_errors:
                errors.append((src_item, dst_item, str(e)))
                skipped_count += 1
            else:
                raise
    
    try:
        copy_item_recursive(src, dst)
        
        # Tampilkan summary jika ada error yang di-ignore
        if errors and ignore_errors:
            print(f"\n   ⚠️  {skipped_count} file/folder di-skip karena permission error")
            if len(errors) <= 5:
                for src_path, dst_path, error_msg in errors:
                    # Tampilkan path relatif jika mungkin
                    print(f"      • {os.path.basename(src_path)}: {error_msg}")
            else:
                for src_path, dst_path, error_msg in errors[:3]:
                    print(f"      • {os.path.basename(src_path)}: {error_msg}")
                print(f"      ... dan {len(errors) - 3} error lainnya")
        
        if copied_count > 0:
            print(f"   ✅ {copied_count} item berhasil di-copy")
        
        return len(errors) == 0 or (ignore_errors and copied_count > 0), errors
    except Exception as e:
        return False, [(src, dst, str(e))]


def copy_item(source_path: str, dest_path: str) -> tuple:
    """Copy folder/file dari source ke destination
    
    Args:
        source_path: Path source
        dest_path: Path destination
    
    Returns:
        Tuple (success: bool, is_user_cancel: bool)
    """
    try:
        # Hapus jika sudah ada
        if os.path.exists(dest_path) or os.path.islink(dest_path):
            response = input_with_default(f"⚠️  {dest_path} sudah ada. Timpa? (y/n)", "y").strip().lower()
            if response != 'y' and response != '':
                return (False, True)  # User cancel, bukan error
            
            # Cek apakah itu symlink terlebih dahulu
            if os.path.islink(dest_path):
                os.unlink(dest_path)
            elif os.path.isdir(dest_path):
                try:
                    shutil.rmtree(dest_path)
                except PermissionError:
                    print(f"   ⚠️  Tidak bisa menghapus folder karena permission, akan di-overwrite...")
                    # Hapus isi folder saja, bukan folder itu sendiri
                    for item in os.listdir(dest_path):
                        item_path = os.path.join(dest_path, item)
                        try:
                            if os.path.isdir(item_path):
                                shutil.rmtree(item_path)
                            else:
                                os.remove(item_path)
                        except (PermissionError, OSError):
                            pass
            else:
                os.remove(dest_path)
        
        # Buat parent directory jika belum ada
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        
        # Copy
        if os.path.isdir(source_path):
            success, errors = copy_tree_with_ignore(source_path, dest_path, ignore_errors=True)
            if not success and len(errors) > 0:
                all_failed = all(len(err) >= 2 and err[2] for err in errors)
                if all_failed:
                    error_msg = "; ".join([f"{err[0]}: {err[2]}" for err in errors[:3]])
                    raise Exception(f"Gagal copy folder: {error_msg}")
        else:
            shutil.copy2(source_path, dest_path)
        
        return (True, False)
    
    except PermissionError as e:
        print(f"❌ Permission denied untuk: {dest_path}")
        print("   Coba jalankan script dengan sudo atau pastikan permissions benar")
        raise
    except Exception as e:
        print(f"❌ Error copy: {e}")
        raise


def rollback_operations(created_items: list, www_path: str, www_path_created: bool = False) -> None:
    """Rollback semua operasi yang sudah dilakukan oleh script ini saja
    Hanya menghapus item yang dibuat oleh script, bukan yang sudah ada sebelumnya
    
    Args:
        created_items: List path items yang dibuat oleh script
        www_path: Path ke folder aplikasi
        www_path_created: Flag apakah www_path dibuat oleh script
    """
    print("\n🔄 Melakukan rollback...")
    print("   (Hanya menghapus item yang dibuat oleh script ini)")
    
    # Hapus semua symlink dan file yang sudah dibuat oleh script
    for item_path in reversed(created_items):
        try:
            if os.path.exists(item_path) or os.path.islink(item_path):
                if os.path.islink(item_path):
                    os.unlink(item_path)
                    print(f"  ✅ Symlink dihapus: {item_path}")
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
                    print(f"  ✅ Folder dihapus: {item_path}")
                else:
                    os.remove(item_path)
                    print(f"  ✅ File dihapus: {item_path}")
        except Exception as e:
            print(f"  ⚠️  Gagal menghapus {item_path}: {e}")
    
    # Hapus folder www_path HANYA jika folder tersebut dibuat oleh script
    if www_path_created:
        try:
            if os.path.exists(www_path):
                try:
                    created_items_set = set(created_items)
                    all_items = os.listdir(www_path)
                    
                    remaining_items = []
                    for item in all_items:
                        item_full_path = os.path.join(www_path, item)
                        if item_full_path not in created_items_set:
                            remaining_items.append(item)
                    
                    if not remaining_items:
                        try:
                            os.rmdir(www_path)
                            print(f"\n🗑️  Folder app dihapus (kosong): {www_path}")
                            print(f"  ✅ Folder app berhasil dihapus: {www_path}")
                        except OSError:
                            print(f"\n⚠️  Folder app tidak bisa dihapus (mungkin tidak kosong): {www_path}")
                    else:
                        print(f"\n⚠️  Folder app masih berisi item yang tidak dibuat script, tidak dihapus: {www_path}")
                        print(f"   Item yang tersisa: {', '.join(remaining_items)}")
                except OSError as e:
                    try:
                        os.rmdir(www_path)
                        print(f"\n🗑️  Folder app dihapus: {www_path}")
                        print(f"  ✅ Folder app berhasil dihapus: {www_path}")
                    except OSError:
                        print(f"\n⚠️  Folder app tidak kosong atau tidak bisa dihapus: {www_path}")
                        print(f"   Error: {e}")
        except Exception as e:
            print(f"\n⚠️  Gagal menghapus folder app {www_path}: {e}")
    else:
        print(f"\n⚠️  Folder app tidak dibuat oleh script, tidak dihapus: {www_path}")
        print("   (Folder sudah ada sebelumnya)")
    
    print("\n✅ Rollback selesai")


def sync_build_assets(www_path: str, target_path: str) -> bool:
    """Sync build assets (manifest.json dan assets folder) dari production ke source directory
    
    Ini diperlukan karena symlink menyebabkan Laravel membaca dari source directory,
    jadi manifest.json dan assets harus di-sync ke source juga.
    
    Args:
        www_path: Path production (www)
        target_path: Path source (dev)
    
    Returns:
        True jika berhasil, False jika gagal
    """
    try:
        production_build = os.path.join(www_path, "public", "build")
        source_build = os.path.join(target_path, "public", "build")
        
        # Cek apakah production build ada
        if not os.path.exists(production_build):
            return False
        
        # Cek apakah manifest.json ada
        production_manifest = os.path.join(production_build, "manifest.json")
        if not os.path.exists(production_manifest):
            return False
        
        # Buat directory source build jika belum ada
        if not os.path.exists(source_build):
            os.makedirs(source_build, exist_ok=True)
        
        # Buat directory assets jika belum ada
        source_assets = os.path.join(source_build, "assets")
        if not os.path.exists(source_assets):
            os.makedirs(source_assets, exist_ok=True)
        
        # Copy manifest.json
        source_manifest = os.path.join(source_build, "manifest.json")
        shutil.copy2(production_manifest, source_manifest)
        
        # Sync assets folder menggunakan rsync jika tersedia, atau shutil
        production_assets = os.path.join(production_build, "assets")
        if os.path.exists(production_assets):
            # Coba gunakan rsync untuk efisiensi
            try:
                result = subprocess.run(
                    ["rsync", "-av", "--delete", 
                     f"{production_assets}/", 
                     f"{source_assets}/"],
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                if result.returncode == 0:
                    return True
            except (subprocess.TimeoutExpired, FileNotFoundError):
                # rsync tidak tersedia atau timeout, gunakan shutil
                pass
            
            # Fallback ke shutil.copytree dengan replace
            if os.path.exists(source_assets):
                # Hapus file lama yang tidak ada di production
                for item in os.listdir(source_assets):
                    source_item = os.path.join(source_assets, item)
                    prod_item = os.path.join(production_assets, item)
                    if not os.path.exists(prod_item):
                        if os.path.isdir(source_item):
                            shutil.rmtree(source_item)
                        else:
                            os.remove(source_item)
                
                # Copy file baru atau yang berubah
                for item in os.listdir(production_assets):
                    source_item = os.path.join(source_assets, item)
                    prod_item = os.path.join(production_assets, item)
                    
                    if os.path.isdir(prod_item):
                        if os.path.exists(source_item):
                            shutil.rmtree(source_item)
                        shutil.copytree(prod_item, source_item)
                    else:
                        shutil.copy2(prod_item, source_item)
        
        return True
    except Exception as e:
        print(f"⚠️  Error sync build assets: {e}")
        return False

