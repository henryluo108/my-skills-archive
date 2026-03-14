---
name: sync-skills
description: Use when installing new Claude Code plugins and needing to sync their skills to both ~/.claude/skills and ~/.agents/skills directories via symlinks
---

# Skills 同步工具（增强版 V2.0）

> 更新日期：2026-03-14  
> 版本：2.0  
> 脚本：`~/.claude/skills/sync-skills/sync.sh`

这个技能用于将 `~/.claude/plugins/cache` 目录下安装的所有 skills 通过软链接的方式同步到 `~/.claude/skills` 和 `~/.agents/skills` 两个目录，使 Claude Code 和其他 Agentic Coding Tool 能够自动发现和使用这些 skills。

## ✨ 核心功能

- ✅ **自动版本选择**：检测同一 skill 的多版本，自动选择最新版本
- ✅ **智能冲突处理**：支持非软链接目录的检测和替换
- ✅ **异常命名检测**：识别并提示清理异常命名的目录
- ✅ **软链接验证**：检查软链接有效性，自动修复损坏的链接
- ✅ **批量操作**：支持验证、清理、同步等多种操作
- ✅ **安全预览**：`--dry-run` 模式可预览所有操作而不执行
- ✅ **彩色输出**：清晰的颜色区分操作状态
- ✅ **详细报告**：生成完整的同步报告表格

## 🚀 快速使用

### 基本用法

```bash
# 使用技能自动调用
sync-skills

# 或直接运行脚本
~/.claude/skills/sync-skills/sync.sh
```

### 常用选项组合

```bash
# 预览将要执行的操作
sync-skills --dry-run -v

# 更新到最新版本并验证
sync-skills --update --verify

# 清理所有问题
sync-skills --prune --cleanup-anomalies --verify
```

## 📋 完整选项列表

| 选项 | 简写 | 描述 |
|------|------|------|
| `--dry-run` | `-n` | 预览操作，不实际执行 |
| `--verbose` | `-v` | 显示详细输出 |
| `--quiet` | `-q` | 仅显示错误和摘要 |
| `--yes` | `-y` | 自动确认所有询问 |
| `--update` | - | 更新已有技能到最新版本 |
| `--verify` | - | 验证所有软链接的有效性 |
| `--reconcile` | - | 对比两个目标目录的一致性 |
| `--prune` | - | 删除已损坏的软链接 |
| `--cleanup-anomalies` | - | 清理异常命名的目录 |
| `--help` | `-h` | 显示帮助信息 |

## 🔧 详细用法

### 1. 基础同步

```bash
# 同步所有缺失的 skills
sync-skills
```

**行为**：
- 扫描 plugins 中的所有 skills
- 自动选择每个 skill 的最新版本
- 为未同步的 skill 在两个目标目录创建软链接
- 跳过已存在且版本一致的软链接

### 2. 预览模式

```bash
sync-skills --dry-run -v
```

**输出示例**：
```
[💾] 将创建: claude-api -> /Users/henry/.claude/skills
[💾] 将创建: claude-api -> /Users/henry/.agents/skills
[💾] 将更新: brainstorming (4.0.3 -> 5.0.2) -> /Users/henry/.claude/skills
```

### 3. 更新到最新版本

```bash
# 交互式更新（会询问每个更新）
sync-skills --update

# 自动确认所有更新
sync-skills --update --yes
```

**场景**：当 plugins 目录中存在多个版本的同一 skill 时：
- 旧版本：`superpowers/4.0.3/skills/brainstorming`
- 新版本：`superpowers/5.0.2/skills/brainstorming`

使用 `--update` 会自动检测并询问是否升级到新版本。

### 4. 验证软链接

```bash
sync-skills --verify
```

