"""
Validation Module - Functions untuk validasi dan edit list items
"""

import time
import sys
import os

# Add parent directory to path untuk import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.ui import Colors, clear, print_list
from utils.helpers import input_with_default


def check_duplicates(items_to_link: list, items_to_copy: list) -> list:
    """Cek duplikasi antara items_to_link dan items_to_copy
    
    Args:
        items_to_link: List items untuk di-link
        items_to_copy: List items untuk di-copy
    
    Returns:
        List items yang duplikat
    """
    duplicates = []
    for item in items_to_link:
        if item in items_to_copy:
            duplicates.append(item)
    return duplicates


def edit_list(items: list, item_type: str = "item", base_path: str = None, other_list: list = None) -> None:
    """Edit list items dengan menambah atau menghapus
    
    Args:
        items: List items yang akan diedit
        item_type: Tipe item (link/copy)
        base_path: Path dasar untuk validasi
        other_list: List lain untuk cek duplikasi
    """
    while True:
        clear()
        time.sleep(1)
        print_list(items, f"Folder/file yang akan di-{item_type}", base_path=base_path)
        
        # Tampilkan warning jika ada duplikasi
        if other_list:
            duplicates = [item for item in items if item in other_list]
            if duplicates:
                print(f"\n{Colors.BOLD}⚠️  Warning:{Colors.RESET} Item berikut juga ada di list lain:")
                for dup in duplicates:
                    print(f"   • {Colors.FILE}{dup}{Colors.RESET}")
        
        print("\nEdit:")
        print("  1. Tambahkan folder/file")
        print("  2. Hapus folder/file")
        print("  3. Selesai")
        
        choice = input_with_default("\nPilih opsi (1/2/3)", "3").strip()
        
        if choice == "1":
            new_item = input("Masukkan nama folder/file yang akan ditambah (ex: app, config, public, config/snap.php): ").strip()
            if not new_item:
                print("❌ Input tidak valid")
                input("Tekan Enter untuk melanjutkan...")
                continue
            
            if new_item in items:
                print(f"⚠️  {new_item} sudah ada dalam list")
                input("Tekan Enter untuk melanjutkan...")
                continue
            
            # Cek duplikasi dengan list lain
            if other_list and new_item in other_list:
                print(f"\n{Colors.BOLD}⚠️  Warning:{Colors.RESET} {new_item} sudah ada di list lain!")
                print(f"   Item ini akan dihapus dari list lain jika Anda menambahkannya di sini.")
                confirm = input_with_default("   Lanjutkan? (y/n)", "y").strip().lower()
                if confirm == 'y' or confirm == '':
                    # Hapus dari list lain
                    if new_item in other_list:
                        other_list.remove(new_item)
                        print(f"   ✅ {new_item} dihapus dari list lain")
                    items.append(new_item)
                    print(f"✅ {new_item} ditambahkan")
                else:
                    print("❌ Dibatalkan")
            else:
                items.append(new_item)
                print(f"✅ {new_item} ditambahkan")
            
            input("Tekan Enter untuk melanjutkan...")
        
        elif choice == "2":
            if not items:
                print("⚠️  List kosong, tidak ada yang bisa dihapus")
                continue
            
            indices = input("Masukkan nomor folder/file yang akan dihapus (ex: 1,7,6): ").strip()
            try:
                # Parse multiple indices
                indices_list = [int(x.strip()) - 1 for x in indices.split(",")]
                indices_list.sort(reverse=True)  # Sort descending untuk menghindari index shift
                
                removed = []
                for idx in indices_list:
                    if 0 <= idx < len(items):
                        removed.append(items.pop(idx))
                    else:
                        print(f"⚠️  Nomor {idx + 1} tidak valid")
                
                if removed:
                    print(f"✅ Dihapus: {', '.join(removed)}")
            except ValueError:
                print("❌ Format input tidak valid. Gunakan format: 1,7,6")
        
        elif choice == "3":
            break
        else:
            print("❌ Pilihan tidak valid")

