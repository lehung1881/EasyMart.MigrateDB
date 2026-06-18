# 🗄️ Kiến trúc Master Database - EasyMart

## 1. Tổng quan

Hệ thống EasyMart được thiết kế theo mô hình Multi-Tenant, trong đó một Master Database trung tâm chịu trách nhiệm quản lý toàn bộ thông tin xác thực (Authentication), phân quyền (Authorization) và danh sách khách hàng (Tenant). Mỗi khách hàng sẽ có một database riêng biệt để lưu trữ dữ liệu nghiệp vụ.

- **DatabaseID của Master DB:** `Guid.Empty` (tức `Constant.MasterDbID`)
- **DatabaseID của từng Khách hàng:** Lấy từ bảng `tenant_database` hoặc `JWT Claims`

## 2. Kiến trúc tổng thể

Master Database hoạt động như một trung tâm quản lý, chứa các thông tin chung về người dùng, vai trò, quyền hạn và danh sách khách hàng (tenant). Nó cấp quyền truy cập và quản lý các database riêng biệt của từng khách hàng, nơi lưu trữ dữ liệu nghiệp vụ cụ thể.

**Các bảng chính trong Master Database:**

- `user`: Thông tin tài khoản người dùng
- `msc_role` / `user_role`: Định nghĩa vai trò và gán vai trò cho người dùng
- `permission` / `role_permission`: Định nghĩa quyền hạn và gán quyền hạn cho vai trò
- `refresh_token`: Quản lý JWT Refresh Token
- `user_login_history`: Lưu trữ lịch sử đăng nhập của người dùng
- `tenant`: Thông tin khách hàng
- `tenant_database`: Thông tin kết nối database của từng khách hàng
- `user_tenant`: Gán người dùng vào khách hàng

## 3. Sơ đồ quan hệ (ERD)

Dưới đây là mô tả các mối quan hệ chính giữa các bảng trong Master Database:

- `user` (1) ──────────────────── (N) `refresh_token`
- `user` (1) ──────────────────── (N) `user_login_history`
- `user` (1) ──────────────────── (N) `user_role` ──── (1) `msc_role`
- `user` (1) ──────────────────── (N) `user_tenant`
- `msc_role` (1) ──────────────────── (N) `role_permission` ── (1) `permission`
- `tenant` (1) ─────────────────── (N) `tenant_database` [không FK]
- `tenant` (1) ─────────────────── (N) `user_tenant` [không FK]

> **Lưu ý:** Các bảng `tenant_database` và `user_tenant` không có ràng buộc khóa ngoại (FK) với bảng `tenant` để chấp nhận dư thừa dữ liệu và tăng tính linh hoạt trong thiết kế hệ thống.

## 4. Chi tiết các bảng

### 4.1 Bảng `user` - Thông tin tài khoản người dùng

