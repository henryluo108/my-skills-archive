#!/bin/bash

set -euo pipefail

# ============================================
# 配置常量
# ============================================
PLUGINS_CACHE="${HOME}/.claude/plugins/cache"
CLAUDE_SKILLS="${HOME}/.claude/skills"
AGENTS_SKILLS="${HOME}/.agents/skills"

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
# 全局状态（不用数组，用多个变量）
# ============================================
DRY_RUN=false
VERBOSE=false
QUIET=false
AUTO_YES=false
UPDATE_MODE=false
VERIFY_MODE=false
RECONCILE_MODE=false
PRUNE_MODE=false
CLEANUP_ANOMALIES=false

SYNCED_COUNT=0
SKIPPED_COUNT=0
ERROR_COUNT=0
WARNING_COUNT=0

# 临时文件用于存储技能映射
TMP_DIR=$(mktemp -d 2>/dev/null || mkdir -p /tmp/sync-skills-$$)
SKILL_LIST="${TMP_DIR}/skills.txt"
SOURCE_MAP="${TMP_DIR}/source_map.txt"
SYNCED_MAP="${TMP_DIR}/synced_map.txt"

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
  for dir in "$CLAUDE_SKILLS" "$AGENTS_SKILLS"; do
    if [ ! -d "$dir" ]; then
      mkdir -p "$dir"
      log_info "创建目录: $dir"
    fi
  done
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
# 获取已同步的技能列表
# ============================================
collect_synced_skills() {
  local target_dir="$1"
  local output_file="$2"

  > "$output_file"

  find "$target_dir" -maxdepth 1 -type l 2>/dev/null | while read -r link; do
    local skill_name=$(basename "$link")
    local link_target=$(readlink "$link")
    echo "$skill_name|$link_target" >> "$output_file"
  done
}

# ============================================
# 验证功能
# ============================================
verify_symlinks() {
  log_info "验证软链接"
  echo ""

  local total=0
  local valid=0
  local broken=0
  local anomaly=0

  for target_dir in "$CLAUDE_SKILLS" "$AGENTS_SKILLS"; do
    local dir_name=$(basename "$target_dir")
    echo "=== $dir_name ==="

    find "$target_dir" -maxdepth 1 -type l 2>/dev/null | while read -r link; do
      local skill_name=$(basename "$link")
      local link_target=$(readlink "$link")
      total=$((total + 1))

      if [ -e "$link_target" ]; then
        if echo "$link_target" | grep -q "^${PLUGINS_CACHE}/"; then
          log_success "$skill_name -> $link_target"
          valid=$((valid + 1))
        else
          log_warn "$skill_name (异常) -> $link_target"
          anomaly=$((anomaly + 1))
        fi
      else
        log_error "$skill_name (损坏) -> $link_target"
        broken=$((broken + 1))
      fi
    done

    # 统计非软链接条目
    find "$target_dir" -maxdepth 1 ! -type l ! -name '.' 2>/dev/null | while read -r entry; do
      local name=$(basename "$entry")
      if [ -d "$entry" ] || [ -f "$entry" ]; then
        local type_name="目录"
        [ -f "$entry" ] && type_name="文件"
        log_warn "$name (非软链接: $type_name)"
        anomaly=$((anomaly + 1))
      fi
    done

    echo ""
  done

  echo "=== 验证摘要 ==="
  echo "总计检查: $total 个链接"
  echo -e "${GREEN}✅ 有效: $valid${NC}"
  echo -e "${RED}❌ 损坏: $broken${NC}"
  echo -e "${YELLOW}⚠️  异常: $anomaly${NC}"
}

