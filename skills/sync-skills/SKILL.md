---
name: sync-skills
description: Use when installing new Claude Code plugins and needing to sync their skills to ~/.agents/skills via direct copy
---

# Skills 同步工具（单目标版 V3.0）

> 更新日期：2026-04-27  
> 版本：3.0  
> 脚本：`~/.agents/skills/sync-skills/sync.sh`

这个技能用于将 `~/.claude/plugins/cache` 目录下安装的所有 skills 通过**直接复制**的方式同步到 `~/.agents/skills`，使 Agentic Coding Tool 能够自动发现和使用这些 skills。

## 核心功能

- ✅ **自动版本选择**：检测同一 skill 的多版本，自动选择最新版本
- ✅ **智能更新**：使用 rsync 增量同步，仅复制变化内容，效率更高
- ✅ **异常命名检测**：识别并提示清理异常命名的目录
- ✅ **完整性验证**：检测技能是否缺失或内容不一致
- ✅ **批量操作**：支持预览、更新、验证、清理等多种操作
- ✅ **安全预览**：`--dry-run` 模式可预览所有操作而不执行
- ✅ **彩色输出**：清晰的颜色区分操作状态
- ✅ **详细报告**：生成完整的同步报告表格

## 与旧版（V2.1 软链接）的区别

| 特性 | V2.1 软链接模式 | V3.0 直接复制模式 |
|------|-----------------|-------------------|
| 同步方式 | `ln -s` 创建软链接 | `cp -a` / `rsync -a` 直接复制 |
| 更新检测 | 比较软链接目标路径 | rsync dry-run 检测内容变化 |
| 目标存在检测 | `-L` 软链接检查 | `-d` 目录检查 |
| 验证 | 检查软链接有效/损坏/异常 | 检查目录存在/缺失/内容一致 |
| 优势 | 节省磁盘空间，源更新自动传递 | 独立副本，不受源目录变化影响 |

## 快速使用

### 基本用法

```bash
# 使用技能自动调用
sync-skills

# 或直接运行脚本
~/.agents/skills/sync-skills/sync.sh
```

### 常用选项组合

```bash
# 预览将要执行的操作
sync-skills --dry-run -v

# 更新到最新版本并验证
sync-skills --update --verify

# 清理异常命名目录
sync-skills --cleanup-anomalies
```

## 完整选项列表

| 选项 | 简写 | 描述 |
|------|------|------|
| `--dry-run` | `-n` | 预览操作，不实际执行 |
| `--verbose` | `-v` | 显示详细输出 |
| `--quiet` | `-q` | 仅显示错误和摘要 |
| `--yes` | `-y` | 自动确认所有询问 |
| `--update` | - | 更新已有技能到最新版本 |
| `--verify` | - | 验证所有技能的有效性 |
| `--cleanup-anomalies` | - | 清理异常命名的目录 |
| `--help` | `-h` | 显示帮助信息 |

## 详细用法

### 1. 基础同步

```bash
# 同步所有缺失的 skills
sync-skills
```

**行为**：
- 扫描 plugins 中的所有 skills
- 自动选择每个 skill 的最新版本
- 直接复制到目标目录
- 使用 rsync dry-run 检测已有目录是否有差异（无 rsync 时跳过检测）

### 2. 预览模式

```bash
sync-skills --dry-run -v
```

**输出示例**：
```
[💾] 将创建: claude-api -> ~/.agents/skills
[💾] 将更新: brainstorming (内容有变化) -> ~/.agents/skills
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

使用 `--update` 会自动检测并询问是否升级到新版本。升级时会使用 `rsync -a --delete` 增量同步，删除目标目录中已不存在于源的文件。

### 4. 验证完整性

```bash
sync-skills --verify
```

**输出示例**：
```
=== /Users/henry/.agents/skills ===
[✅] systematic-debugging
[⚠️]  brainstorming (内容不一致)
[❌] old-skill (缺失)