| Cột                | Kiểu dữ liệu   | Ràng buộc                               | Mô tả                          |
| :----------------- | :------------- | :-------------------------------------- | :----------------------------- |
| `UserID`           | `CHAR(36)`     | `PK`, `DEFAULT UUID()`                  | Khóa chính                     |
| `Email`            | `VARCHAR(256)` | `NOT NULL`, `UNIQUE`                    | Email đăng nhập                |
| `FullName`         | `VARCHAR(255)` | `NOT NULL`                              | Họ và tên                      |
| `PasswordHash`     | `VARCHAR(255)` | `NOT NULL`                              | Mật khẩu mã hóa BCrypt         |
| `PhoneNumber`      | `VARCHAR(20)`  | `NULL`                                  | Số điện thoại                  |
| `AvatarUrl`        | `VARCHAR(500)` | `NULL`                                  | Đường dẫn ảnh đại diện         |
| `IsActive`         | `TINYINT(1)`   | `NOT NULL`, `DEFAULT 1`                 | Trạng thái kích hoạt           |
| `IsLocked`         | `TINYINT(1)`   | `NOT NULL`, `DEFAULT 0`                 | Trạng thái khóa tài khoản      |
| `FailedLoginCount` | `INT`          | `NOT NULL`, `DEFAULT 0`                 | Số lần đăng nhập sai liên tiếp |
| `IsEmailVerified`  | `TINYINT(1)`   | `NOT NULL`, `DEFAULT 0`                 | Đã xác thực email chưa         |
| `EmailVerifyToken` | `VARCHAR(255)` | `NULL`                                  | Token xác thực email           |
| `EmailVerifyExpAt` | `DATETIME`     | `NULL`                                  | Thời hạn token xác thực        |
| `CreatedDate`      | `DATETIME`     | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Thời điểm tạo                  |
| `ModifiedDate`     | `DATETIME`     | `NULL`, `ON UPDATE CURRENT_TIMESTAMP`   | Thời điểm cập nhật             |
| `CreatedBy`        | `CHAR(36)`     | `NULL`                                  | Người tạo                      |
| `UpdatedBy`        | `CHAR(36)`     | `NULL`                                  | Người cập nhật                 |
| `IsDeleted`        | `TINYINT(1)`   | `NOT NULL`, `DEFAULT 0`                 | Soft delete                    |

> **Lưu ý bảo mật:** Tài khoản bị khóa tự động sau 5 lần đăng nhập sai liên tiếp. `PasswordHash` luôn được mã hóa bằng BCrypt, không bao giờ lưu plain text.

### 4.2 Bảng `msc_role` - Vai trò

| Cột           | Kiểu dữ liệu   | Ràng buộc                               | Mô tả         |
| :------------ | :------------- | :-------------------------------------- | :------------ |
| `RoleID`      | `CHAR(36)`     | `PK`, `DEFAULT UUID()`                  | Khóa chính    |
| `RoleName`    | `VARCHAR(100)` | `NOT NULL`, `UNIQUE`                    | Tên vai trò   |
| `Description` | `VARCHAR(500)` | `NULL`                                  | Mô tả vai trò |
| `CreatedDate` | `DATETIME`     | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Thời điểm tạo |

**Dữ liệu mặc định:**

- `Admin` - Quản trị viên hệ thống
- `Manager` - Quản lý
- `User` - Người dùng thông thường

### 4.3 Bảng `user_role` - Gán vai trò cho người dùng

| Cột          | Kiểu dữ liệu | Ràng buộc                               | Mô tả               |
| :----------- | :----------- | :-------------------------------------- | :------------------ |
| `UserID`     | `CHAR(36)`   | `PK`, `FK → user.UserID`                | ID người dùng       |
| `RoleID`     | `CHAR(36)`   | `PK`, `FK → msc_role.RoleID`            | ID vai trò          |
| `AssignedAt` | `DATETIME`   | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Thời điểm gán       |
| `AssignedBy` | `CHAR(36)`   | `NULL`                                  | Người thực hiện gán |

Một `user` có thể có nhiều `role` (quan hệ N-N).

### 4.4 Bảng `permission` - Quyền hạn

| Cột              | Kiểu dữ liệu   | Ràng buộc              | Mô tả                              |
| :--------------- | :------------- | :--------------------- | :--------------------------------- |
| `PermissionID`   | `CHAR(36)`     | `PK`, `DEFAULT UUID()` | Khóa chính                         |
| `PermissionName` | `VARCHAR(100)` | `NOT NULL`, `UNIQUE`   | Tên quyền (vd: `product:read`)     |
| `Description`    | `VARCHAR(500)` | `NULL`                 | Mô tả quyền                        |
| `Module`         | `VARCHAR(100)` | `NULL`                 | Module tương ứng (Product, Order…) |

**Quy ước đặt tên quyền:** `<module>:<action>` - Ví dụ: `product:read`, `order:write`, `user:delete`

### 4.5 Bảng `role_permission` - Gán quyền cho vai trò

