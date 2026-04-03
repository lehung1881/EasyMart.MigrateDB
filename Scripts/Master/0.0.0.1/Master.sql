-- =============================================
-- DROP TABLES (theo thứ tự ngược để tránh FK)
-- =============================================

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS user_tenant;
-- DROP TABLE IF EXISTS tenant_database;
DROP TABLE IF EXISTS tenant;
DROP TABLE IF EXISTS user_login_history;
DROP TABLE IF EXISTS refresh_token;
DROP TABLE IF EXISTS role_permission;
DROP TABLE IF EXISTS permission;
DROP TABLE IF EXISTS user_role;
DROP TABLE IF EXISTS msc_role;
DROP TABLE IF EXISTS user;

SET FOREIGN_KEY_CHECKS = 1;

-- =============================================
-- MASTER DATABASE - Authentication & Tenant
-- =============================================

-- ... (phần CREATE TABLE bên dưới giữ nguyên)

-- =============================================
-- MASTER DATABASE - Authentication & Tenant
-- =============================================

-- 1. Bảng người dùng
CREATE TABLE IF NOT EXISTS user (
    UserID              CHAR(36)     NOT NULL PRIMARY KEY DEFAULT (UUID()),
    Email               VARCHAR(256) NOT NULL UNIQUE,
    FullName            VARCHAR(255) NOT NULL,
    PasswordHash        VARCHAR(255) NOT NULL,
    PhoneNumber         VARCHAR(20)  NULL,
    AvatarUrl           VARCHAR(500) NULL,

    -- Trạng thái tài khoản
    IsActive            TINYINT(1)   NOT NULL DEFAULT 1,
    IsLocked            TINYINT(1)   NOT NULL DEFAULT 0,
    FailedLoginCount    INT          NOT NULL DEFAULT 0,

    -- Xác thực email
    IsEmailVerified     TINYINT(1)   NOT NULL DEFAULT 0,
    EmailVerifyToken    VARCHAR(255) NULL,
    EmailVerifyExpDate  DATETIME     NULL,

    -- Audit
    CreatedDate         DATETIME     NULL,
    ModifiedDate        DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP,
    CreatedBy           CHAR(36)     NULL,
    ModifiedBy          CHAR(36)     NULL,
    IsDeleted           TINYINT(1)   NOT NULL DEFAULT 0
);

-- =============================================

-- 2. Bảng vai trò
CREATE TABLE IF NOT EXISTS msc_role (
    RoleID      CHAR(36)     NOT NULL PRIMARY KEY DEFAULT (UUID()),
    RoleName    VARCHAR(100) NOT NULL UNIQUE,
    Description VARCHAR(500) NULL,
    CreatedDate DATETIME     NULL
);

-- Dữ liệu mặc định
INSERT IGNORE INTO msc_role (RoleID, RoleName, Description) VALUES
    (UUID(), 'Admin',   'Quản trị viên hệ thống'),
    (UUID(), 'Manager', 'Quản lý'),
    (UUID(), 'User',    'Người dùng thông thường');

-- =============================================

-- 3. Bảng gán vai trò cho người dùng
CREATE TABLE IF NOT EXISTS user_role (
    UserID       CHAR(36) NOT NULL,
    RoleID       CHAR(36) NOT NULL,
    AssignedDate DATETIME NULL,
    AssignedBy   CHAR(36) NULL,

    PRIMARY KEY (UserID, RoleID),
    CONSTRAINT fk_user_role_user FOREIGN KEY (UserID) REFERENCES user(UserID) ON DELETE CASCADE,
    CONSTRAINT fk_user_role_role FOREIGN KEY (RoleID) REFERENCES msc_role(RoleID) ON DELETE CASCADE
);

-- =============================================

-- 4. Bảng quyền hạn
CREATE TABLE IF NOT EXISTS permission (
    PermissionID   CHAR(36)     NOT NULL PRIMARY KEY DEFAULT (UUID()),
    PermissionName VARCHAR(100) NOT NULL UNIQUE,  -- 'product:read', 'order:write'
    Description    VARCHAR(500) NULL,
    Module         VARCHAR(100) NULL               -- 'Product', 'Order', 'User'
);

-- =============================================

