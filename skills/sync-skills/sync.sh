#!/bin/bash

set -euo pipefail

# ============================================
# 配置常量
# ============================================
PLUGINS_CACHE="${HOME}/.claude/plugins/cache"
TARGET_DIR="${HOME}/.agents/skills"

# ============================================
# 颜色定义
# ============================================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ============================================
# 全局状态
# ============================================
DRY_RUN=false
VERBOSE=false
QUIET=false
AUTO_YES=false
UPDATE_MODE=false
CLEANUP_ANOMALIES=false

VERIFY_MODE=false

SYNCED_COUNT=0
SKIPPED_COUNT=0
ERROR_COUNT=0
WARNING_COUNT=0

# 临时文件
TMP_DIR=$(mktemp -d 2>/dev/null || mkdir -p /tmp/sync-skills-$$)
SKILL_LIST="${TMP_DIR}/skills.txt"
SOURCE_MAP="${TMP_DIR}/source_map.txt"
TARGET_MAP="${TMP_DIR}/target_map.txt"

# 清理函数
cleanup() {
  rm -rf "$TMP_DIR" 2>/dev/null || true
}
trap cleanup EXIT

# ============================================
# 辅助函数
# ============================================
log_info()    { echo -e "${BLUE}[📋]${NC} $*"; }
log_success() { echo -e "${GREEN}[✅]${NC} $*"; }
log_warn()    { echo -e "${YELLOW}[⚠️]${NC} $*"; WARNING_COUNT=$((WARNING_COUNT + 1)); }
log_error()   { echo -e "${RED}[❌]${NC} $*"; ERROR_COUNT=$((ERROR_COUNT + 1)); }
log_verbose() { if [ "$VERBOSE" = true ]; then echo -e "${CYAN}[🔍]${NC} $*"; fi }
log_dry()     { echo -e "${YELLOW}[💾]${NC} $*"; }

confirm() {
  if [ "$AUTO_YES" = true ]; then
    return 0
  fi

  read -p "$* [y/N] " response
  case "$response" in
    [yY]|[yY][eE][sS]) return 0 ;;
    *) return 1 ;;
  esac
}