| Cột            | Kiểu dữ liệu | Ràng buộc                            | Mô tả        |
| :------------- | :----------- | :----------------------------------- | :----------- |
| `RoleID`       | `CHAR(36)`   | `PK`, `FK → msc_role.RoleID`         | ID vai trò   |
| `PermissionID` | `CHAR(36)`   | `PK`, `FK → permission.PermissionID` | ID quyền hạn |

### 4.6 Bảng `refresh_token` - JWT Refresh Token

| Cột              | Kiểu dữ liệu   | Ràng buộc                               | Mô tả                            |
| :--------------- | :------------- | :-------------------------------------- | :------------------------------- |
| `RefreshTokenID` | `CHAR(36)`     | `PK`, `DEFAULT UUID()`                  | Khóa chính                       |
| `UserID`         | `CHAR(36)`     | `NOT NULL`, `FK → user.UserID`          | ID người dùng                    |
| `Token`          | `VARCHAR(500)` | `NOT NULL`, `UNIQUE`                    | Chuỗi token ngẫu nhiên           |
| `ExpiresDate`    | `DATETIME`     | `NOT NULL`                              | Thời hạn token (mặc định 7 ngày) |
| `IsRevoked`      | `TINYINT(1)`   | `NOT NULL`, `DEFAULT 0`                 | Đã thu hồi chưa                  |
| `CreatedDate`    | `DATETIME`     | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Thời điểm tạo                    |
| `RevokedAt`      | `DATETIME`     | `NULL`                                  | Thời điểm thu hồi                |

> **Cơ chế Token Rotation:** Mỗi lần đăng nhập, toàn bộ token cũ của user bị thu hồi (`IsRevoked = 1`) trước khi tạo token mới.

### 4.7 Bảng `user_login_history` - Lịch sử đăng nhập

| Cột              | Kiểu dữ liệu   | Ràng buộc                               | Mô tả                          |
| :--------------- | :------------- | :-------------------------------------- | :----------------------------- |
| `LoginHistoryID` | `CHAR(36)`     | `PK`, `DEFAULT UUID()`                  | Khóa chính                     |
| `UserID`         | `CHAR(36)`     | `NOT NULL`, `FK → user.UserID`          | ID người dùng                  |
| `IpAddress`      | `VARCHAR(45)`  | `NULL`                                  | Địa chỉ IP (hỗ trợ IPv6)       |
| `UserAgent`      | `VARCHAR(500)` | `NULL`                                  | Thông tin trình duyệt/thiết bị |
| `IsSuccess`      | `TINYINT(1)`   | `NOT NULL`, `DEFAULT 1`                 | Đăng nhập thành công hay không |
| `FailReason`     | `VARCHAR(255)` | `NULL`                                  | Lý do thất bại (nếu có)        |
| `LoginAt`        | `DATETIME`     | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Thời điểm đăng nhập            |

Dùng để audit và phát hiện đăng nhập bất thường (đăng nhập từ IP lạ, nhiều lần thất bại…).

### 4.8 Bảng `tenant` - Thông tin khách hàng

| Cột            | Kiểu dữ liệu   | Ràng buộc                               | Mô tả                            |
| :------------- | :------------- | :-------------------------------------- | :------------------------------- |
| `TenantID`     | `CHAR(36)`     | `PK`                                    | Khóa chính                       |
| `TenantCode`   | `VARCHAR(50)`  | `NOT NULL`, `UNIQUE`                    | Mã định danh KH (vd: `CUST_001`) |
| `TenantName`   | `VARCHAR(255)` | `NOT NULL`                              | Tên khách hàng                   |
| `ContactEmail` | `VARCHAR(256)` | `NULL`                                  | Email liên hệ                    |
| `ContactPhone` | `VARCHAR(20)`  | `NULL`                                  | Số điện thoại liên hệ            |
| `IsActive`     | `TINYINT(1)`   | `NOT NULL`, `DEFAULT 1`                 | Trạng thái hoạt động             |
| `ExpiredDate`  | `DATETIME`     | `NULL`                                  | Ngày hết hạn license             |
| `CreatedDate`  | `DATETIME`     | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Thời điểm tạo                    |
| `ModifiedDate` | `DATETIME`     | `NULL`, `ON UPDATE CURRENT_TIMESTAMP`   | Thời điểm cập nhật               |
| `IsDeleted`    | `TINYINT(1)`   | `NOT NULL`, `DEFAULT 0`                 | Soft delete                      |

