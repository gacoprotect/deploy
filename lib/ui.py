"""
UI Module - Functions untuk user interface, colors, dan formatting
"""

import os
import time


# ANSI color codes
class Colors:
    """ANSI color codes untuk terminal output"""
    RESET = '\033[0m'
    BOLD = '\033[1m'
    FOLDER = '\033[94m'  # Blue
    FILE = '\033[92m'    # Green
    NUMBER = '\033[93m'  # Yellow
    HEADER = '\033[96m'  # Cyan


def clear():
    """Clear terminal screen"""
    os.system('clear' if os.name != 'nt' else 'cls')


def print_header(text: str) -> None:
    """Print header dengan format yang rapi
    
    Args:
        text: Text untuk header
    """
    print("\n" + "=" * 60)
    print(f"{Colors.HEADER}  {text}{Colors.RESET}")
    print("=" * 60)


def is_folder(item: str, base_path: str = None) -> bool:
    """Cek apakah item adalah folder
    
    Args:
        item: Nama item yang akan dicek
        base_path: Path dasar untuk validasi (optional)
    
    Returns:
        True jika folder, False jika file
    """
    if base_path:
        full_path = os.path.join(base_path, item)
        if os.path.exists(full_path):
            return os.path.isdir(full_path)
    
    # Heuristic berdasarkan nama
    if '/' in item:
        if item.endswith('/'):
            return True
        last_part = item.split('/')[-1]
        if '.' not in last_part:
            return True
    
    if '.' not in item:
        return True
    
    if item.startswith('.'):
        if len(item.split('.')) == 2:
            return False
    
    return False


def print_list(items: list, title: str = "Daftar", base_path: str = None, justify: bool = True) -> None:
    """Print list dengan numbering, warna, dan justify
    
    Args:
        items: List items yang akan ditampilkan
        title: Judul list
        base_path: Path dasar untuk validasi folder/file
        justify: Gunakan justify format (rata kiri-kanan)
    """
    print(f"\n{Colors.BOLD}{title}:{Colors.RESET}")
    
    if not items:
        print("  (kosong)")
        return
    
    if justify:
        max_num_width = len(str(len(items)))
        total_width = 70
        
        for i, item in enumerate(items, 1):
            item_str = str(item)
            num_str = f"{i:>{max_num_width}}"
            
            if is_folder(item, base_path):
                colored_item = f"{Colors.FOLDER}{item_str}{Colors.RESET}"
                icon = "📁"
            else:
                colored_item = f"{Colors.FILE}{item_str}{Colors.RESET}"
                icon = "📄"
            
            left_part = f"  {Colors.NUMBER}{num_str}.{Colors.RESET} {icon} {colored_item}"
            left_part_plain = f"  {num_str}. {icon} {item_str}"
            
            used_width = len(left_part_plain)
            dots_needed = max(1, total_width - used_width)
            dots = "." * dots_needed
            
            print(f"{left_part} {dots}")
    else:
        for i, item in enumerate(items, 1):
            if is_folder(item, base_path):
                colored_item = f"{Colors.FOLDER}{item}{Colors.RESET}"
                icon = "📁"
            else:
                colored_item = f"{Colors.FILE}{item}{Colors.RESET}"
                icon = "📄"
            print(f"  {Colors.NUMBER}{i}.{Colors.RESET} {icon} {colored_item}")