=== 验证摘要 ===
总计检查: 42 个技能
✅ 有效: 40
⚠️  需更新: 1
❌ 缺失: 1
```

### 5. 清理异常目录

```bash
# 清理异常命名目录（如 -Users-henry--xxx）
sync-skills --cleanup-anomalies
```

### 6. 组合操作

```bash
# 完整维护操作：清理异常、更新、验证
sync-skills --cleanup-anomalies --update --verify --dry-run -v
```

## 实际场景示例

### 场景 A：新插件安装后

```bash
# 1. 查看待同步的技能
sync-skills --dry-run -v

# 2. 实际同步（-y 自动确认）
sync-skills --yes

# 3. 验证结果
sync-skills --verify
```

### 场景 B：版本升级后

```bash
# 1. 检测到版本升级（如 superpowers 4.x → 5.x）
# 2. 更新所有技能到最新版本
sync-skills --update --yes

# 3. 验证一切正常
sync-skills --verify
```

## 版本选择机制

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

## 异常命名检测

脚本会检测并警告以下异常命名：

- 以 `-Users-` 开头的目录（路径转换错误）
- 包含 `--` 双连字符的目录
- 纯数字命名的目录
- 其他不符合 skill 命名规范的条目

发现异常时，使用 `--cleanup-anomalies` 可安全删除。

## 同步机制说明

### 新增 vs 更新

| 状态 | 源不存在 | 源已存在（无 rsync） | 源已存在（有 rsync） |
|------|---------|---------------------|---------------------|
| 第一次同步 | 创建 `cp -a` | 创建 `cp -a` | 创建 `cp -a` |
| 更新 | `rsync -a --delete` | `rm -rf` + `cp -a` | `rsync -a --delete` |
| 跳过条件 | 无（必定同步） | 默认跳过（`--update` 时才更新） | dry-run 无差异时跳过 |

- `rsync -a` 保留权限、时间戳等文件属性
- `--delete` 确保目标中不再有源中已删除的文件
- 无 rsync 时降级为 `rm -rf` + `cp -a`
- `--dry-run` 模式下不执行任何修改

## 报告字段说明

执行同步后生成的报告：

```
========================================
   同步操作完成
========================================

/Users/henry/.agents/skills 总数:          42
本次同步:                       12
跳过:                          28
警告:                           3
错误:                           0
```

- **本次同步**：本次执行复制/更新的技能数量
- **跳过**：已是最新版本无需操作的数量
- **警告/错误**：遇到的问题数（检查日志了解详情）

## 技术实现

### 脚本位置

- **技能文档**：`~/.agents/skills/sync-skills/SKILL.md`（本文件）
- **实现脚本**：`~/.agents/skills/sync-skills/sync.sh`（可执行）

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

~/.agents/skills/               # 目标目录（每个 skill 是独立的实际目录）
```

### 同步方式对比

```
V2.1 软链接：
  ~/.agents/skills/brainstorming -> ~/.claude/plugins/cache/.../brainstorming  (符号链接)

V3.0 直接复制：
  ~/.agents/skills/brainstorming/  (实际目录，内容由 cp/rsync 同步)
```

## 依赖检查

- **rsync**（可选）：存在时启用增量同步和变更检测；不存在时降级为 `cp -a` + `rm -rf`
- **cp**：必须存在（POSIX 标准命令）
- **sort -V**（可选）：存在时启用语义版本排序；不存在时降级到普通排序

## 故障排除

| 问题 | 可能原因 | 解决方案 |
|------|---------|----------|
| "权限拒绝" | 目标目录无写权限 | `chmod u+w ~/.agents/skills` |
| 未检测到更新 | 缺少 rsync | 安装 rsync 以获得增量同步支持 |
| 找不到某些 skills | plugins cache 不完整 | 重新安装相关插件 |
| 异常命名目录无法删除 | 权限不足或正在使用 | 手动检查后删除 |
| `sort -V` 不可用 | macOS 旧版 BSD sort | 脚本已降级到普通排序 |

## 注意事项

1. **独立副本**：直接复制到目标目录，与源目录相互独立
2. **版本控制**：通过 `--update` 可一键升级到最新版本
3. **安全删除**：删除操作前会确认（`--yes` 可跳过确认）
4. **权限检查**：自动创建目标目录（如不存在），需要写权限
5. **增量同步**：依赖 rsync 实现增量更新，建议安装 rsync
6. **错误恢复**：建议重要操作前备份
