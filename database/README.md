## Overview
Dokumen ini menjelaskan desain database untuk sistem manajemen inventory multi-gudang pada perusahaan e-commerce. Sistem ini dirancang untuk menangani operasi inventory yang kompleks termasuk manajemen stok multi-lokasi, pemrosesan purchase order dan sales order, transfer antar gudang, dan audit trail yang komprehensif.

## Filosofi Desain

### 1. **Strategi Normalisasi**
Database mengikuti prinsip **3rd Normal Form (3NF)** untuk:
- Menghilangkan redundansi data
- Memastikan integritas data melalui constraint referential
- Menjaga fleksibilitas untuk skalabilitas masa depan

### 2. **Pemisahan Tanggung Jawab (Separation of Concerns)**
Desain memisahkan dengan jelas:
- **Master Data** (warehouses, products, categories, suppliers)
- **Data Transaksional** (purchase_orders, sales_orders)
- **State Inventory** (tabel stock)
- **Audit & Historis** (stock_movements, audit_log)

Pemisahan ini memungkinkan:
- Scaling independen untuk berbagai tipe data
- Performa query yang optimal melalui indexing yang tertarget
- Kejelasan kepemilikan data dan lifecycle management

---

## Keputusan Desain Utama

### 1. Arsitektur Manajemen Stok

#### **Tabel Current State (`stock`)**
```sql
PRIMARY KEY (product_id, warehouse_id)
```
**Alasan:**
- Composite primary key memungkinkan lookup O(1) untuk level stok
- Quantity saat ini di-denormalisasi untuk pembacaan cepat (kritis untuk e-commerce dengan traffic tinggi)
- Termasuk `reorder_point` dan `safety_stock` untuk logika replenishment otomatis
- Timestamp `last_restock_at` untuk analisis aging inventory

**Trade-off:** Ini menciptakan dual-system (state + history) yang memerlukan manajemen transaksi yang hati-hati, namun secara signifikan meningkatkan performa baca untuk query stok.

#### **Tabel Riwayat Pergerakan (`stock_movements`)**
**Alasan:**
- Audit trail lengkap untuk semua perubahan inventory
- Mendukung analisis akar masalah untuk ketidaksesuaian
- Memungkinkan time-travel queries untuk pelaporan historis
- `reference_type` dan `reference_id` yang fleksibel untuk extensibility

**Pola Desain:** Pendekatan Event Sourcing dimana movements adalah record append-only yang immutable.

---

### 2. Dukungan Multi-Gudang

#### **Desain Warehouse-Centric**
Setiap transaksi mereferensikan gudang spesifik:
- Purchase Orders → gudang tujuan
- Sales Orders → gudang pemenuhan
- Stock Movements → gudang dari/ke

**Keuntungan:**
- Tracking inventory yang akurat per lokasi
- Mendukung strategi fulfillment terdistribusi
- Analytics dan reporting regional
- Fondasi untuk multi-tenancy di masa depan

#### **Transfer Antar Gudang**
```sql
CHECK (
    (movement_type = 'TRANSFER' 
     AND from_warehouse_id IS NOT NULL 
     AND to_warehouse_id IS NOT NULL)
    OR (movement_type IN ('IN','OUT','ADJUSTMENT'))
)
```
**Alasan:**
- Memaksakan integritas data di level database
- Tipe TRANSFER memerlukan source dan destination
- Single transaction mencatat kedua sisi transfer (tidak ada orphaned movements)

---

### 3. Manajemen Order

#### **Pola Header-Detail**
Baik Purchase Orders maupun Sales Orders menggunakan relasi master-detail:
- **Tabel Header**: Metadata level order (nomor PO/SO, supplier/customer, status, total)
- **Tabel Detail**: Item baris dengan kuantitas dan harga

**Keuntungan:**
- Pola ERP standar yang familiar bagi developer
- Mendukung tracking partial fulfillment (`received_quantity`, `shipped_quantity`)
- Memungkinkan operasi level order (cancel, close) tanpa join yang kompleks

#### **Manajemen Status**
```sql
status ENUM('DRAFT','ORDERED','RECEIVED','CLOSED','CANCELLED')
```
**Alasan:**
- State yang valid dipaksakan oleh database mencegah data tidak valid
- Lifecycle order yang jelas (DRAFT → ORDERED → RECEIVED → CLOSED)
- ENUM memberikan performa lebih baik dibanding varchar dengan CHECK constraint
- Schema yang self-documenting

---

### 4. Strategi Indexing

#### **Composite Indexes**
```sql
CREATE INDEX idx_products_sku_name ON products(sku, name);
```
**Alasan:**
- Mencakup pola pencarian umum (lookup SKU + filtering nama)
- Mengurangi ukuran index vs index terpisah
- Mendukung prefix search pada nama produk

#### **Index Foreign Key**
Semua foreign key di-index untuk:
- Mengoptimalkan operasi JOIN (kritis untuk query order detail)
- Meningkatkan performa DELETE cascade
- Mempercepat pengecekan referential integrity

#### **Index Temporal**
```sql
CREATE INDEX idx_sm_occurred_at ON stock_movements(occurred_at);
```
**Alasan:**
- Esensial untuk analytics berbasis waktu
- Mendukung query date range dalam pelaporan
- Memungkinkan strategi archival data yang efisien

---

### 5. Constraint Integritas Data

#### **CHECK Constraints**
```sql
CHECK (quantity > 0)  -- order details
CHECK (weight IS NULL OR weight >= 0)  -- products
CHECK (qty <> 0)  -- stock movements
```
**Alasan:**
- Validasi di level database (independen dari aplikasi)
- Mencegah data tidak valid dari berbagai sumber
- Business rules yang self-documenting

