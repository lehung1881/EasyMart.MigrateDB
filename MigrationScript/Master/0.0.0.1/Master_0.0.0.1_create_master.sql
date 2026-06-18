-- =============================================================================
-- SCRIPT KHỞI TẠO CƠ SỞ DỮ LIỆU CENTRAL / MASTER (AUTHENTICATION & TENANT)
-- Dự án: Hệ thống quản lý chuỗi siêu thị EasyMart (Multi-Tenant)
-- Quy tắc đặt tên: 
--   - Bảng chính/Thực thể: Danh từ số ít (user, easymart)
--   - Bảng nhật ký/Lịch sử: Hậu tố _log (user_login_log)
--   - Bảng cấu hình: Hậu tố _config (easymart_db_config)
--   - Bảng trung gian (N-N): Hậu tố _assignment (user_easymart_assignment)
-- =============================================================================

-- =============================================================================
-- 0. XÓA CÁC BẢNG CŨ (DROP TABLES) - Chạy theo thứ tự ngược để tránh lỗi Khóa ngoại
-- =============================================================================
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS user_easymart_assignment;
DROP TABLE IF EXISTS easymart_db_config;
DROP TABLE IF EXISTS easymart;
DROP TABLE IF EXISTS user_login_log;
DROP TABLE IF EXISTS user_refresh_token;
DROP TABLE IF EXISTS user;

SET FOREIGN_KEY_CHECKS = 1;

-- =============================================================================
-- MASTER DATABASE - QUẢN LÝ TÀI KHOẢN & ĐĂNG NHẬP
-- =============================================================================

-- 1. BẢNG NGƯỜI DÙNG CHỦ CHỐT (user)
-- Lưu trữ thông tin tài khoản, trạng thái bảo mật và thông tin cá nhân cơ bản của User.
CREATE TABLE IF NOT EXISTS user (
    UserID             CHAR(36)     NOT NULL PRIMARY KEY DEFAULT (UUID()),
    Email              VARCHAR(256) NOT NULL UNIQUE,
    FullName           VARCHAR(255) NOT NULL,
    PasswordHash       VARCHAR(255) NOT NULL,
    PhoneNumber        VARCHAR(20)  NULL,
    AvatarUrl          VARCHAR(500) NULL,

    -- [Trạng thái tài khoản]
    IsActive           TINYINT(1)   NOT NULL DEFAULT 1  COMMENT '1: Đang hoạt động, 0: Bị khóa thủ công',
    IsLocked           TINYINT(1)   NOT NULL DEFAULT 0  COMMENT '1: Bị khóa tạm thời do nhập sai password',
    FailedLoginCount   INT          NOT NULL DEFAULT 0  COMMENT 'Số lần đăng nhập sai liên tiếp',

    -- [Xác thực Email đăng ký]
    IsEmailVerified    TINYINT(1)   NOT NULL DEFAULT 0  COMMENT '1: Đã verify email, 0: Chưa',
    EmailVerifyToken   VARCHAR(255) NULL                COMMENT 'Token gửi qua email để kích hoạt',
    EmailVerifyExpDate DATETIME     NULL                COMMENT 'Hạn dùng của Token kích hoạt',

    -- [Dữ liệu kiểm toán - Audit]
    CreatedDate        DATETIME     NULL,
    ModifiedDate       DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP,
    CreatedBy          CHAR(36)     NULL,
    ModifiedBy         CHAR(36)     NULL,
    IsDeleted          TINYINT(1)   NOT NULL DEFAULT 0  COMMENT 'Xóa mềm: 1 là đã xóa'
) COMMENT 'Bảng lưu trữ thông tin tài khoản người dùng trung tâm';