# ============================================
# 版本解析与比较
# ============================================
extract_version() {
  local path="$1"
  local version=$(echo "$path" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+|[0-9]+\.[0-9]+' | head -1)
  if [ -z "$version" ]; then
    echo "0.0.0"
  else
    echo "$version"
  fi
}

select_best_version() {
  local skill_name="$1"
  local best_path=""
  local best_version="0.0.0"

  while IFS= read -r path; do
    if [ -d "$path" ]; then
      local version=$(extract_version "$path")
      log_verbose "检查 $skill_name: $path (版本: $version)"

      # 比较版本（使用 sort -V）
      if [ "$(printf '%s\n' "$best_version" "$version" | sort -V | tail -n1)" = "$version" ]; then
        best_path="$path"
        best_version="$version"
      fi
    fi
  done < <(find "$PLUGINS_CACHE" -type d -name "$skill_name" 2>/dev/null)

  echo "$best_path"
}

# ============================================
# 目录准备
# ============================================
ensure_dirs() {
  if [ ! -d "$TARGET_DIR" ]; then
    mkdir -p "$TARGET_DIR"
    log_info "创建目录: $TARGET_DIR"
  fi
}

# ============================================
# 扫描功能
# ============================================
scan_source_skills() {
  log_info "正在扫描 $PLUGINS_CACHE 中的 skills..."

  # 清空映射文件
  > "$SOURCE_MAP"

  # 收集所有唯一的 skill 名称
  find "$PLUGINS_CACHE" -type d -name "skills" -exec find {} -maxdepth 1 -mindepth 1 -type d \; 2>/dev/null | \
    xargs -I {} basename {} | sort -u | while read -r skill_name; do
      local best_path=$(select_best_version "$skill_name")
      if [ -n "$best_path" ]; then
        echo "$skill_name|$best_path" >> "$SOURCE_MAP"
        echo "$skill_name -> $best_path"
      else
        log_warn "未找到 skill: $skill_name"
      fi
    done | sort
}

get_all_source_skills() {
  cat "$SOURCE_MAP" 2>/dev/null || echo ""
}

# ============================================
# 收集目标目录中已存在的技能
# ============================================
collect_target_skills() {
  local output_file="$1"

  > "$output_file"

  find "$TARGET_DIR" -maxdepth 1 -mindepth 1 -type d 2>/dev/null | while read -r dir; do
    local skill_name=$(basename "$dir")
    echo "$skill_name|$dir" >> "$output_file"
  done
}

# ============================================
# 异常目录清理
# ============================================
cleanup_anomalies() {
  log_info "扫描异常命名目录..."
  echo ""

  local anomalies=()

  while IFS= read -r entry; do
    local name=$(basename "$entry")
    if [[ "$name" == -Users-* ]] || [[ "$name" == *--* ]] || [[ "$name" =~ ^[0-9]+$ ]]; then
      anomalies+=("$entry")
    fi
  done < <(find "$TARGET_DIR" -maxdepth 1 -mindepth 1 2>/dev/null)

  if [ ${#anomalies[@]} -eq 0 ]; then
    log_success "未发现异常命名目录"
    return 0
  fi

  log_warn "发现 ${#anomalies[@]} 个异常命名目录/文件:"
  for anomaly in "${anomalies[@]}"; do
    echo "  - $anomaly"
  done

  if confirm "是否删除这些异常目录？"; then
    for anomaly in "${anomalies[@]}"; do
      if [ "$DRY_RUN" = true ]; then
        log_dry "将删除: $anomaly"
      else
        rm -rf "$anomaly"
        log_success "已删除: $anomaly"
      fi
    done
  fi
}

# ============================================
# 复制单个 skill
# ============================================
copy_skill() {
  local skill_name="$1"
  local source_path="$2"
  local target_path="$TARGET_DIR/$skill_name"

  if [ "$DRY_RUN" = true ]; then
    if [ -d "$target_path" ]; then
      log_dry "将更新: $skill_name -> $source_path"
    else
      log_dry "将创建: $skill_name -> $source_path"
    fi
    return 0
  fi

  if [ -d "$target_path" ]; then
    # 更新已有目录：使用 rsync 增量同步（保留属性，删除多余文件）
    if command -v rsync &>/dev/null; then
      rsync -a --delete "$source_path/" "$target_path/"
    else
      # 降级到 cp: 先删除再复制
      rm -rf "$target_path"
      cp -a "$source_path" "$target_path"
    fi
    log_success "已更新: $skill_name"
  else
    # 新增目录
    cp -a "$source_path" "$target_path"
    log_success "已同步: $skill_name"
  fi

  SYNCED_COUNT=$((SYNCED_COUNT + 1))
}

# ============================================
# 核心同步功能
# ============================================
sync_all_skills() {
  log_info "开始同步 skills..."

  ensure_dirs

  # 构建目标目录映射
  build_target_map() {
    > "$TARGET_MAP"
    while IFS= read -r dir; do
      local name=$(basename "$dir")
      echo "$name|$dir" >> "$TARGET_MAP"
    done < <(find "$TARGET_DIR" -maxdepth 1 -mindepth 1 -type d 2>/dev/null)
  }
  build_target_map

  # 统计
  local total=$(wc -l < "$SOURCE_MAP" | tr -d ' ')
  local to_sync=0
  local skipped=0

  log_info "扫描完成: 发现 $total 个 skills"

  # 确定需要同步的 skills
  echo ""
  echo "=== 同步计划 ==="

  local source_entries=()
  while IFS='|' read -r skill_name source_path; do
    [ -z "$skill_name" ] && continue
    source_entries+=("$skill_name|$source_path")
  done < "$SOURCE_MAP"

  for entry in "${source_entries[@]}"; do
    IFS='|' read -r skill_name source_path <<< "$entry"

    # 检查目标是否已存在
    if [ -d "$TARGET_DIR/$skill_name" ]; then
      # 检查是否是最新版本（通过比较内容差异）
      if command -v rsync &>/dev/null; then
        # rsync --dry-run 可检测是否有变化
        if rsync -a --delete --dry-run "$source_path/" "$TARGET_DIR/$skill_name/" 2>/dev/null | grep -q .; then
          if [ "$UPDATE_MODE" = true ]; then
            log_info "$skill_name 需要更新"
            to_sync=$((to_sync + 1))
          else
            log_verbose "$skill_name 内容可能不一致 (使用 --update 更新)"
            skipped=$((skipped + 1))
          fi
        else
          log_verbose "✓ $skill_name 已是最新"
          skipped=$((skipped + 1))
        fi
      else
        # 无法使用 rsync 检测，默认标记为已存在
        log_verbose "✓ $skill_name 已存在"
        skipped=$((skipped + 1))
      fi
    else
      log_verbose "+ $skill_name 待同步 (新技能)"
      to_sync=$((to_sync + 1))
    fi
  done

  echo ""
  log_info "计划: 同步 $to_sync 个 skills, 跳过 $skipped 个"

  if [ $to_sync -eq 0 ]; then
    log_success "所有 skills 已是最新版本"
    return 0
  fi

  if ! confirm "是否继续执行同步？"; then
    log_info "操作已取消"
    return 0
  fi

  # 执行同步
  echo ""
  log_info "开始执行同步..."

  for entry in "${source_entries[@]}"; do
    IFS='|' read -r skill_name source_path <<< "$entry"
    local target_path="$TARGET_DIR/$skill_name"

    # 检查是否需要同步
    if [ -d "$target_path" ]; then
      if command -v rsync &>/dev/null; then
        if ! rsync -a --delete --dry-run "$source_path/" "$target_path/" 2>/dev/null | grep -q .; then
          continue  # 无变化，跳过
        fi
      else
        # 无 rsync 时，如果 UPDATE_MODE 未开启且目录已存在，跳过
        if [ "$UPDATE_MODE" != true ]; then
          continue
        fi
      fi
    fi

    copy_skill "$skill_name" "$source_path"
  done
}

# ============================================
# 验证功能（目录模式）
# ============================================
verify_skills() {
  log_info "验证 skills 完整性"
  echo ""

  local total=0
  local valid=0
  local missing=0
  local out_of_date=0

  echo "=== $TARGET_DIR ==="

  while IFS='|' read -r skill_name source_path; do
    [ -z "$skill_name" ] && continue
    total=$((total + 1))
    local target_path="$TARGET_DIR/$skill_name"

    if [ ! -d "$target_path" ]; then
      log_error "$skill_name (缺失) -> 应在 $target_path"
      missing=$((missing + 1))
      continue
    fi

    # 检测内容是否有差异
    if command -v rsync &>/dev/null; then
      if rsync -a --delete --dry-run "$source_path/" "$target_path/" 2>/dev/null | grep -q .; then
        log_warn "$skill_name (内容不一致)"
        out_of_date=$((out_of_date + 1))
      else
        log_success "$skill_name"
        valid=$((valid + 1))
      fi
    else
      log_success "$skill_name (已存在)"
      valid=$((valid + 1))
    fi
  done < "$SOURCE_MAP"

  echo ""

  echo "=== 验证摘要 ==="
  echo "总计检查: $total 个技能"
  echo -e "${GREEN}✅ 有效: $valid${NC}"
  echo -e "${YELLOW}⚠️  需更新: $out_of_date${NC}"
  echo -e "${RED}❌ 缺失: $missing${NC}"
}

# ============================================
# 报告生成
# ============================================
generate_report() {
  if [ "$QUIET" = true ]; then
    return 0
  fi

  echo ""
  echo "========================================"
  echo "   同步操作完成"
  echo "========================================"
  echo ""

  local target_count=$(find "$TARGET_DIR" -maxdepth 1 -mindepth 1 2>/dev/null | wc -l | tr -d ' ')

  printf "%-30s %8s\n" "$TARGET_DIR 总数:" "$target_count"

  if [ "$DRY_RUN" = false ]; then
    printf "%-30s %8s\n" "本次同步:" "$SYNCED_COUNT"
  fi

  printf "%-30s %8s\n" "跳过:" "$SKIPPED_COUNT"
  printf "%-30s %8s\n" "警告:" "$WARNING_COUNT"
  printf "%-30s %8s\n" "错误:" "$ERROR_COUNT"

  echo ""
}

# ============================================
# 参数解析
# ============================================
parse_args() {
  while [[ $# -gt 0 ]]; do
    case $1 in
      -n|--dry-run) DRY_RUN=true ;;
      -v|--verbose) VERBOSE=true ;;
      -q|--quiet) QUIET=true ;;
      -y|--yes) AUTO_YES=true ;;
      --update) UPDATE_MODE=true ;;
      --verify) VERIFY_MODE=true ;;
      --cleanup-anomalies) CLEANUP_ANOMALIES=true ;;
      -h|--help)
        cat << HELP
