#!/usr/bin/env bash
# 幂等给 house_listing 增加多源/多期字段（MySQL 8.4 不支持 ADD COLUMN IF NOT EXISTS）
set -u
M="mysql -h127.0.0.1 -uhousing -phousing123"
add_col() {
  col="$1"; def="$2"
  n=$($M -N -B -e "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='housing' AND TABLE_NAME='house_listing' AND COLUMN_NAME='$col'" 2>/dev/null)
  if [ "$n" = "0" ]; then
    if $M housing -e "ALTER TABLE house_listing ADD COLUMN $col $def" 2>/dev/null; then
      echo "ADD $col OK"
    else
      echo "ADD $col FAILED (权限不足？请用 root 执行)"
    fi
  else
    echo "$col already exists"
  fi
}
add_col build_year "VARCHAR(8) NULL"
add_col crawl_date "VARCHAR(16) NULL"
add_col batch "VARCHAR(64) NULL"
add_col source_platform "VARCHAR(32) NULL"
add_col date_source "VARCHAR(16) NULL"
add_col area_source "VARCHAR(24) NULL"
echo "=== house_listing 列 ==="
$M -N -B housing -e "SHOW COLUMNS FROM house_listing" 2>/dev/null | awk '{print $1}' | tr '\n' ' '
echo ""