#### **Aksi Referential**
```sql
ON DELETE CASCADE    -- detail records mengikuti master
ON DELETE SET NULL   -- relasi opsional
ON DELETE RESTRICT   -- melindungi master data yang direferensi
```
**Strategi:**
- CASCADE: Detail order ketika parent order dihapus
- SET NULL: Referensi soft (supplier/kategori dihapus tapi produk tetap ada)
- RESTRICT: Mencegah penghapusan produk yang ada di order aktif

---

### 6. Sistem Audit

#### **Audit Log Komprehensif**
```sql
table_name, record_id, action, old_data, new_data (JSON)
```
**Pilihan Desain:**
- Tabel audit generik mendukung semua entitas
- Kolom JSON untuk history schema-less yang fleksibel
- Tidak ada dampak performa pada tabel transaksional
- Bisa diimplementasikan via trigger atau application layer

**Use Cases:**
- Kebutuhan compliance dan regulasi
- Debugging masalah data
- Tracking aktivitas user
- Analisis perubahan untuk BI

---

### 7. Hierarki Kategori

#### **Struktur Self-Referencing**
```sql
parent_category_id INT NULL REFERENCES categories(id)
```
**Alasan:**
- Mendukung kedalaman nesting unlimited (Elektronik > Laptop > Gaming Laptop)
- Query rekursif sederhana menggunakan CTE
- Fleksibel untuk taksonomi produk yang berkembang

**Alternatif yang Dipertimbangkan:** Materialized Path atau Nested Sets (ditolak karena kompleksitas dan overhead update untuk use case e-commerce)

---

## Pertimbangan Performa

### 1. **Presisi Decimal**
```sql
DECIMAL(20,4)
```
- Total 20 digit, 4 desimal
- Mencegah error pembulatan floating-point dalam kalkulasi finansial
- Mendukung kuantitas besar (gudang) dan pricing yang presisi

### 2. **Character Set**
```sql
utf8mb4_unicode_ci
```
- Dukungan Unicode penuh (produk/supplier internasional)
- Collation case-insensitive untuk pencarian user-friendly

### 3. **Pilihan Engine**
```sql
ENGINE=InnoDB
```
- Compliance ACID untuk data finansial
- Dukungan foreign key
- Row-level locking untuk concurrency
- Crash recovery

---

## Pertimbangan Skalabilitas

### 1. **Siap untuk Horizontal Partitioning**
- `stock_movements` dapat dipartisi berdasarkan `occurred_at` (bulanan/tahunan)
- `audit_log` cocok untuk time-based partitioning
- Data historis besar dapat diarsipkan tanpa perubahan schema

### 2. **Pemisahan Read/Write**
- Tabel `stock` dioptimalkan untuk reads (denormalized)
- `stock_movements` append-only (write-optimized)
- Query reporting dapat menggunakan replicas

### 3. **Strategi Caching**
- Current stock levels (hot data) → Redis/Memcached
- Product catalog → CDN/Application cache
- Movement history (cold data) → Query DB reguler

---

## Fitur Kualitas Data

1. **Unique Constraints**: Mencegah duplikasi kode (gudang, SKU produk, nomor PO/SO)
2. **Enforcement NOT NULL**: Field kritis tidak boleh kosong
3. **Nilai DEFAULT**: Default yang masuk akal (timestamp, kuantitas)
4. **Check Constraints**: Validasi business rule
5. **Audit Timestamps**: Setiap tabel melacak waktu pembuatan

---

## Pengembangan Masa Depan

### Ekstensi Potensial:
1. **Manajemen Bin/Lokasi**: Tambah `warehouse_locations` untuk positioning presisi
2. **Batch/Lot Tracking**: Untuk barang yang dapat expired
3. **Serial Number Tracking**: Untuk item bernilai tinggi
4. **Dukungan Multi-Currency**: Operasi internasional
5. **Sistem Reservasi**: Hold inventory untuk pending orders
6. **Integrasi Barcode**: Field `barcode` di tabel products
7. **Integrasi Shipping**: Tambah tabel tracking carrier

---

## Pola Performa Query

### Dioptimalkan untuk Query Umum:
```sql
-- Lookup stok cepat
SELECT quantity FROM stock 
WHERE product_id = ? AND warehouse_id = ?;

-- Detail order dengan info produk
SELECT * FROM purchase_order_details pod
JOIN products p ON pod.product_id = p.id
WHERE purchase_order_id = ?;

-- Riwayat pergerakan
SELECT * FROM stock_movements
WHERE product_id = ? 
  AND occurred_at BETWEEN ? AND ?
ORDER BY occurred_at DESC;
```

---

## Kesimpulan

Desain database ini menyeimbangkan:
- **Performa**: State stok yang denormalized untuk pembacaan cepat
- **Akurasi**: Riwayat pergerakan lengkap untuk audit
- **Fleksibilitas**: Tipe referensi yang extensible dan audit log JSON
- **Integritas**: Constraint dan foreign key yang komprehensif
- **Skalabilitas**: Tabel besar yang siap dipartisi

Desain mengikuti best practice industri untuk sistem warehouse management sambil menjaga kesederhanaan untuk maintenance dan evolusi.

---

## Technical Stack
- **Database**: MySQL 8.0+ (InnoDB engine)
- **Charset**: UTF8MB4 (dukungan Unicode penuh)
- **Collation**: utf8mb4_unicode_ci
- **Timezone**: Aplikasi harus menangani konversi timezone; database menggunakan UTC

## Catatan Maintenance
- Jalankan `ANALYZE TABLE` secara berkala pada tabel dengan churn tinggi (stock_movements)
- Monitor penggunaan index dan sesuaikan berdasarkan pola query
- Arsipkan data audit_log dan stock_movements lama (>2 tahun) ke tabel terpisah
- Strategi backup reguler: Full daily + transaction log backups

---