-- 2. BẢNG REFRESH TOKEN (user_refresh_token)
-- Phục vụ cho cơ chế JWT Authentication, giúp duy trì phiên đăng nhập mà không cần bắt user login lại liên tục.
CREATE TABLE IF NOT EXISTS user_refresh_token (
    RefreshTokenID     CHAR(36)     NOT NULL PRIMARY KEY DEFAULT (UUID()),
    UserID             CHAR(36)     NOT NULL            COMMENT 'Liên kết tới bảng user',
    Token              VARCHAR(500) NOT NULL UNIQUE     COMMENT 'Chuỗi Token ngẫu nhiên bảo mật',
    ExpiresDate        DATETIME     NULL                COMMENT 'Ngày hết hạn của token',
    IsRevoked          TINYINT(1)   NOT NULL DEFAULT 0  COMMENT '1: Token đã bị thu hồi/vô hiệu hóa sớm',
    CreatedDate        DATETIME     NULL,
    RevokedDate        DATETIME     NULL                COMMENT 'Thời điểm bị thu hồi (nếu có)',

    -- [Ràng buộc & Chỉ mục] Đã cập nhật theo tên bảng user_refresh_token
    CONSTRAINT fk_user_refresh_token_user FOREIGN KEY (UserID) REFERENCES user(UserID) ON DELETE CASCADE,
    INDEX idx_user_refresh_token_token   (Token),
    INDEX idx_user_refresh_token_user_id (UserID)
) COMMENT 'Quản lý danh sách Refresh Token của người dùng';


-- 3. BẢNG NHẬT KÝ ĐĂNG NHẬP (user_login_log)
-- Lưu lại lịch sử đăng nhập để phục vụ mục đích bảo mật, tracking IP lạ và tính toán số lần login sai.
CREATE TABLE IF NOT EXISTS user_login_log (
    LoginLogID         CHAR(36)     NOT NULL PRIMARY KEY DEFAULT (UUID()),
    UserID             CHAR(36)     NOT NULL            COMMENT 'Liên kết tới bảng user',
    IpAddress          VARCHAR(45)  NULL                COMMENT 'Địa chỉ IPv4 hoặc IPv6 của client',
    UserAgent          VARCHAR(500) NULL                COMMENT 'Thông tin trình duyệt/thiết bị đăng nhập',
    IsSuccess          TINYINT(1)   NOT NULL DEFAULT 1  COMMENT '1: Thành công, 0: Thất bại',
    FailReason         VARCHAR(255) NULL                COMMENT 'Lý do thất bại (Sai pass, tài khoản bị khóa...)',
    LoginDate          DATETIME     NULL,

    -- [Ràng buộc & Chỉ mục] Đã cập nhật theo tên bảng user_login_log
    CONSTRAINT fk_user_login_log_user FOREIGN KEY (UserID) REFERENCES user(UserID) ON DELETE CASCADE,
    INDEX idx_user_login_log_user_date (UserID, LoginDate)
) COMMENT 'Nhật ký ghi vết lịch sử đăng nhập của người dùng';


-- =============================================================================
-- MASTER DATABASE - QUẢN LÝ ĐƠN VỊ THÀNH VIÊN (TENANT - EASYMART)
-- =============================================================================

-- 4. BẢNG CÔNG TY / SIÊU THỊ THÀNH VIÊN (easymart)
-- Định danh các chi nhánh, siêu thị, hoặc công ty con chạy trên hệ thống nền tảng Multi-Tenant.
CREATE TABLE IF NOT EXISTS easymart (
    EasyMartID         CHAR(36)     NOT NULL PRIMARY KEY,
    EasyMartCode       VARCHAR(50)  NOT NULL UNIQUE     COMMENT 'Mã viết tắt của siêu thị (Ví dụ: EM_HN01)',
    EasyMartName       VARCHAR(255) NOT NULL            COMMENT 'Tên đầy đủ của siêu thị/chi nhánh',
    ContactEmail       VARCHAR(256) NULL,
    ContactPhone       VARCHAR(20)  NULL,

    -- [Trạng thái vận hành]
    IsActive           TINYINT(1)   NOT NULL DEFAULT 1  COMMENT '1: Đang hoạt động, 0: Tạm dừng kinh doanh',
    ExpiredDate        DATETIME     NULL                COMMENT 'Ngày hết hạn hợp đồng phần mềm của siêu thị',

    -- [Dữ liệu kiểm toán - Audit]
    CreatedDate        DATETIME     NULL,
    ModifiedDate       DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP,
    IsDeleted          TINYINT(1)   NOT NULL DEFAULT 0  COMMENT 'Xóa mềm siêu thị'
) COMMENT 'Danh mục các công ty, siêu thị thành viên trong chuỗi';


