"""
History Module - Functions untuk readline history dan input dengan history
"""

import os

# Import readline untuk history dan auto-completion
try:
    import readline
    READLINE_AVAILABLE = True
except ImportError:
    READLINE_AVAILABLE = False

# Global variable untuk history path
_history_path = None
_readline_setup = False


def setup_readline_history(history_file: str = "~/.deploy_path_history") -> str:
    """Setup readline history untuk path input
    
    Args:
        history_file: Path ke file history
    
    Returns:
        Path ke history file
    """
    if not READLINE_AVAILABLE:
        return None
    
    history_path = os.path.expanduser(history_file)
    
    # Load history jika file ada
    if os.path.exists(history_path):
        try:
            readline.read_history_file(history_path)
        except Exception:
            pass
    
    # Set history length
    readline.set_history_length(100)
    
    # Setup tab completion untuk path
    def complete_path(text, state):
        """Tab completion untuk path"""
        if not text:
            text = '.'
        
        # Expand ~ dan relative paths
        if text.startswith('~'):
            text = os.path.expanduser(text)
        elif not os.path.isabs(text):
            text = os.path.abspath(text)
        
        # Get directory and prefix
        dirname = os.path.dirname(text) if os.path.dirname(text) else '.'
        prefix = os.path.basename(text)
        
        try:
            if not os.path.exists(dirname):
                return None
            
            matches = []
            for item in os.listdir(dirname):
                if item.startswith(prefix):
                    full_path = os.path.join(dirname, item)
                    if os.path.isdir(full_path):
                        matches.append(item + '/')
                    else:
                        matches.append(item)
            
            if state < len(matches):
                return matches[state]
        except (OSError, PermissionError):
            pass
        
        return None
    
    # Set completer
    readline.set_completer_delims(' \t\n;')
    readline.parse_and_bind("tab: complete")
    readline.set_completer(complete_path)
    
    return history_path


def save_readline_history(history_path: str) -> None:
    """Save readline history ke file
    
    Args:
        history_path: Path ke file history
    """
    if not READLINE_AVAILABLE:
        return
    
    try:
        os.makedirs(os.path.dirname(history_path), exist_ok=True)
        readline.write_history_file(history_path)
    except Exception:
        pass


def input_with_history(prompt: str, history_file: str = "~/.deploy_path_history") -> str:
    """Input dengan history support menggunakan readline
    
    Args:
        prompt: Prompt untuk input
        history_file: Path ke file history
    
    Returns:
        Input dari user
    """
    global _history_path, _readline_setup
    
    if READLINE_AVAILABLE:
        # Setup readline hanya sekali
        if not _readline_setup:
            _history_path = setup_readline_history(history_file)
            _readline_setup = True
        
        try:
            result = input(prompt)
            # Save history setelah input
            if result.strip() and _history_path:
                try:
                    history_items = []
                    for i in range(readline.get_current_history_length()):
                        item = readline.get_history_item(i + 1)
                        if item:
                            history_items.append(item)
                    
                    if result not in history_items:
                        readline.add_history(result)
                    
                    save_readline_history(_history_path)
                except Exception:
                    pass
            return result
        except (EOFError, KeyboardInterrupt):
            raise
    else:
        return input(prompt)


def get_history_path() -> str:
    """Get current history path
    
    Returns:
        History path atau None
    """
    global _history_path
    return _history_path

