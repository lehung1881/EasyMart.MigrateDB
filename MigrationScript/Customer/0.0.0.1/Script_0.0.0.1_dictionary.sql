-- =============================================================================
-- SCRIPT KHỞI TẠO CƠ SỞ DỮ LIỆU ĐƠN VỊ THÀNH VIÊN (TENANT DATA DICTIONARY)
-- Dự án: Hệ thống quản lý chuỗi siêu thị EasyMart (Multi-Tenant)
-- Phân hệ: Danh mục nền tảng đầu vào (Data Dictionary - Prefix: di_)
-- Tình trạng: Đã hợp nhất bảng quy đổi đơn vị tính (Unit Convert)
-- =============================================================================

-- =============================================================================
-- 1. XÓA CÁC BẢNG CŨ (DROP TABLES) - Chạy ngược thứ tự ràng buộc khóa ngoại
-- =============================================================================
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS di_inventory_item_unit_convert;
DROP TABLE IF EXISTS di_inventory_item;
DROP TABLE IF EXISTS di_supplier;
DROP TABLE IF EXISTS di_customer;
DROP TABLE IF EXISTS di_stock;
DROP TABLE IF EXISTS di_unit;

SET FOREIGN_KEY_CHECKS = 1;

-- =============================================================================
-- 2. TẠO BẢNG ĐƠN VỊ TÍNH (di_unit)
-- =============================================================================
CREATE TABLE IF NOT EXISTS di_unit (
    UnitID       CHAR(36)     NOT NULL COMMENT 'Khóa chính (UUID)',
    UnitName     VARCHAR(100) NOT NULL COMMENT 'Tên đơn vị tính (Cái, Hộp, Thùng...)',
    Description  TEXT         NULL     COMMENT 'Mô tả chi tiết / Diễn giải quy cách',
    Status       TINYINT      NOT NULL DEFAULT 1 COMMENT 'Trạng thái (1: Đang sử dụng, 0: Ngừng sử dụng)',
    
    -- [Dữ liệu kiểm toán - Audit]
    CreatedDate  DATETIME     NULL     COMMENT 'Ngày tạo bản ghi',
    CreatedBy    VARCHAR(50)  NULL     COMMENT 'Người tạo',
    ModifiedDate DATETIME     NULL     COMMENT 'Ngày cập nhật cuối',
    ModifiedBy   VARCHAR(50)  NULL     COMMENT 'Người cập nhật cuối',

    PRIMARY KEY (UnitID),
    UNIQUE KEY uq_unit_name (UnitName),
    INDEX idx_unit_status (Status)
) COMMENT 'Bảng danh mục quản lý đơn vị tính hàng hóa';