# ============================================
# 目录一致性检查
# ============================================
reconcile_directories() {
  log_info "对比两个目标目录的一致性"
  echo ""

  # 使用临时文件收集条目
  local claude_entries="${TMP_DIR}/claude_entries.txt"
  local agents_entries="${TMP_DIR}/agents_entries.txt"
  > "$claude_entries"
  > "$agents_entries"

  find "$CLAUDE_SKILLS" -maxdepth 1 -mindepth 1 -exec basename {} \; 2>/dev/null | sort -u > "$claude_entries"
  find "$AGENTS_SKILLS" -maxdepth 1 -mindepth 1 -exec basename {} \; 2>/dev/null | sort -u > "$agents_entries"

  # 使用 comm 找出差异（需要已排序）
  local claude_only=()
  local agents_only=()
  local common=()

  while read -r skill; do
    [ -n "$skill" ] && claude_only+=("$skill")
  done < <(comm -23 "$claude_entries" "$agents_entries" 2>/dev/null || cat "$claude_entries")

  while read -r skill; do
    [ -n "$skill" ] && agents_only+=("$skill")
  done < <(comm -13 "$claude_entries" "$agents_entries" 2>/dev/null || cat "$agents_entries")

  while read -r skill; do
    [ -n "$skill" ] && common+=("$skill")
  done < <(comm -12 "$claude_entries" "$agents_entries" 2>/dev/null || echo "")

  # 输出报告
  echo "=== ~/.claude/skills 独有 (${#claude_only[@]} 个) ==="
  if [ ${#claude_only[@]} -eq 0 ]; then
    echo "(无)"
  else
    printf '%s\n' "${claude_only[@]}" | sort
  fi
  echo ""

  echo "=== ~/.agents/skills 独有 (${#agents_only[@]} 个) ==="
  if [ ${#agents_only[@]} -eq 0 ]; then
    echo "(无)"
  else
    printf '%s\n' "${agents_only[@]}" | sort
  fi
  echo ""

  echo "=== 已同步的相同技能 (${#common[@]} 个) ==="
  printf '%s\n' "${common[@]}" | sort

  echo ""
  echo "=== 建议 ==="
  if [ ${#claude_only[@]} -gt 0 ] || [ ${#agents_only[@]} -gt 0 ]; then
    echo "运行以下命令同步差异："
    echo "  sync-skills"
  else
    echo "✅ 两个目录完全一致"
  fi
}

# ============================================
# 异常目录清理
# ============================================
cleanup_anomalies() {
  log_info "扫描异常命名目录..."
  echo ""

  local anomalies=()

  for target_dir in "$CLAUDE_SKILLS" "$AGENTS_SKILLS"; do
    find "$target_dir" -maxdepth 1 -mindepth 1 2>/dev/null | while read -r entry; do
      local name=$(basename "$entry")
      # 检测异常命名模式
      if [[ "$name" == -Users-* ]] || [[ "$name" == *--* ]] || [[ "$name" =~ ^[0-9]+$ ]]; then
        anomalies+=("$entry")
      fi
    done
  done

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
# 清理无效软链接
# ============================================
prune_invalid() {
  log_info "清理已损坏的软链接..."
  echo ""

  local pruned=0

  for target_dir in "$CLAUDE_SKILLS" "$AGENTS_SKILLS"; do
    find "$target_dir" -maxdepth 1 -type l 2>/dev/null | while read -r link; do
      local link_target=$(readlink "$link")
      local skill_name=$(basename "$link")

      # 检查链接是否指向 plugins cache 中的有效路径
      if ! [ -e "$link_target" ] || ! echo "$link_target" | grep -q "^${PLUGINS_CACHE}/"; then
        if [ "$DRY_RUN" = true ]; then
          log_dry "将删除: $link -> $link_target"
        else
          rm "$link"
          log_success "已删除: $link"
        fi
        pruned=$((pruned + 1))
      fi
    done
  done

  if [ "$DRY_RUN" = false ]; then
    log_info "已清理 $pruned 个无效链接"
  fi
}

# ============================================
# 核心同步功能
# ============================================
sync_all_skills() {
  log_info "开始同步 skills..."

  ensure_dirs

  # 获取所有 source skills
  > "$SYNCED_MAP"
  for target_dir in "$CLAUDE_SKILLS" "$AGENTS_SKILLS"; do
    find "$target_dir" -maxdepth 1 -type l 2>/dev/null | while read -r link; do
      local skill_name=$(basename "$link")
      local link_target=$(readlink "$link")
      echo "$skill_name|$link_target" >> "$SYNCED_MAP"
    done
  done

  # 统计
  local total=$(wc -l < "$SOURCE_MAP" | tr -d ' ')
  local to_sync=0
  local skipped=0

  log_info "扫描完成: 发现 $total 个 skills"

  # 确定需要同步的 skills
  echo ""
  echo "=== 同步计划 ==="

  while IFS='|' read -r skill_name source_path; do
    [ -z "$skill_name" ] && continue

    # 检查是否已同步
    local existing_target=""
    if grep -q "^${skill_name}|" "$SYNCED_MAP" 2>/dev/null; then
      existing_target=$(grep "^${skill_name}|" "$SYNCED_MAP" | head -1 | cut -d'|' -f2-)
    fi

    if [ -n "$existing_target" ]; then
      if [ "$existing_target" = "$source_path" ]; then
        log_verbose "✓ $skill_name 已同步到最新版本"
        skipped=$((skipped + 1))
      else
        if [ "$UPDATE_MODE" = true ]; then
          log_info "$skill_name 发现新版本:"
          log_info "  当前: $existing_target"
          log_info "  最新: $source_path"
          if [ "$AUTO_YES" = true ] || confirm "是否更新？"; then
            to_sync=$((to_sync + 1))
          else
            skipped=$((skipped + 1))
          fi
        else
          log_warn "$skill_name 已存在但版本不同 (跳过，使用 --update 更新)"
          skipped=$((skipped + 1))
        fi
      fi
    else
      log_verbose "+ $skill_name 待同步 (新技能)"
      to_sync=$((to_sync + 1))
    fi
  done < "$SOURCE_MAP"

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

  while IFS='|' read -r skill_name source_path; do
    [ -z "$skill_name" ] && continue

    # 检查是否需要同步
    local needs_sync=true
    local existing_target=""
    if grep -q "^${skill_name}|" "$SYNCED_MAP" 2>/dev/null; then
      existing_target=$(grep "^${skill_name}|" "$SYNCED_MAP" | head -1 | cut -d'|' -f2-)
      if [ "$existing_target" = "$source_path" ]; then
        needs_sync=false
      fi
    fi

    [ "$needs_sync" = false ] && continue

    local needs_update=false
    [ -n "$existing_target" ] && needs_update=true

    # 在两个目录创建/更新软链接
    for target_dir in "$CLAUDE_SKILLS" "$AGENTS_SKILLS"; do
      local target_link="$target_dir/$skill_name"

      # 检查冲突
      if [ -e "$target_link" ] && ! [ -L "$target_link" ]; then
        log_warn "$skill_name 在 $target_dir 存在且为非软链接，跳过"
        continue
      fi

      if [ "$DRY_RUN" = true ]; then
        if [ -e "$target_link" ]; then
          log_dry "将更新: $skill_name -> $target_dir (从 $existing_target 到 $source_path)"
        else
          log_dry "将创建: $skill_name -> $target_dir"
        fi
      else
        # 删除旧链接（如果存在）
        if [ -L "$target_link" ]; then
          rm "$target_link"
        fi

        # 创建新链接
        ln -s "$source_path" "$target_link"

        if [ "$needs_update" = true ]; then
          log_success "已更新: $skill_name -> $target_dir"
        else
          log_success "已同步: $skill_name -> $target_dir"
        fi
      fi
    done

    [ "$DRY_RUN" = false ] && SYNCED_COUNT=$((SYNCED_COUNT + 1))
  done < "$SOURCE_MAP"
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

  local claude_count=$(find "$CLAUDE_SKILLS" -maxdepth 1 -mindepth 1 2>/dev/null | wc -l | tr -d ' ')
  local agents_count=$(find "$AGENTS_SKILLS" -maxdepth 1 -mindepth 1 2>/dev/null | wc -l | tr -d ' ')

  printf "%-30s %8s\n" "~/.claude/skills 总数:" "$claude_count"
  printf "%-30s %8s\n" "~/.agents/skills 总数:" "$agents_count"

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
      --reconcile) RECONCILE_MODE=true ;;
      --prune) PRUNE_MODE=true ;;
      --cleanup-anomalies) CLEANUP_ANOMALIES=true ;;
      -h|--help)
        cat << HELP
$(basename "$0") - 同步 Claude Skills

用法: $(basename "$0") [选项]

选项:
  -n, --dry-run           预览操作，不实际执行
  -v, --verbose           显示详细输出
  -q, --quiet             仅显示错误和摘要
  -y, --yes               自动确认所有询问
  --update                更新已有技能到最新版本
  --verify                验证所有软链接的有效性
  --reconcile             对比两个目标目录的一致性
  --prune                 清理已损坏的软链接
  --cleanup-anomalies     清理异常命名的目录
  -h, --help              显示此帮助信息

示例:
  $(basename "$0")                    # 同步缺失的 skills
  $(basename "$0") --dry-run -v      # 预览并显示详情
  $(basename "$0") --update --verify # 更新并验证
  $(basename "$0") --reconcile       # 检查目录一致性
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
    verify_symlinks
  elif [ "$RECONCILE_MODE" = true ]; then
    reconcile_directories
  elif [ "$PRUNE_MODE" = true ]; then
    prune_invalid
  elif [ "$CLEANUP_ANOMALIES" = true ]; then
    cleanup_anomalies
  else
    sync_all_skills
  fi

  generate_report
}

main "$@"

