---
name: sync-skills
description: 同步 ~/.claude/plugins 目录下的 skills 到 ~/.claude/skills 目录，通过创建软链接的方式让 Claude Code 能够使用这些 skills
---

# Skills 同步工具

这个 skill 用于将 `~/.claude/plugins/cache` 目录下安装的所有 skills 通过软链接的方式同步到 `~/.claude/skills` 目录，使 Claude Code 能够自动发现和使用这些 skills。

## 工作流程

### 1. 扫描现有 Skills

首先扫描 `~/.claude/plugins/cache` 目录，找到所有可用的 skills：

```bash
# 查找所有包含 skills 的子目录
find ~/.claude/plugins/cache -type d -name "skills"
```

### 2. 检查同步状态

对比 `~/.claude/plugins/cache` 和 `~/.claude/skills` 目录，找出尚未同步的 skills：

```bash
# 列出 plugins 中所有 skills
find ~/.claude/plugins/cache -type d -name "skills" -exec find {} -maxdepth 1 -mindepth 1 -type d \; | xargs -I {} basename {} | sort -u

# 列出 skills 目录中已有的 skills
ls ~/.claude/skills/

# 找出差异（需要同步的）
comm -23 <(find ~/.claude/plugins/cache -type d -name "skills" -exec find {} -maxdepth 1 -mindepth 1 -type d \; | xargs -I {} basename {} | sort -u) <(ls ~/.claude/skills/ | sort)
```

### 3. 创建软链接

为每个未同步的 skill 创建软链接：

```bash
# 示例：为单个 skill 创建软链接
ln -s "/Users/henry/.claude/plugins/cache/superpowers-marketplace/superpowers/4.0.3/skills/dispatching-parallel-agents" ~/.claude/skills/dispatching-parallel-agents
```

## 可用操作

### 列出所有可同步的 Skills

显示 `~/.claude/plugins/cache` 中所有可用的 skills：

```bash
find ~/.claude/plugins/cache -type d -name "skills" -exec find {} -maxdepth 1 -mindepth 1 -type d \; | while read skill_path; do
  skill_name=$(basename "$skill_path")
  echo "$skill_name -> $skill_path"
done | sort
```

### 列出已同步的 Skills

显示 `~/.claude/skills` 中已有的 skills（软链接）：

```bash
ls -la ~/.claude/skills/ | grep "^l"
```

### 列出待同步的 Skills

显示尚未同步的 skills：

```bash
comm -23 <(find ~/.claude/plugins/cache -type d -name "skills" -exec find {} -maxdepth 1 -mindepth 1 -type d \; | xargs -I {} basename {} | sort -u) <(ls ~/.claude/skills/ | sort)
```

### 同步所有缺失的 Skills

自动为所有未同步的 skills 创建软链接：

```bash
plugins_skills=$(find ~/.claude/plugins/cache -type d -name "skills" -exec find {} -maxdepth 1 -mindepth 1 -type d \;)
skills_dir="$HOME/.claude/skills"

echo "$plugins_skills" | while read skill_path; do
  skill_name=$(basename "$skill_path")
  target_link="$skills_dir/$skill_name"
  
  # 检查是否已存在
  if [ -e "$target_link" ]; then
    echo "[跳过] $skill_name 已存在"
    continue
  fi
  
  # 创建软链接
  ln -s "$skill_path" "$target_link"
  echo "[已同步] $skill_name"
done
```

### 同步特定 Skill

为特定的 skill 创建软链接：

```bash
skill_name="dispatching-parallel-agents"
skill_path=$(find ~/.claude/plugins/cache -type d -name "$skill_name" | head -1)

if [ -n "$skill_path" ]; then
  ln -s "$skill_path" "$HOME/.claude/skills/$skill_name"
  echo "已同步: $skill_name"
fi
```

### 移除软链接（如需清理）

如果需要移除某个 skill 的软链接：

```bash
rm ~/.claude/skills/skill-name
```

## Skills 来源目录

当前 plugins cache 中 skills 的来源：

1. **superpowers-marketplace/superpowers/4.0.3/skills/**
   - brainstorming
   - dispatching-parallel-agents
   - executing-plans
   - finishing-a-development-branch
   - receiving-code-review
   - requesting-code-review
   - subagent-driven-development
   - systematic-debugging
   - test-driven-development
   - using-git-worktrees
   - using-superpowers
   - verification-before-completion
   - writing-plans
   - writing-skills

2. **anthropic-agent-skills/document-skills/69c0b1a06741/skills/**
   - algorithmic-art
   - brand-guidelines
   - canvas-design
   - doc-coauthoring
   - docx
   - frontend-design
   - internal-comms
   - mcp-builder
   - pdf
   - pptx
   - skill-creator
   - slack-gif-creator
   - theme-factory
   - web-artifacts-builder
   - webapp-testing
   - xlsx

3. **superpowers-marketplace/superpowers-developing-for-claude-code/0.3.1/skills/**
   - developing-claude-code-plugins
   - working-with-claude-code

## 使用示例

### 同步所有缺失的 skills

```bash
# 1. 查看待同步列表
find ~/.claude/plugins/cache -type d -name "skills" -exec find {} -maxdepth 1 -mindepth 1 -type d \; | xargs -I {} basename {} | sort -u > /tmp/all_skills.txt
ls ~/.claude/skills/ | sort > /tmp/synced_skills.txt
comm -23 /tmp/all_skills.txt /tmp/synced_skills.txt

# 2. 创建所有缺失的软链接
comm -23 /tmp/all_skills.txt /tmp/synced_skills.txt | while read skill_name; do
  skill_path=$(find ~/.claude/plugins/cache -type d -name "$skill_name" | head -1)
  if [ -n "$skill_path" ]; then
    ln -s "$skill_path" "$HOME/.claude/skills/$skill_name"
    echo "已创建: $skill_name"
  fi
done
```

### 验证同步结果

```bash
# 统计数量
echo "Plugins 中的 skills 总数:"
find ~/.claude/plugins/cache -type d -name "skills" -exec find {} -maxdepth 1 -mindepth 1 -type d \; | wc -l

echo "已同步的 skills 数量:"
ls ~/.claude/skills/ | wc -l

echo "待同步的 skills:"
comm -23 <(find ~/.claude/plugins/cache -type d -name "skills" -exec find {} -maxdepth 1 -mindepth 1 -type d \; | xargs -I {} basename {} | sort -u) <(ls ~/.claude/skills/ | sort) | wc -l
```

## 注意事项

1. **软链接 vs 复制**：始终使用软链接，不要复制文件。这样可以确保当 plugins 更新时，skills 自动获得更新。

2. **命名冲突**：如果不同来源有同名的 skill，需要手动处理冲突。目前各来源的 skills 名称都是唯一的。

3. **权限**：确保对 `~/.claude/skills` 目录有写权限。

4. **备份**：首次同步前建议备份现有的 `~/.claude/skills` 目录。

5. **更新**：当安装新的 plugin 后，重新运行同步命令即可。