$(basename "$0") - 同步 Claude Skills 到 ~/.agents/skills（直接复制模式）

用法: $(basename "$0") [选项]

选项:
  -n, --dry-run           预览操作，不实际执行
  -v, --verbose           显示详细输出
  -q, --quiet             仅显示错误和摘要
  -y, --yes               自动确认所有询问
  --update                更新已有技能到最新版本
  --verify                验证所有技能的有效性
  --cleanup-anomalies     清理异常命名的目录
  -h, --help              显示此帮助信息

示例:
  $(basename "$0")                    # 同步缺失的 skills
  $(basename "$0") --dry-run -v      # 预览并显示详情
  $(basename "$0") --update --verify # 更新并验证
HELP
        exit 0
        ;;
      *)
        log_error "未知选项: $1"
        exit 1
        ;;
    esac
    shift
  done
}

# ============================================
# 主函数
# ============================================
main() {
  parse_args "$@"

  # 预处理：扫描 source skills
  scan_source_skills > /dev/null 2>&1 || true

  # 执行模式
  if [ "$VERIFY_MODE" = true ]; then
    verify_skills
  elif [ "$CLEANUP_ANOMALIES" = true ]; then
    cleanup_anomalies
  else
    sync_all_skills
  fi

  generate_report
}

main "$@"