-- 5. BẢNG CẤU HÌNH DATABASE RIÊNG CỦA SIÊU THỊ (easymart_db_config)
-- Phục vụ kiến trúc Multi-Tenant dạng Isolated Database (Mỗi siêu thị dùng một DB vật lý độc lập).
CREATE TABLE IF NOT EXISTS easymart_db_config (
    DbConfigID         INT          NOT NULL AUTO_INCREMENT PRIMARY KEY,
    EasyMartID         CHAR(36)     NULL                COMMENT 'Định danh siêu thị (Không FK vật lý để tăng hiệu năng, quản lý logic qua code)',
    Server             VARCHAR(50)  NULL                COMMENT 'Địa chỉ IP hoặc Domain chứa Server DB',
    Port               INT          NULL                COMMENT 'Cổng kết nối DB Server (Ví dụ: 3306, 5432)',
    `Database`         VARCHAR(50)  NULL                COMMENT 'Tên cơ sở dữ liệu vật lý cụ thể',
    UserID             VARCHAR(50)  NULL                COMMENT 'Tài khoản kết nối DB (Đã mã hóa nếu cần)',
    Password           VARCHAR(50)  NULL                COMMENT 'Mật khẩu kết nối DB (Đã mã hóa)',
    VersionDB          VARCHAR(255) NULL                COMMENT 'Phiên bản cấu trúc (Migration Version) hiện tại của DB',
    Env                CHAR(20)     NOT NULL DEFAULT 'g2' COMMENT 'Môi trường dữ liệu (Ví dụ: dev, staging, production, g2)',
    Status             INT          NOT NULL DEFAULT 0  COMMENT 'Trạng thái hoạt động: 0 - Đang làm việc, 1 - Ngừng hoạt động',
    CreatedDate        DATETIME     NULL,

    -- [Chỉ mục] Đã cập nhật theo tên bảng easymart_db_config
    INDEX idx_em_db_config_easymart (EasyMartID)
) COMMENT 'Cấu hình thông tin kết nối Database vật lý độc lập cho từng siêu thị';


-- 6. BẢNG PHÂN CÔNG NGƯỜI DÙNG VÀO SIÊU THỊ (user_easymart_assignment)
-- Bảng quan hệ Nhiều - Nhiều (Many-to-Many). Xác định một Nhân viên/User được quyền truy cập vào những Siêu thị nào.
CREATE TABLE IF NOT EXISTS user_easymart_assignment (
    UserID             CHAR(36)     NOT NULL            COMMENT 'Liên kết tới bảng user',
    EasyMartID         CHAR(36)     NOT NULL            COMMENT 'Mã siêu thị được gán quyền (Quản lý logic qua code)',
    AssignedDate       DATETIME     NULL                COMMENT 'Thời điểm thực hiện phân công công việc',

    -- Khóa chính phức hợp để chặn dữ liệu trùng lặp
    PRIMARY KEY (UserID, EasyMartID),
    -- [Ràng buộc Khóa ngoại] Đã cập nhật theo tên bảng user_easymart_assignment
    CONSTRAINT fk_user_em_assignment_user FOREIGN KEY (UserID) REFERENCES user(UserID) ON DELETE CASCADE
) COMMENT 'Bảng trung gian phân công và phân quyền truy cập của Người dùng vào các Siêu thị';