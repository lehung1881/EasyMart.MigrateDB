-- DROP TABLE IF EXISTS sys_msc_user_role;
DROP TABLE IF EXISTS sys_msc_role_permission_mapping;
DROP TABLE IF EXISTS sys_msc_user;
DROP TABLE IF EXISTS sys_msc_role;

-- ============================================
-- BẢNG NGƯỜI DÙNG
-- ============================================

CREATE TABLE sys_msc_user (
    UserID              CHAR(36)        NOT NULL COMMENT 'Khóa chính bảng quản lý người dùng, khóa này là trường user_id bên AMIS',

    FullName            VARCHAR(255)    NULL COMMENT 'Tên đầy đủ người dùng',
    Email               VARCHAR(100)    NULL COMMENT 'Email người dùng',
    MobilePhone         VARCHAR(50)     NULL COMMENT 'Số điện thoại người dùng',
    AvatarUrl           VARCHAR(500)    NULL COMMENT 'Đường dẫn ảnh đại diện người dùng',
    Gender              TINYINT         NULL COMMENT 'Giới tính. 0: Nam, 1: Nữ, 2: Khác',
    Status              TINYINT         NOT NULL DEFAULT 0 COMMENT 'Trạng thái hoạt động người dùng. 1: Ngừng hoạt động, 0: Hoạt động, 2: Chờ xác nhận',

    RoleID              CHAR(36)        NULL COMMENT 'ID vai trò',
    RoleCode            VARCHAR(50)     NULL COMMENT 'Mã vai trò',
    RoleName            VARCHAR(255)    NULL COMMENT 'Tên vai trò',

    IsSystem            TINYINT(1)      NOT NULL DEFAULT 0 COMMENT '1: Người dùng ngầm định, 0: Người dùng tự thêm',

    CreatedBy           VARCHAR(255)    NULL COMMENT 'Người tạo',
    CreatedDate         DATETIME        NULL COMMENT 'Ngày tạo',

    ModifiedBy          VARCHAR(255)    NULL COMMENT 'Người sửa đổi',
    ModifiedDate        DATETIME        NULL COMMENT 'Ngày thay đổi',

    PRIMARY KEY (UserID)
)
COMMENT = 'Bảng quản lý người dùng';


-- ============================================
-- BẢNG VAI TRÒ
-- ============================================

CREATE TABLE sys_msc_role (
    RoleID          CHAR(36)        NOT NULL COMMENT 'Khóa chính của bảng',
    RoleCode        VARCHAR(50)     NULL COMMENT 'Mã vai trò',
    RoleName        VARCHAR(255)    NULL COMMENT 'Tên vai trò',
    Description     VARCHAR(255)    NULL COMMENT 'Diễn giải vai trò',

    IsSystem        TINYINT(1)      NOT NULL DEFAULT 0 COMMENT '1: Vai trò hệ thống, 0: Vai trò tự tạo',

    CreatedBy       VARCHAR(255)    NULL COMMENT 'Người tạo',
    CreatedDate     DATETIME        NULL COMMENT 'Ngày tạo',

    ModifiedBy      VARCHAR(255)    NULL COMMENT 'Người sửa đổi',
    ModifiedDate    DATETIME        NULL COMMENT 'Ngày thay đổi',

    PRIMARY KEY (RoleID)
)
COMMENT = 'Bảng vai trò';


-- ============================================
-- BẢNG MAPPING USER - ROLE
-- ============================================

-- CREATE TABLE sys_msc_user_role (
--     UserRoleID          CHAR(36)        NOT NULL COMMENT 'Khóa chính của bảng',

--     UserID              CHAR(36)        NOT NULL COMMENT 'Khóa ngoại liên kết bảng sys_msc_user',
--     RoleID              CHAR(36)        NOT NULL COMMENT 'Khóa ngoại liên kết bảng sys_msc_role',

--     PRIMARY KEY (UserRoleID),

--     UNIQUE KEY uq_sys_msc_user_role (
--         UserID,
--         RoleID
--     ),

--     INDEX ix_sys_msc_user_role_userid (UserID),
--     INDEX ix_sys_msc_user_role_roleid (RoleID),

--     CONSTRAINT fk_sysmscuserrole_userid
--         FOREIGN KEY (UserID)
--         REFERENCES sys_msc_user(UserID)
--         ON DELETE CASCADE,

--     CONSTRAINT fk_sysmscuserrole_roleid
--         FOREIGN KEY (RoleID)
--         REFERENCES sys_msc_role(RoleID)
--         ON DELETE CASCADE
-- )
-- COMMENT = 'Bảng mapping giữa người dùng và vai trò';


