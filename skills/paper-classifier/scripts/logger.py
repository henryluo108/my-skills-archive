#!/usr/bin/env python3
"""
Logger for paper classification operations.

Records all actions to a JSON Lines log file for tracking and rollback.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional


class ClassificationLogger:
    """Logs paper classification operations to JSON Lines format."""

    def __init__(self, log_file: str = None):
        """
        Initialize logger.

        Args:
            log_file: Path to log file. If None, auto-generate with date.
        """
        if log_file is None:
            date_str = datetime.now().strftime("%Y-%m-%d")
            log_file = f"paper_classification_{date_str}.jsonl"

        self.log_path = Path(log_file)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize log file with header comment
        if not self.log_path.exists():
            self._write_header()

    def _write_header(self):
        """Write JSONL header comment."""
        with open(self.log_path, 'w', encoding='utf-8') as f:
            f.write(f"# Paper Classification Log - Started {datetime.now().isoformat()}\n")

    def log_action(self, action: str, **kwargs):
        """
        Log an action to the JSON Lines file.

        Args:
            action: Type of action (moved, skipped, created_dir, error, etc.)
            **kwargs: Additional fields to log
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
        }
        entry.update(kwargs)

        with open(self.log_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')

    def log_move(self, file: str, source: str, target: str, confidence: float,
                 reason: str, mode: str = "auto"):
        """Log a file move operation."""
        self.log_action(
            action="moved",
            file=file,
            source=source,
            target=target,
            confidence=round(confidence, 3),
            reason=reason,
            mode=mode
        )

    def log_symlink(self, file: str, source: str, target: str, confidence: float,
                    reason: str, mode: str = "auto"):
        """Log a symlink creation for a cross-domain paper."""
        self.log_action(
            action="symlinked",
            file=file,
            source=source,
            target=target,
            confidence=round(confidence, 3),
            reason=reason,
            mode=mode
        )

    def log_skip(self, file: str, reason: str, confidence: float = None):
        """Log a skipped file."""
        entry = {"action": "skipped", "file": file, "reason": reason}
        if confidence is not None:
            entry["confidence"] = round(confidence, 3)
        self.log_action(**entry)

    def log_create_dir(self, path: str, reason: str, parent_category: str = None):
        """Log a directory creation."""
        self.log_action(
            action="created_dir",
            path=path,
            reason=reason,
            parent_category=parent_category
        )

    def log_error(self, file: str, error_type: str, message: str):
        """Log an error."""
        self.log_action(
            action="error",
            file=file,
            error_type=error_type,
            message=message
        )

    def log_user_choice(self, file: str, choice: str, confidence: float = None):
        """Log a user's interactive choice."""
        entry = {"action": "user_choice", "file": file, "choice": choice}
        if confidence is not None:
            entry["confidence"] = round(confidence, 3)
        self.log_action(**entry)

    def generate_summary(self) -> Dict[str, Any]:
        """
        Generate a summary of all logged actions.

        Returns:
            Dictionary with statistics
        """
        if not self.log_path.exists():
            return {"error": "Log file not found"}

        stats = {
            "total_moved": 0,
            "total_skipped": 0,
            "total_created_dirs": 0,
            "total_errors": 0,
            "categories": {},
            "user_choices": {},
            "start_time": None,
            "end_time": None
        }

        with open(self.log_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith('#'):
                    continue
                try:
                    entry = json.loads(line)
                    action = entry.get("action")

                    # Track timestamps
                    if stats["start_time"] is None:
                        stats["start_time"] = entry["timestamp"]
                    stats["end_time"] = entry["timestamp"]

                    # Count by action type
                    if action == "moved":
                        stats["total_moved"] += 1
                        target = entry.get("target", "")
                        stats["categories"][target] = stats["categories"].get(target, 0) + 1
                    elif action == "skipped":
                        stats["total_skipped"] += 1
                    elif action == "created_dir":
                        stats["total_created_dirs"] += 1
                    elif action == "error":
                        stats["total_errors"] += 1
                    elif action == "user_choice":
                        choice = entry.get("choice", "unknown")
                        stats["user_choices"][choice] = stats["user_choices"].get(choice, 0) + 1

                except json.JSONDecodeError:
                    continue

        return stats

    def print_summary(self):
        """Print a formatted summary to stdout."""
        stats = self.generate_summary()

        print("\n" + "="*60)
        print("PAPER CLASSIFICATION SUMMARY")
        print("="*60)
        print(f"Log file: {self.log_path}")
        print(f"Start:    {stats.get('start_time', 'N/A')}")
        print(f"End:      {stats.get('end_time', 'N/A')}")
        print("\nStatistics:")
        print(f"  Moved:          {stats['total_moved']}")
        print(f"  Skipped:        {stats['total_skipped']}")
        print(f"  Created dirs:   {stats['total_created_dirs']}")
        print(f"  Errors:         {stats['total_errors']}")

        if stats['categories']:
            print("\nFiles moved by category:")
            for cat, count in sorted(stats['categories'].items()):
                print(f"  {cat}: {count}")

        if stats['user_choices']:
            print("\nUser choices:")
            for choice, count in sorted(stats['user_choices'].items()):
                print(f"  {choice}: {count}")

        print("="*60 + "\n")


def get_logger(log_file: str = None) -> ClassificationLogger:
    """Factory function to get a logger instance."""
    return ClassificationLogger(log_file)