-- Chèn tập dữ liệu khởi tạo mẫu chuẩn cho Đơn vị tính
INSERT INTO di_unit (UnitID, UnitName, Description, Status, CreatedDate, CreatedBy, ModifiedDate, ModifiedBy)
VALUES 
    (UUID(), 'Cái', 'Đơn vị tính cơ bản nhất cho sản phẩm rời', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Hộp', 'Quy cách đóng gói dạng hộp giấy hoặc nhựa', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Thùng', 'Đơn vị lưu kho lớn, chứa nhiều đơn vị nhỏ', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Bộ', 'Tập hợp các sản phẩm đi kèm với nhau', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Gói', 'Quy cách đóng gói dạng bao bì mềm', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Kg', 'Đơn vị đo khối lượng (Kilogram)', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Mét', 'Đơn vị đo chiều dài', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Lít', 'Đơn vị đo thể tích chất lỏng', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Cuộn', 'Sử dụng cho dây điện, vải, decal...', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Chai', 'Đựng trong vật chứa bằng thủy tinh hoặc nhựa', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Túi', 'Bao bì nhựa hoặc vải dùng cho hàng hóa nhỏ', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Cây', 'Sử dụng cho cây trồng, bút, nến...', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Bản', 'Đơn vị cho tài liệu, bản đồ, tờ giấy in', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Viên', 'Sản phẩm dạng rắn nhỏ như thuốc, kẹo', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Bàn', 'Đơn vị cho đồ nội thất', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Ghế', 'Đơn vị cho ghế ngồi', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'M2', 'Đơn vị đo diện tích (mét vuông)', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Chiếc', 'Tương đương cái, dùng cho đồ dùng cá nhân', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Quyển', 'Sách, vở, tài liệu có bìa', 1, NOW(), 'Default', NOW(), 'Default'),
    (UUID(), 'Đôi', 'Sản phẩm cặp đôi như giày, găng tay', 1, NOW(), 'Default', NOW(), 'Default');

-- =============================================================================
-- 3. TẠO BẢNG DANH MỤC KHO (di_stock)
-- =============================================================================
CREATE TABLE IF NOT EXISTS di_stock (
    StockID      CHAR(36)     NOT NULL COMMENT 'Khóa chính (UUID)',
    StockCode    VARCHAR(50)  NOT NULL COMMENT 'Mã kho viết tắt (Ví dụ: KHO_TIEU_CHUAN)',
    StockName    VARCHAR(255) NOT NULL COMMENT 'Tên kho lưu trữ đầy đủ',
    Description  TEXT         NULL     COMMENT 'Mô tả thông tin kho',
    Address      VARCHAR(255) NULL     COMMENT 'Địa chỉ vật lý vị trí đặt kho',
    Status       TINYINT      NOT NULL DEFAULT 1 COMMENT 'Trạng thái (1: Đang sử dụng, 0: Ngừng sử dụng)',
    
    -- [Dữ liệu kiểm toán - Audit]
    CreatedDate  DATETIME     NULL,
    CreatedBy    VARCHAR(50)  NULL,
    ModifiedDate DATETIME     NULL,
    ModifiedBy   VARCHAR(50)  NULL,

    PRIMARY KEY (StockID),
    UNIQUE KEY uq_stock_code (StockCode),
    INDEX idx_stock_status (Status)
) COMMENT 'Danh mục các kho lưu kho hàng hóa vật tư';

-- =============================================================================
-- 4. TẠO BẢNG DANH MỤC KHÁCH HÀNG (di_customer)
-- =============================================================================
CREATE TABLE IF NOT EXISTS di_customer (
    CustomerID   CHAR(36)     NOT NULL COMMENT 'Khóa chính (UUID)',
    CustomerCode VARCHAR(50)  NOT NULL COMMENT 'Mã định danh đối tác khách hàng',
    CustomerName VARCHAR(255) NOT NULL COMMENT 'Tên đầy đủ khách hàng',
    CustomerType INT          NOT NULL DEFAULT 0 COMMENT 'Phân loại (0: Cá nhân, 1: Doanh nghiệp)',
    PhoneNumber  VARCHAR(20)  NULL     COMMENT 'Số điện thoại liên hệ',
    Email        VARCHAR(100) NULL     COMMENT 'Thư điện tử liên lạc',
    TaxCode      VARCHAR(50)  NULL     COMMENT 'Mã số thuế doanh nghiệp (nếu có)',
    Address      VARCHAR(255) NULL     COMMENT 'Địa chỉ đăng ký / nơi cư trú',
    Status       TINYINT      NOT NULL DEFAULT 1 COMMENT 'Trạng thái (1: Đang sử dụng, 0: Ngừng sử dụng)',
    
    -- [Dữ liệu kiểm toán - Audit]
    CreatedDate  DATETIME     NULL,
    CreatedBy    VARCHAR(50)  NULL,
    ModifiedDate DATETIME     NULL,
    ModifiedBy   VARCHAR(50)  NULL,

    PRIMARY KEY (CustomerID),
    UNIQUE KEY uq_customer_code (CustomerCode),
    INDEX idx_customer_phone (PhoneNumber),
    INDEX idx_customer_status (Status)
) COMMENT 'Danh mục hồ sơ đối tác khách hàng';

-- =============================================================================
-- 5. TẠO BẢNG DANH MỤC NHÀ CUNG CẤP (di_supplier)
-- =============================================================================
CREATE TABLE IF NOT EXISTS di_supplier (
    SupplierID   CHAR(36)     NOT NULL COMMENT 'Khóa chính (UUID)',
    SupplierCode VARCHAR(50)  NOT NULL COMMENT 'Mã định danh nhà phân phối / sản xuất',
    SupplierName VARCHAR(255) NOT NULL COMMENT 'Tên đầy đủ đơn vị cung ứng',
    SupplierType INT          NOT NULL DEFAULT 0 COMMENT 'Phân loại (0: Cá nhân, 1: Doanh nghiệp)',
    PhoneNumber  VARCHAR(20)  NULL     COMMENT 'Số điện thoại văn phòng',
    Email        VARCHAR(100) NULL     COMMENT 'Email liên hệ kinh doanh',
    TaxCode      VARCHAR(50)  NULL     COMMENT 'Mã số thuế xuất hóa đơn tài chính',
    Address      VARCHAR(255) NULL     COMMENT 'Địa chỉ văn phòng giao dịch',
    Status       TINYINT      NOT NULL DEFAULT 1 COMMENT 'Trạng thái (1: Đang sử dụng, 0: Ngừng sử dụng)',
    
    -- [Dữ liệu kiểm toán - Audit]
    CreatedDate  DATETIME     NULL,
    CreatedBy    VARCHAR(50)  NULL,
    ModifiedDate DATETIME     NULL,
    ModifiedBy   VARCHAR(50)  NULL,

    PRIMARY KEY (SupplierID),
    UNIQUE KEY uq_supplier_code (SupplierCode),
    INDEX idx_supplier_phone (PhoneNumber),
    INDEX idx_supplier_status (Status)
) COMMENT 'Danh mục nhà cung cấp hàng hóa vật tư đầu vào';

-- =============================================================================
-- 6. TẠO BẢNG DANH MỤC HÀNG HÓA VẬT TƯ (di_inventory_item)
-- =============================================================================
CREATE TABLE IF NOT EXISTS di_inventory_item (
    InventoryItemID   CHAR(36)       NOT NULL COMMENT 'Khóa chính (UUID)',
    InventoryItemCode VARCHAR(50)    NOT NULL COMMENT 'Mã vạch sản phẩm hoặc mã định danh (SKU / Barcode)',
    InventoryItemName VARCHAR(255)   NOT NULL COMMENT 'Tên thương mại hiển thị hàng hóa',
    InventoryItemType INT            NOT NULL DEFAULT 0 COMMENT 'Phân loại thực thể (0: Hàng hóa lưu kho, 1: Phí dịch vụ)',
    UnitID            CHAR(36)       NULL     COMMENT 'Liên kết đơn vị tính cơ sở (FK tới di_unit)',
    UnitName          VARCHAR(100)   NULL     COMMENT 'Snapshot tên đơn vị tính tại thời điểm chọn lưu',
    StockID           CHAR(36)       NULL     COMMENT 'Liên kết kho mặc định định tuyến (FK tới di_stock)',
    BuyPrice          DECIMAL(20,4)  NOT NULL DEFAULT 0.0000 COMMENT 'Giá vốn mua vào mặc định định cấu hình',
    SellPrice         DECIMAL(20,4)  NOT NULL DEFAULT 0.0000 COMMENT 'Giá bán niêm yết bán lẻ thương mại',
    MinimumStock      DECIMAL(20,4)  NOT NULL DEFAULT 0.0000 COMMENT 'Ngưỡng báo động tồn kho tối thiểu',
    Images            TEXT           NULL     COMMENT 'Chuỗi liên kết tập hợp ảnh sản phẩm (Dạng mảng JSON URL)',
    Status            TINYINT        NOT NULL DEFAULT 1      COMMENT 'Trạng thái (1: Đang kinh doanh, 0: Ngừng kinh doanh)',
    Description       TEXT           NULL     COMMENT 'Bài viết chi tiết thông số hàng hóa',
    
    -- [Dữ liệu kiểm toán - Audit]
    CreatedDate       DATETIME       NULL,
    CreatedBy         VARCHAR(50)    NULL,
    ModifiedDate      DATETIME       NULL,
    ModifiedBy        VARCHAR(50)    NULL,

    PRIMARY KEY (InventoryItemID),
    UNIQUE KEY uq_inventory_item_code (InventoryItemCode),
    
    CONSTRAINT fk_inventory_item_unit  FOREIGN KEY (UnitID)  REFERENCES di_unit(UnitID)   ON DELETE SET NULL,
    CONSTRAINT fk_inventory_item_stock FOREIGN KEY (StockID) REFERENCES di_stock(StockID) ON DELETE SET NULL,
    
    INDEX idx_item_unit_id  (UnitID),
    INDEX idx_item_stock_id (StockID),
    INDEX idx_item_status   (Status)
) COMMENT 'Danh mục dữ liệu quản lý thông tin các mặt hàng hóa thương mại';

-- =============================================================================
-- 7. APPEND: BẢNG ĐƠN VỊ CHUYỂN ĐỔI HÀNG HÓA (di_inventory_item_unit_convert)
-- Bảng quan hệ phụ thuộc cấu trúc Nhiều - Nhiều giữa Hàng hóa và Đơn vị quy đổi phụ.
-- =============================================================================
CREATE TABLE IF NOT EXISTS di_inventory_item_unit_convert (
    UnitConvertID            CHAR(36)       NOT NULL COMMENT 'Khóa chính (UUID)',
    InventoryItemID          CHAR(36)       NOT NULL COMMENT 'Mã liên kết hàng hóa (FK -> di_inventory_item)',
    UnitID                   CHAR(36)       NOT NULL COMMENT 'Mã liên kết đơn vị tính quy đổi (FK -> di_unit)',
    UnitName                 VARCHAR(20)    NULL     COMMENT 'Snapshot tên đơn vị chuyển đổi tại thời điểm gán',
    SortOrder                INT            NOT NULL DEFAULT 0 COMMENT 'Thứ tự ưu tiên sắp xếp hiển thị trên UI',
    ConvertRate              DECIMAL(24,10) NOT NULL COMMENT 'Tỷ lệ quy đổi đơn vị (Ví dụ: Thùng quy ra cái là 24)',
    ExchangeRateOperator     INT            NOT NULL DEFAULT 1 COMMENT 'Phép tính chuyển đổi (1: Phép nhân, 2: Phép chia)',
    ExchangeRateOperatorText VARCHAR(25)    DEFAULT 'Phép nhân' COMMENT 'Mô tả tên toán tử hiển thị trực quan',
    Description              VARCHAR(4000)  NULL     COMMENT 'Ghi chú diễn giải quy đổi đặc thù',
    
    -- [Dữ liệu kiểm toán - Audit]
    CreatedDate              DATETIME       NULL DEFAULT CURRENT_TIMESTAMP,
    CreatedBy                VARCHAR(50)    NULL,
    ModifiedDate             DATETIME       NULL ON UPDATE CURRENT_TIMESTAMP,
    ModifiedBy               VARCHAR(50)    NULL,

    PRIMARY KEY (UnitConvertID),
    UNIQUE KEY uq_item_unit (InventoryItemID, UnitID),
    
    -- Thiết lập các ràng buộc Khóa ngoại cascading đồng bộ dữ liệu khi xóa VTHH/Đơn vị tính gốc
    CONSTRAINT fk_unit_convert_item FOREIGN KEY (InventoryItemID) REFERENCES di_inventory_item(InventoryItemID) ON DELETE CASCADE,
    CONSTRAINT fk_unit_convert_unit FOREIGN KEY (UnitID)          REFERENCES di_unit(UnitID)           ON DELETE CASCADE,
    
    INDEX idx_uc_item_unit (InventoryItemID, UnitID)
) COMMENT = 'Bảng mapping đơn vị chuyển đổi với danh mục hàng hóa vật tư';