-- ============================================
-- BẢNG MAPPING ROLE - PERMISSION
-- ============================================

CREATE TABLE sys_msc_role_permission_mapping (
    ID                  CHAR(36)        NOT NULL COMMENT 'Khóa chính của bảng',

    RoleID              CHAR(36)        NOT NULL COMMENT 'Khóa ngoại của bảng sys_msc_role',

    SubSystemCode       VARCHAR(100)    NULL COMMENT 'Mã màn hình',
    ListPermission      JSON            NULL COMMENT 'Danh sách các quyền ở màn hình này',

    CreatedBy           VARCHAR(255)    NULL COMMENT 'Người tạo',
    CreatedDate         DATETIME        NULL COMMENT 'Ngày tạo',

    ModifiedBy          VARCHAR(255)    NULL COMMENT 'Người sửa đổi',
    ModifiedDate        DATETIME        NULL COMMENT 'Ngày thay đổi',

    PRIMARY KEY (ID),

    INDEX ix_sys_msc_role_permission_mapping_roleid (RoleID),

    CONSTRAINT fk_sysmscrolepermissionmapping_roleid
        FOREIGN KEY (RoleID)
        REFERENCES sys_msc_role(RoleID)
        ON DELETE CASCADE
)
COMMENT = 'Bảng mapping giữa vai trò và quyền';

-- Insert quyền ngầm định quản trị viên
delete from sys_msc_role where RoleID = '53471ada-b4ca-4326-aad1-c32869287626';
insert into sys_msc_role (
	RoleID,
	RoleCode,
	RoleName,
	Description,
	IsSystem,
	CreatedBy,
	CreatedDate,
	ModifiedBy,
	ModifiedDate
)
values(
	'53471ada-b4ca-4326-aad1-c32869287626',
	'Admin',
	'Quản trị ứng dụng',
	'Quản trị viên của ứng dụng Easy Mart',
	1,
	'EasyMart',
	now(),
	'EasyMart',
	now()
);

INSERT INTO sys_msc_role_permission_mapping (
    ID,
    RoleID,
    SubSystemCode,
    ListPermission,
    CreatedBy,
    CreatedDate,
    ModifiedBy,
    ModifiedDate
)
VALUES
(
    UUID(),
    '53471ada-b4ca-4326-aad1-c32869287626',
    'SAOrder',
    '{"View":true,"Add":true,"Edit":true,"Delete":true,"Export":true}',
    'EasyMart',
    NOW(),
    'EasyMart',
    NOW()
),
(
    UUID(),
    '53471ada-b4ca-4326-aad1-c32869287626',
    'DIInventoryItem',
    '{"View":true,"Add":true,"Edit":true,"Delete":true,"Export":true}',
    'EasyMart',
    NOW(),
    'EasyMart',
    NOW()
),
(
    UUID(),
    '53471ada-b4ca-4326-aad1-c32869287626',
    'DICustomer',
    '{"View":true,"Add":true,"Edit":true,"Delete":true,"Export":true}',
    'EasyMart',
    NOW(),
    'EasyMart',
    NOW()
),
(
    UUID(),
    '53471ada-b4ca-4326-aad1-c32869287626',
    'DISupplier',
    '{"View":true,"Add":true,"Edit":true,"Delete":true,"Export":true}',
    'EasyMart',
    NOW(),
    'EasyMart',
    NOW()
),
(
    UUID(),
    '53471ada-b4ca-4326-aad1-c32869287626',
    'DIStock',
    '{"View":true,"Add":true,"Edit":true,"Delete":true,"Export":true}',
    'EasyMart',
    NOW(),
    'EasyMart',
    NOW()
);