**输出示例**：
```
=== ~/.claude/skills ===
[✅] systematic-debugging -> /Users/.../superpowers/5.0.2/skills/systematic-debugging
[❌] old-skill (损坏) -> /Users/.../non-existent
[⚠️]  temp-skill (异常) -> /tmp/something

=== 验证摘要 ===
总计检查: 85 个链接
✅ 有效: 82
❌ 损坏: 2
⚠️  异常: 1
```

### 5. 目录一致性检查

```bash
sync-skills --reconcile
```

**用途**：对比 `~/.claude/skills` 和 `~/.agents/skills` 的差异。

**输出示例**：
```
=== ~/.claude/skills 独有 (2 个) ===
- professional-greeting
- paper-classifier

=== ~/.agents/skills 独有 (0 个) ===
(无)

=== 已同步的相同技能 (38 个) ===
algorithmic-art
brainstorming
...

=== 建议 ===
运行以下命令同步差异：
  sync-skills
```

### 6. 清理无效链接

```bash
# 删除指向不存在源的软链接
sync-skills --prune

# 清理异常命名目录（如 -Users-henry--xxx）
sync-skills --cleanup-anomalies
```

### 7. 组合操作

```bash
# 完整维护操作：清理、更新、验证
sync-skills --prune --cleanup-anomalies --update --verify --dry-run -v
```

## 🎯 实际场景示例

### 场景 A：新插件安装后

```bash
# 1. 查看待同步的技能
sync-skills --reconcile

# 2. 实际同步（+y 自动确认）
sync-skills --yes

# 3. 验证结果
sync-skills --verify
```

### 场景 B：版本升级后

```bash
# 1. 检测到版本升级（如 superpowers 4.x → 5.x）
# 2. 更新所有技能到最新版本
sync-skills --update --yes

# 3. 清理旧版本残留
sync-skills --prune

# 4. 验证一切正常
sync-skills --verify
```

### 场景 C：清理混乱状态

```bash
# 1. 查看当前问题
sync-skills --verify
sync-skills --reconcile

# 2. 预览清理操作
sync-skills --prune --cleanup-anomalies --dry-run

# 3. 执行清理
sync-skills --prune --cleanup-anomalies --yes

# 4. 重新同步
sync-skills --update --yes
```

### 场景 D：故障排查

```bash
# 1. 详细验证（查看所有问题）
sync-skills --verify --verbose

# 2. 检查目录差异
sync-skills --reconcile -v

# 3. 预览修复（dry-run）
sync-skills --prune --cleanup-anomalies --dry-run -v

# 4. 选择性地修复
# （根据输出手动决定）
```

## 🔍 版本选择机制

### 自动选择最新版本

当同一 skill 存在多版本时，脚本会：

1. 提取版本号（如 `4.0.3`、`5.0.2`）
2. 使用语义版本排序（semver）
3. 选择最高版本作为源

**示例**：
```
超能力插件结构：
~/.claude/plugins/cache/superpowers-marketplace/superpowers/
├── 4.0.3/skills/brainstorming
├── 4.3.1/skills/brainstorming
├── 5.0.2/skills/brainstorming  ← 自动选择此版本
└── 5.1.0/skills/brainstorming  ← 如果存在则选此版本
```

## ⚠️ 异常命名检测

脚本会检测并警告以下异常命名：

- 以 `-Users-` 开头的目录（路径转换错误）
- 包含 `--` 双连字符的目录
- 纯数字命名的目录
- 其他不符合 skill 命名规范的条目

发现异常时，使用 `--cleanup-anomalies` 可安全删除。

## 🛡️ 软链接验证规则

每个软链接会被检查：

| 状态 | 条件 | 处理 |
|------|------|------|
| ✅ 有效 | 指向 plugins cache 且源存在 | 正常 |
| ❌ 损坏 | 源路径不存在 | `--prune` 会删除 |
| ⚠️ 异常 | 指向 plugins cache 以外的路径 | 标记警告，不自动删除 |

## 📊 报告字段说明

执行同步后生成的报告：

