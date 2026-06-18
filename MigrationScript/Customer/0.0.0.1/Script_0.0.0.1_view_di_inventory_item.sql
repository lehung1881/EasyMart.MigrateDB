-- =============================================================================
-- SCRIPT KHỞI TẠO VIEW: view_di_inventory_item
-- Mục đích: Đóng gói và chuẩn hóa dữ liệu danh mục hàng hóa vật tư (Inventory Item)
-- =============================================================================

DROP VIEW IF EXISTS view_di_inventory_item;

CREATE VIEW view_di_inventory_item AS
SELECT
    dii.InventoryItemID,
    dii.ReleaseMethod,
    dii.UnitID,
    dii.UnitName,
    dii.InventoryItemCode,
    dii.InventoryItemName,
    dii.InventoryItemType,
    dii.InventoryItemCategoryIDList,
    dii.InventoryItemCategoryCodeList,
    dii.InventoryItemCategoryNameList,
    dii.MaximumStock,
    dii.MinimumStock,
    dii.QuantityBalance,
    dii.WarrantyTimeUnit,
    dii.InventoryItemSource,
    dii.Description,
    dii.Images,
    dii.Inactive,
    dii.UnitList,
    dii.BuyPrice,
    dii.SellPrice,
    dii.BackEndFormula,
    dii.FrontEndFormula,
    dii.DICustomField1,
    dii.DICustomField2,
    dii.DICustomField3,
    dii.DICustomField4,
    dii.DICustomField5,
    dii.DICustomField6,
    dii.DICustomField7,
    dii.DICustomField8,
    dii.DICustomField9,
    dii.DICustomField10,
    dii.CreatedDate,
    dii.CreatedBy,
    dii.ModifiedDate,
    dii.ModifiedBy,
    dii.IsFollowSerialNumber,
    dii.IsAllowDuplicateSerialNumber,
    dii.WarrantyTime,
    dii.BaseOnFormula,
    dii.QuantityAvailable,
    dii.InventoryCombo
FROM
    di_inventory_item dii;