-- 5. Bảng gán quyền cho vai trò
CREATE TABLE IF NOT EXISTS role_permission (
    RoleID       CHAR(36) NOT NULL,
    PermissionID CHAR(36) NOT NULL,

    PRIMARY KEY (RoleID, PermissionID),
    CONSTRAINT fk_role_permission_role       FOREIGN KEY (RoleID)       REFERENCES msc_role(RoleID)         ON DELETE CASCADE,
    CONSTRAINT fk_role_permission_permission FOREIGN KEY (PermissionID) REFERENCES permission(PermissionID) ON DELETE CASCADE
);

-- =============================================

-- 6. Bảng refresh token
CREATE TABLE IF NOT EXISTS refresh_token (
    RefreshTokenID CHAR(36)     NOT NULL PRIMARY KEY DEFAULT (UUID()),
    UserID         CHAR(36)     NOT NULL,
    Token          VARCHAR(500) NOT NULL UNIQUE,
    ExpiresDate    DATETIME     NULL,
    IsRevoked      TINYINT(1)   NOT NULL DEFAULT 0,
    CreatedDate    DATETIME     NULL,
    RevokedDate    DATETIME     NULL,

    CONSTRAINT fk_refresh_token_user FOREIGN KEY (UserID) REFERENCES user(UserID) ON DELETE CASCADE,
    INDEX idx_refresh_token_token   (Token),
    INDEX idx_refresh_token_user_id (UserID)
);

-- =============================================

-- 7. Bảng lịch sử đăng nhập
CREATE TABLE IF NOT EXISTS user_login_history (
    LoginHistoryID CHAR(36)     NOT NULL PRIMARY KEY DEFAULT (UUID()),
    UserID         CHAR(36)     NOT NULL,
    IpAddress      VARCHAR(45)  NULL,
    UserAgent      VARCHAR(500) NULL,
    IsSuccess      TINYINT(1)   NOT NULL DEFAULT 1,
    FailReason     VARCHAR(255) NULL,
    LoginDate      DATETIME     NULL,

    CONSTRAINT fk_login_history_user FOREIGN KEY (UserID) REFERENCES user(UserID) ON DELETE CASCADE,
    INDEX idx_login_history_user (UserID, LoginDate)
);

-- =============================================

-- 8. Bảng khách hàng (tenant)
CREATE TABLE IF NOT EXISTS tenant (
    TenantID     CHAR(36)     NOT NULL PRIMARY KEY,
    TenantCode   VARCHAR(50)  NOT NULL UNIQUE,
    TenantName   VARCHAR(255) NOT NULL,
    ContactEmail VARCHAR(256) NULL,
    ContactPhone VARCHAR(20)  NULL,

    -- Trạng thái
    IsActive     TINYINT(1)   NOT NULL DEFAULT 1,
    ExpiredDate  DATETIME     NULL,

    -- Audit
    CreatedDate  DATETIME     NULL,
    ModifiedDate DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP,
    IsDeleted    TINYINT(1)   NOT NULL DEFAULT 0
);

-- =============================================

-- 9. Bảng thông tin database của từng tenant
CREATE TABLE IF NOT EXISTS tenant_database (
    DatabaseID  CHAR(36)     NOT NULL PRIMARY KEY,
    TenantID    CHAR(36)     NULL,                  -- Không FK, chấp nhận dư thừa
    AppCode     VARCHAR(20)  NULL,
    Server      VARCHAR(50)  NULL,
    Port        INT          NULL                   COMMENT 'Cổng',
    `Database`  VARCHAR(50)  NULL,
    UserID      VARCHAR(50)  NULL,
    Password    VARCHAR(50)  NULL,
    VersionDB   VARCHAR(255) NULL                   COMMENT 'Phiên bản db hiện tại',
    Env         CHAR(20)     NOT NULL DEFAULT 'g2'  COMMENT 'Môi trường hiện tại của dữ liệu',
    Status      INT          NOT NULL DEFAULT 0     COMMENT 'Trạng thái: 0 - làm việc, 1 - không làm việc',
    CreatedDate DATETIME     NULL,

    INDEX idx_tenant_database_tenant_id (TenantID)
);

-- =============================================

-- 10. Bảng gán user vào tenant
CREATE TABLE IF NOT EXISTS user_tenant (
    UserID       CHAR(36) NOT NULL,
    TenantID     CHAR(36) NOT NULL,                  -- Không FK, chấp nhận dư thừa
    DatabaseID   CHAR(36) NOT NULL,                  -- Không FK, chấp nhận dư thừa
    AssignedDate DATETIME NULL,

    PRIMARY KEY (UserID, TenantID),
    CONSTRAINT fk_user_tenant_user FOREIGN KEY (UserID) REFERENCES user(UserID) ON DELETE CASCADE
);