```
========================================
   同步操作完成
========================================

~/.claude/skills 总数:          45
~/.agents/skills 总数:          43
本次同步:                       12
跳过:                          28
警告:                           3
错误:                           0
```

- **本次同步**：本次执行创建的软链接数量
- **跳过**：已存在或版本一致未操作的数量
- **警告/错误**：遇到的问题数（检查日志了解详情）

## 💡 最佳实践

### 首次使用

```bash
# 1. 备份现有技能目录
cp -r ~/.claude/skills ~/.claude/skills.backup
cp -r ~/.agents/skills ~/.agents/skills.backup

# 2. 预览同步
sync-skills --dry-run -v

# 3. 实际同步
sync-skills

# 4. 验证
sync-skills --verify
```

### 定期维护

```bash
# 每月执行一次完整维护
sync-skills --prune --cleanup-anomalies --verify --quiet

# 发现新插件后
sync-skills --update --yes
```

### 故障恢复

如果同步出现问题：

```bash
# 1. 查看详细状态
sync-skills --verify --verbose
sync-skills --reconcile -v

# 2. 回滚（如果备份了）
rm -rf ~/.claude/skills ~/.agents/skills
cp -r ~/.claude/skills.backup ~/.claude/skills
cp -r ~/.agents/skills.backup ~/.agents/skills

# 3. 重新同步
sync-skills --dry-run -v  # 预览
sync-skills --yes         # 执行
```

## 🔧 技术实现

### 脚本位置

- **技能文档**：`~/.claude/skills/sync-skills/SKILL.md`（本文件）
- **实现脚本**：`~/.claude/skills/sync-skills/sync.sh`（可执行）

### 目录结构预期

```
~/.claude/plugins/cache/
├── anthropic-agent-skills/
│   ├── document-skills/7029232b9212/skills/
│   │   ├── algorithmic-art
│   │   └── claude-api
│   └── example-skills/b0cbd3df1533/skills/
├── superpowers-marketplace/
│   └── superpowers/5.0.2/skills/
│       ├── brainstorming
│       └── test-driven-development
└── obsidian-skills/obsidian/1.0.1/skills/
    └── defuddle

~/.claude/skills/               # 目标 directory 1
~/.agents/skills/               # 目标 directory 2
```

### 软链接示例

```bash
~/.claude/skills/brainstorming -> /Users/henry/.claude/plugins/cache/superpowers-marketplace/superpowers/5.0.2/skills/brainstorming
~/.agents/skills/brainstorming  -> /Users/henry/.claude/plugins/cache/superpowers-marketplace/superpowers/5.0.2/skills/brainstorming
```

## 🐛 故障排除

| 问题 | 可能原因 | 解决方案 |
|------|---------|----------|
| "权限拒绝" | 目标目录无写权限 | `chmod u+w ~/.claude/skills ~/.agents/skills` |
| 软链接已存在但指向错误 | 旧版本残留 | `sync-skills --update --yes` |
| 找不到某些 skills | plugins cache 不完整 | 重新安装相关插件 |
| 异常命名目录无法删除 | 权限不足或正在使用 | 手动检查后删除 |
| `sort -V` 不可用 | macOS 旧版 BSD sort | 脚本已降级到普通排序 |

## 📝 注意事项

1. **软链接管理**：始终使用软链接，不复制文件，确保更新自动传递
2. **版本控制**：通过 `--update` 可一键升级到最新版本
3. **安全删除**：删除操作前会确认（`--yes` 可跳过确认）
4. **权限检查**：自动创建目标目录（如不存在），需要写权限
5. **错误恢复**：建议重要操作前备份
6. **去重逻辑**：同一 skill 不会在两个目录重复创建

## 📚 相关链接

- [Claude Code 官方技能开发文档](https://docs.anthropic.com/en/docs/claude-code/skills)
- [语义版本规范 (SemVer)](https://semver.org/)
- [软链接最佳实践](https://ss64.com/bash/ln.html)

---

**享受高效的技能管理！** 🎉

