#!/bin/bash
# Install script untuk membuat command 'deploy' tersedia di terminal

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_SCRIPT="$SCRIPT_DIR/deploy.py"

# Cek apakah script ada
if [ ! -f "$DEPLOY_SCRIPT" ]; then
    echo "❌ Error: deploy.py tidak ditemukan di $SCRIPT_DIR"
    exit 1
fi

# Buat executable
chmod +x "$DEPLOY_SCRIPT"

# Pilih lokasi instalasi
echo "Pilih metode instalasi:"
echo "1. Install ke ~/.local/bin (tidak perlu sudo, untuk user ini saja)"
echo "2. Install ke /usr/local/bin (perlu sudo, untuk semua user)"
read -p "Pilih (1/2) [1]: " choice
choice=${choice:-1}

if [ "$choice" == "1" ]; then
    # Install ke ~/.local/bin
    INSTALL_DIR="$HOME/.local/bin"
    mkdir -p "$INSTALL_DIR"
    
    # Buat symlink
    if [ -L "$INSTALL_DIR/deploy" ] || [ -f "$INSTALL_DIR/deploy" ]; then
        echo "⚠️  File $INSTALL_DIR/deploy sudah ada. Timpa? (y/n)"
        read -p "" confirm
        if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
            echo "❌ Instalasi dibatalkan"
            exit 1
        fi
        rm -f "$INSTALL_DIR/deploy"
    fi
    
    ln -s "$DEPLOY_SCRIPT" "$INSTALL_DIR/deploy"
    
    # Cek apakah ~/.local/bin ada di PATH
    if [[ ":$PATH:" != *":$INSTALL_DIR:"* ]]; then
        echo ""
        echo "⚠️  $INSTALL_DIR belum ada di PATH"
        echo "Tambahkan baris berikut ke ~/.bashrc atau ~/.zshrc:"
        echo ""
        echo "export PATH=\"\$HOME/.local/bin:\$PATH\""
        echo ""
        read -p "Tambahkan otomatis ke ~/.bashrc? (y/n) [y]: " add_path
        add_path=${add_path:-y}
        
        if [ "$add_path" == "y" ] || [ "$add_path" == "Y" ]; then
            if [ -f "$HOME/.bashrc" ]; then
                if ! grep -q "$INSTALL_DIR" "$HOME/.bashrc"; then
                    echo "" >> "$HOME/.bashrc"
                    echo "# Add ~/.local/bin to PATH" >> "$HOME/.bashrc"
                    echo "export PATH=\"\$HOME/.local/bin:\$PATH\"" >> "$HOME/.bashrc"
                    echo "✅ Ditambahkan ke ~/.bashrc"
                    echo "Jalankan: source ~/.bashrc atau buka terminal baru"
                else
                    echo "✅ $INSTALL_DIR sudah ada di ~/.bashrc"
                fi
            else
                echo "⚠️  ~/.bashrc tidak ditemukan, tambahkan manual"
            fi
        fi
    fi
    
    echo ""
    echo "✅ Instalasi berhasil!"
    echo "   Command 'deploy' tersedia di: $INSTALL_DIR/deploy"
    echo ""
    echo "💡 Tips:"
    echo "   - Jika command belum bekerja, jalankan: source ~/.bashrc"
    echo "   - Atau buka terminal baru"
    echo "   - Test dengan: deploy"
    
elif [ "$choice" == "2" ]; then
    # Install ke /usr/local/bin (perlu sudo)
    INSTALL_DIR="/usr/local/bin"
    
    if [ "$EUID" -ne 0 ]; then
        echo "⚠️  Install ke $INSTALL_DIR memerlukan sudo"
        echo "Jalankan dengan: sudo $0"
        exit 1
    fi
    
    # Buat symlink
    if [ -L "$INSTALL_DIR/deploy" ] || [ -f "$INSTALL_DIR/deploy" ]; then
        echo "⚠️  File $INSTALL_DIR/deploy sudah ada. Timpa? (y/n)"
        read -p "" confirm
        if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
            echo "❌ Instalasi dibatalkan"
            exit 1
        fi
        rm -f "$INSTALL_DIR/deploy"
    fi
    
    ln -s "$DEPLOY_SCRIPT" "$INSTALL_DIR/deploy"
    
    echo ""
    echo "✅ Instalasi berhasil!"
    echo "   Command 'deploy' tersedia untuk semua user di: $INSTALL_DIR/deploy"
    echo ""
    echo "💡 Test dengan: deploy"
else
    echo "❌ Pilihan tidak valid"
    exit 1
fi