### 4.9 Bảng `tenant_database` - Thông tin kết nối DB của từng KH

| Cột           | Kiểu dữ liệu   | Ràng buộc                  | Mô tả                             |
| :------------ | :------------- | :------------------------- | :-------------------------------- |
| `DatabaseID`  | `CHAR(36)`     | `PK`                       | Guid dùng trong `IMySQLService`   |
| `TenantID`    | `CHAR(36)`     | `NULL` (không FK)          | ID khách hàng - chấp nhận dư thừa |
| `AppCode`     | `VARCHAR(20)`  | `NULL`                     | Mã ứng dụng                       |
| `Server`      | `VARCHAR(50)`  | `NULL`                     | Địa chỉ host MySQL                |
| `Port`        | `INT`          | `NULL`                     | Cổng kết nối                      |
| `Database`    | `VARCHAR(50)`  | `NULL`                     | Tên database                      |
| `UserID`      | `VARCHAR(50)`  | `NULL`                     | Tên đăng nhập DB                  |
| `Password`    | `VARCHAR(50)`  | `NULL`                     | Mật khẩu DB (nên mã hóa AES)      |
| `VersionDB`   | `VARCHAR(255)` | `NULL`                     | Phiên bản DB hiện tại             |
| `Env`         | `CHAR(20)`     | `NOT NULL`, `DEFAULT 'g2'` | Môi trường (g2, staging, prod…)   |
| `Status`      | `INT`          | `NOT NULL`, `DEFAULT 0`    | 0: làm việc, 1: không làm việc    |
| `CreatedDate` | `DATETIME`     | `NULL`                     | Thời điểm tạo                     |

> **Bảo mật:** Cột `Password` nên được mã hóa AES trước khi lưu vào DB. Không lưu plain text.

### 4.10 Bảng `user_tenant` - Gán user vào tenant

| Cột          | Kiểu dữ liệu | Ràng buộc                               | Mô tả                                |
| :----------- | :----------- | :-------------------------------------- | :----------------------------------- |
| `UserID`     | `CHAR(36)`   | `PK`, `FK → user.UserID`                | ID người dùng                        |
| `TenantID`   | `CHAR(36)`   | `PK` (không FK)                         | ID khách hàng - chấp nhận dư thừa    |
| `DatabaseID` | `CHAR(36)`   | `NOT NULL` (không FK)                   | DatabaseID của tenant dùng trong JWT |
| `AssignedAt` | `DATETIME`   | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Thời điểm gán                        |

Một `user` có thể thuộc nhiều `tenant`. `DatabaseID` được đưa vào `JWT Claims` để middleware định tuyến đúng database khi gọi API nghiệp vụ.

## 5. Quy ước đặt tên

| Thành phần     | Quy ước                                | Ví dụ                                          |
| :------------- | :------------------------------------- | :--------------------------------------------- |
| Tên bảng       | `snake_case`                           | `user`, `user_role`, `tenant_database`         |
| Tên cột        | `PascalCase`                           | `UserID`, `FullName`, `CreatedDate`            |
| Khóa chính     | `<TênBảng>ID`                          | `UserID`, `RoleID`, `TenantID`                 |
| Khóa ngoại     | Trùng tên với PK bảng tham chiếu       | `UserID`, `TenantID`                           |
| Tên constraint | `snake_case` với prefix `fk_` / `idx_` | `fk_user_role_user`, `idx_refresh_token_token` |
