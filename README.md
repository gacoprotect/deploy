# Deploy Script - Laravel Application Deployment

Script Python untuk deploy aplikasi Laravel ke production environment dengan struktur modular mengikuti standar ISO.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 📋 Daftar Isi

- [Instalasi](#instalasi)
- [Konfigurasi](#konfigurasi)
- [Penggunaan](#penggunaan)
- [Fitur](#fitur)
- [Struktur Proyek](#struktur-proyek)
- [Uninstall](#uninstall)
- [Troubleshooting](#troubleshooting)

## 🚀 Instalasi

### Prasyarat

- Python 3.6 atau lebih baru
- Nginx (untuk fitur konfigurasi Nginx)
- Sudo access (untuk konfigurasi Nginx)

### Langkah Instalasi

1. **Clone atau download repository** (jika belum ada):
   ```bash
   cd /home/webserver-1/deploy
   ```

2. **Jalankan script instalasi**:
   ```bash
   ./install.sh
   ```

3. **Pilih metode instalasi**:
   - **Opsi 1**: Install ke `~/.local/bin` (tidak perlu sudo, untuk user ini saja)
   - **Opsi 2**: Install ke `/usr/local/bin` (perlu sudo, untuk semua user)

4. **Aktifkan PATH** (jika menggunakan opsi 1):
   ```bash
   source ~/.bashrc
   ```
   Atau buka terminal baru.

5. **Test instalasi**:
   ```bash
   deploy
   ```

### Instalasi Manual

Jika script `install.sh` tidak berfungsi, lakukan manual:

```bash
# Buat executable
chmod +x /home/webserver-1/deploy/deploy.py

# Buat symlink (pilih salah satu)
# Untuk user saja:
ln -s /home/webserver-1/deploy/deploy.py ~/.local/bin/deploy

# Atau untuk semua user (perlu sudo):
sudo ln -s /home/webserver-1/deploy/deploy.py /usr/local/bin/deploy
```

## ⚙️ Konfigurasi

### Konfigurasi Base Path

File konfigurasi: `config/defaults.py`

```python
# Base path untuk aplikasi di production
BASE_WWW_PATH = "/home/webserver-1/www"
```

Ubah sesuai dengan path production Anda.

### Konfigurasi Default Items

File: `config/defaults.py`

**Items yang akan di-link** (shared antara dev dan production):
- `app`, `bootstrap`, `config`, `database`, `resources`, `routes`, `vendor`, `node_modules`, `artisan`

**Items yang akan di-copy** (production-specific):
- `public`, `storage`, `.env`, `composer.json`, `composer.lock`, `package-lock.json`, `package.json`, `vite.config.ts`

Anda dapat mengubah default items di file `config/defaults.py`.

### Konfigurasi Environment

Pastikan file `.env` di production dikonfigurasi dengan benar:

```env
# Untuk production
APP_ENV=production
APP_URL=https://domain.com
APP_DEBUG=false

# Untuk development
APP_ENV=local
APP_URL=http://domain-dev.gaco
APP_DEBUG=true
```

### Konfigurasi Nginx

Script akan otomatis:
- Set `APP_ENV` berdasarkan domain:
  - Domain dengan `.gaco.my.id` atau `.com` → `production`
  - Domain berakhir dengan `.gaco` → `local`
- Set HTTPS headers untuk production
- Buat config file di `/etc/nginx/sites-available/`
- Buat symlink di `/etc/nginx/sites-enabled/`

## 📖 Penggunaan

### Mode Operasi

Setelah menjalankan `deploy`, Anda akan diminta memilih mode:

1. **Setup Nginx Configuration saja**
   - Hanya setup konfigurasi Nginx
   - Berguna untuk update config atau setup domain baru

2. **Setup Folder/File Deploy (symlink & copy)**
   - Hanya deploy folder/file tanpa setup Nginx
   - Berguna jika Nginx sudah dikonfigurasi

3. **Setup Nginx + Deploy Folder/File (keduanya)**
   - Setup Nginx dan deploy folder/file sekaligus
   - Mode lengkap untuk setup baru

### Contoh Penggunaan

#### 1. Deploy Aplikasi Baru

```bash
deploy
# Pilih mode 3 (Setup Nginx + Deploy)
# Masukkan path target: /home/webserver-1/siswa
# Masukkan nama app: siswa
# Konfirmasi folder/file yang akan di-link dan di-copy
# Masukkan domain: siswa.gaco.my.id
# Masukkan PHP version: 8.3
```

#### 2. Update Nginx Config

```bash
deploy
# Pilih mode 1 (Setup Nginx saja)
# Masukkan path aplikasi: siswa (atau /home/webserver-1/www/siswa)
# Masukkan domain: siswa.gaco.my.id
# Pilih untuk edit config yang sudah ada
```

#### 3. Deploy Folder/File Saja

```bash
deploy
# Pilih mode 2 (Setup Folder/File Deploy)
# Masukkan path target: /home/webserver-1/siswa
# Masukkan nama app: siswa
# Konfirmasi folder/file
```

### Input Path

- **Path lengkap**: `/home/webserver-1/www/siswa` → digunakan langsung
- **Nama aplikasi**: `siswa` → otomatis menjadi `/home/webserver-1/www/siswa` (menggunakan BASE_WWW_PATH)

### Input Domain

- Bisa input lebih dari 1 domain, pisahkan dengan koma atau spasi
- Contoh: `siswa.gaco.my.id, siswa.gaco` atau `siswa.gaco.my.id siswa.gaco`
- Semua domain akan dikonfigurasi dalam satu server block Nginx

## ✨ Fitur

### 1. Symlink Management
- Membuat symlink untuk folder/file yang shared antara dev dan production
- Otomatis handle existing symlink

### 2. File Copying
- Copy folder/file yang production-specific
- Handle permission errors dengan graceful skip
- Progress indicator dengan jumlah item yang berhasil di-copy

### 3. Rollback Mechanism
- Rollback otomatis jika terjadi error
- Hanya menghapus item yang dibuat oleh script (aman untuk existing files)

### 4. Nginx Configuration
- Setup dan update konfigurasi Nginx
- Auto-detect domain conflicts
- Edit existing configuration
- Auto-enable config yang belum di-link
- Test dan reload Nginx otomatis

### 5. Domain Validation
- Cek apakah domain sudah dipakai di konfigurasi lain
- Opsi untuk re-enter domain, delete config, atau overwrite

### 6. Build Assets Sync
- Otomatis sync `manifest.json` dan `assets/` dari production ke source directory
- Diperlukan karena symlink menyebabkan Laravel membaca dari source directory
- Menggunakan `rsync` jika tersedia (lebih efisien)

### 7. Interactive UI
- User-friendly interface dengan colors dan formatting
- Justified lists dengan emoji untuk folder/file
- Clear screen sebelum konfirmasi

### 8. Path History
- History path dengan tab-completion
- Gunakan tombol ↑/↓ untuk melihat history sebelumnya

### 9. Error Handling
- Comprehensive error handling dengan rollback
- Informative error messages

## 📁 Struktur Proyek

```
deploy/
├── deploy.py              # Main entry point
├── install.sh             # Install script
├── README.md              # Dokumentasi (file ini)
├── LICENSE                # MIT License
├── .gitignore             # Git ignore rules
├── lib/                   # Library modules
│   ├── __init__.py
│   ├── ui.py             # UI functions (colors, formatting, print)
│   ├── history.py        # Readline history management
│   ├── file_operations.py # Symlink, copy, rollback operations
│   ├── validation.py     # Validation dan edit list functions
│   ├── nginx.py          # Nginx configuration management
│   ├── nginx_cleanup.py  # Nginx conflict resolution
│   ├── deploy_nginx.py   # Nginx-only setup module
│   └── deploy_folder_file.py # Folder/file deployment module
├── config/               # Configuration modules
│   ├── __init__.py
│   └── defaults.py       # Default items untuk link dan copy
└── utils/               # Utility modules
    ├── __init__.py
    ├── helpers.py        # Helper functions (input, validation)
    └── domain_parser.py  # Domain parsing utility
```

## 📚 Deskripsi Modul

### `deploy.py`
Main entry point script. Mengatur flow deployment dan mengkoordinasikan semua modul.

### `lib/ui.py`
- **Colors**: ANSI color codes untuk terminal output
- **clear()**: Clear terminal screen
- **print_header()**: Print header dengan format rapi
- **print_list()**: Print list dengan numbering, warna, dan justify
- **is_folder()**: Cek apakah item adalah folder

### `lib/history.py`
- **setup_readline_history()**: Setup readline history untuk path input
- **save_readline_history()**: Save history ke file
- **input_with_history()**: Input dengan history support dan tab-completion

### `lib/file_operations.py`
- **create_symlink()**: Membuat symlink dari target ke link_path
- **copy_tree_with_ignore()**: Copy directory tree dengan error handling
- **copy_item()**: Copy folder/file dari source ke destination
- **rollback_operations()**: Rollback semua operasi yang sudah dilakukan
- **sync_build_assets()**: Sync build assets dari production ke source directory

### `lib/validation.py`
- **check_duplicates()**: Cek duplikasi antara items_to_link dan items_to_copy
- **edit_list()**: Edit list items dengan menambah atau menghapus

### `lib/nginx.py`
- **run_sudo_command()**: Jalankan command dengan sudo
- **create_nginx_config()**: Buat nginx config untuk domain
- **parse_nginx_config()**: Parse nginx config untuk extract informasi
- **find_nginx_config_for_domain()**: Cari config nginx yang menggunakan domain
- **check_domains_in_use()**: Cek apakah domain sudah dipakai
- **setup_nginx_site()**: Setup nginx site (buat config dan link)
- **edit_nginx_config()**: Edit nginx config file
- **check_and_setup_nginx()**: Cek folder dan setup nginx dengan validasi
- **setup_nginx_sites()**: Setup nginx sites dengan input password
- **enable_nginx_site()**: Aktifkan nginx site dengan membuat symlink

### `lib/nginx_cleanup.py`
- **list_conflicting_configs()**: Format conflicting configurations untuk display
- **delete_nginx_config()**: Hapus nginx config file dan symlink
- **handle_domain_conflicts()**: Handle domain conflicts dengan opsi user

### `lib/deploy_nginx.py`
- **setup_nginx_only()**: Setup nginx configuration saja tanpa deploy folder/file

### `lib/deploy_folder_file.py`
- **deploy_folder_file_process()**: Proses deploy folder/file (symlink & copy)

### `config/defaults.py`
- **BASE_WWW_PATH**: Base path untuk aplikasi di production
- **get_default_items_to_link()**: Default items untuk di-link (shared)
- **get_default_items_to_copy()**: Default items untuk di-copy (production-specific)

### `utils/helpers.py`
- **input_with_default()**: Input dengan default value
- **validate_path()**: Validasi apakah path ada
- **resolve_app_path()**: Resolve path aplikasi dari input user
- **pause()**: Pause execution dan tunggu user tekan Enter

### `utils/domain_parser.py`
- **parse_domains()**: Parse domain string menjadi list (handle comma dan space)

## 🗑️ Uninstall

### Jika diinstall ke ~/.local/bin (User only)

```bash
rm ~/.local/bin/deploy
```

### Jika diinstall ke /usr/local/bin (System wide)

```bash
sudo rm /usr/local/bin/deploy
```

### Hapus PATH dari ~/.bashrc (jika ditambahkan otomatis)

Edit `~/.bashrc` dan hapus baris:
```bash
export PATH="$HOME/.local/bin:$PATH"
```

Atau jalankan:
```bash
sed -i '/export PATH="\$HOME\/.local\/bin:\$PATH"/d' ~/.bashrc
```

## 🔧 Troubleshooting

### Command 'deploy' tidak ditemukan

1. Cek apakah symlink ada:
   ```bash
   ls -la ~/.local/bin/deploy
   # atau
   ls -la /usr/local/bin/deploy
   ```

2. Cek PATH:
   ```bash
   echo $PATH | grep -E "(\.local/bin|/usr/local/bin)"
   ```

3. Tambahkan ke PATH jika belum ada:
   ```bash
   export PATH="$HOME/.local/bin:$PATH"
   ```

4. Reload shell:
   ```bash
   source ~/.bashrc
   ```

### Error: Permission denied

- Pastikan script executable: `chmod +x deploy.py`
- Untuk Nginx operations, pastikan user memiliki sudo access

### Error: Path tidak ditemukan

- Pastikan path yang dimasukkan benar
- Gunakan path lengkap atau nama aplikasi (akan menggunakan BASE_WWW_PATH)

### Build assets tidak sinkron

- Script akan otomatis sync build assets setelah deploy
- Jika masih ada masalah, sync manual:
  ```bash
  rsync -av /home/webserver-1/www/siswa/public/build/ /home/webserver-1/siswa/public/build/
  ```

### CORS Error di development

- Pastikan `app.blade.php` menggunakan `asset()` helper, bukan `config('app.url')`
- Pastikan environment detection benar (APP_ENV=local untuk development)

### Nginx config tidak aktif

- Script akan otomatis detect dan menawarkan untuk mengaktifkan config yang belum di-link
- Atau manual:
  ```bash
  sudo ln -sf /etc/nginx/sites-available/config-name /etc/nginx/sites-enabled/config-name
  sudo nginx -t
  sudo systemctl reload nginx
  ```

### Environment masih 'local' di production

- Pastikan Nginx config sudah set `fastcgi_param APP_ENV production;`
- Atau set di `.env` production: `APP_ENV=production`
- Clear config cache: `php artisan config:clear && php artisan config:cache`

## 📝 Catatan Penting

### Setelah Deploy

1. **Konfigurasi .env**:
   - Pastikan `APP_ENV` dan `APP_URL` sudah benar
   - Production: `APP_ENV=production`, `APP_URL=https://domain.com`
   - Development: `APP_ENV=local`, `APP_URL=http://domain-dev.gaco`

2. **Build Assets**:
   - Setelah `npm run build` di production, build assets akan otomatis di-sync pada deploy berikutnya
   - Atau sync manual jika diperlukan

3. **Storage Permissions**:
   ```bash
   chmod -R 775 storage
   chown -R www-data:www-data storage
   ```

4. **Laravel Cache**:
   ```bash
   php artisan config:cache
   php artisan route:cache
   php artisan view:cache
   ```

5. **app.blade.php**:
   - Pastikan menggunakan `asset()` helper untuk build assets
   - Jangan gunakan `config('app.url')` untuk menghindari CORS error

### Best Practices

1. **Selalu backup sebelum deploy**:
   ```bash
   cp -r /home/webserver-1/www/siswa /home/webserver-1/www/siswa.backup
   ```

2. **Test di development dulu** sebelum deploy ke production

3. **Monitor logs** setelah deploy:
   ```bash
   tail -f storage/logs/laravel.log
   ```

4. **Verifikasi Nginx config**:
   ```bash
   sudo nginx -t
   ```

## 🏗️ Standar ISO Compliance

Struktur ini mengikuti prinsip-prinsip:
- **Separation of Concerns**: Setiap modul memiliki tanggung jawab yang jelas
- **Modularity**: Kode terpisah menjadi modul-modul yang dapat di-maintain secara independen
- **Documentation**: Setiap fungsi memiliki dokumentasi yang jelas
- **Type Hints**: Type hints untuk memudahkan maintenance
- **Error Handling**: Comprehensive error handling di setiap level

## 🔄 Maintenance

Untuk menambah fitur baru atau memodifikasi:
1. Identifikasi modul yang relevan
2. Edit modul tersebut tanpa mempengaruhi modul lain
3. Update dokumentasi jika diperlukan

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request
