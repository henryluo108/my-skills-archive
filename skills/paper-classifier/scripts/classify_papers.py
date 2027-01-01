#!/usr/bin/env python3
"""
Main entry point for batch paper classification.

Scans a directory for PDF files and classifies them into appropriate subdirectories.
"""

import os
import sys
import argparse
import logging
from pathlib import Path
from typing import List, Optional, Dict

logger = logging.getLogger(__name__)

from pdf_analyzer import PDFAnalyzer
from category_matcher import CategoryMatcher, CategoryMatch
from logger import ClassificationLogger, get_logger


class PaperClassifier:
    """Main classifier orchestrator."""

    def __init__(self, source_dir: str, log_file: str = None,
                 auto_threshold: float = 0.8, allow_new_dirs: bool = False):
        """
        Initialize classifier.

        Args:
            source_dir: Directory containing PDF files to classify
            log_file: Path to log file (auto-generated if None)
            auto_threshold: Confidence threshold for auto-moving (0.0-1.0)
            allow_new_dirs: Whether to allow creating new directories
        """
        self.source_dir = Path(source_dir).resolve()
        if not self.source_dir.exists():
            raise ValueError(f"Source directory does not exist: {source_dir}")

        self.logger = get_logger(log_file)
        self.auto_threshold = auto_threshold
        self.allow_new_dirs = allow_new_dirs

        # Initialize matcher
        self.matcher = CategoryMatcher(str(self.source_dir))

    def find_pdfs(self) -> List[Path]:
        """
        Find all PDF files in source directory (non-recursive, only root level).

        Returns:
            List of PDF file paths
        """
        pdfs = list(self.source_dir.glob('*.pdf'))
        # Exclude files that are already in subdirectories (only root level)
        pdfs = [p for p in pdfs if p.parent == self.source_dir]
        return sorted(pdfs)

    def process_file(self, pdf_path: Path, dry_run: bool = False) -> bool:
        """
        Process a single PDF file.

        Args:
            pdf_path: Path to PDF file
            dry_run: If True, only show recommendation without moving

        Returns:
            True if processed successfully, False otherwise
        """
        print(f"\n{'='*60}")
        print(f"Processing: {pdf_path.name}")

        try:
            # Analyze PDF
            analyzer = PDFAnalyzer(str(pdf_path))
            analysis = analyzer.analyze()

            # Show analysis summary
            print(f"  Title: {analysis['title']}")
            print(f"  Year: {analysis.get('year', 'Unknown')}")
            print(f"  Keywords: {', '.join(analysis.get('keywords', [])[:5])}")
            print(f"  Domain guess: {analysis.get('domain_guess', 'Unknown')}")
            print(f"  Text extracted: {analysis.get('word_count', 0)} words")

            # Get category matches
            matches: List[CategoryMatch] = self.matcher.match(analyzer, self.auto_threshold)

            if not matches:
                print("  ⚠️  No suitable category found.")
                self._handle_no_match(pdf_path, analyzer, dry_run)
                return False

            # Display recommendations
            print("\n  Recommended categories:")
            for i, match in enumerate(matches, 1):
                auto_marker = " ✓" if match.confidence >= self.auto_threshold else ""
                print(f"    {i}. {match.path} [confidence: {match.confidence:.2f}]{auto_marker}")
                print(f"       Reason: {match.reason}")

            # Decide action
            best_match = matches[0]
            if best_match.confidence >= self.auto_threshold and not dry_run:
                # Auto-move
                self._move_file(pdf_path, best_match.path, best_match.confidence,
                              best_match.reason, mode='auto')
                print(f"  ✅ Auto-moved to: {best_match.path}")
                # Cross-domain: create same-named symlinks in other relevant directories.
                moved_path = self.source_dir / best_match.path / pdf_path.name
                self._create_symlinks(moved_path, best_match.path, matches,
                                      best_match.confidence, mode='auto')
                return True
            else:
                # Interactive or dry-run
                if dry_run:
                    print("  📋 Dry run: would move (not actually moving)")
                    # Show which cross-domain symlinks would also be created.
                    symlink_targets = self.matcher.filter_cross_domain_targets(
                        matches, best_match.path)
                    if symlink_targets:
                        print("  🔗 Cross-domain links would be added to:")
                        for t in symlink_targets:
                            print(f"     - {t}")
                    return True
                else:
                    return self._interactive_choice(pdf_path, matches, analyzer)

        except Exception as e:
            error_msg = f"Failed to process: {str(e)}"
            print(f"  ❌ ERROR: {error_msg}")
            self.logger.log_error(pdf_path.name, "processing_error", error_msg)
            return False

    def _handle_no_match(self, pdf_path: Path, analyzer: PDFAnalyzer, dry_run: bool):
        """Handle case where no good match was found."""
        analysis = analyzer.analyze()

        # Suggest new categories
        suggestions = self.matcher.suggest_new_category(analysis)

        if suggestions and self.allow_new_dirs:
            print("\n  💡 Suggested new categories:")
            for i, (name, conf, reason) in enumerate(suggestions, 1):
                print(f"    {chr(64+i)}. {name} [confidence: {conf:.2f}]")
                print(f"       {reason}")

            if not dry_run:
                choice = input("\n  Create new directory? (A/B/C/skip): ").strip().upper()
                idx = ord(choice) - 65 if choice in 'ABC' else None

                if idx is not None and idx < len(suggestions):
                    new_dir, _, _ = suggestions[idx]
                    self._create_and_move(pdf_path, new_dir, analysis, dry_run)
                else:
                    print("  Skipped.")
                    self.logger.log_skip(pdf_path.name, "no_suitable_category_user_skip")
        else:
            print("  💡 No suitable category. Consider:")
            print("    - Manually reviewing this paper")
            print("    - Expanding category patterns in references/category_patterns.md")
            self.logger.log_skip(pdf_path.name, "no_match_no_new_dir_allowed")

    def _interactive_choice(self, pdf_path: Path, matches: List[CategoryMatch],
                           analyzer: PDFAnalyzer) -> bool:
        """Prompt user for interactive choice."""
        print("\n  Select an option:")
        print("    1. Use option 1")
        print("    2. Use option 2")
        if len(matches) > 2:
            print("    3. Use option 3")
        print("    N. Create new directory")
        print("    S. Skip this file")

        choice = input("\n  Your choice (1/2/3/N/S): ").strip().upper()

        if choice in ['1', '2', '3']:
            idx = int(choice) - 1
            if idx < len(matches):
                match = matches[idx]
                self._move_file(pdf_path, match.path, match.confidence,
                              match.reason, mode='user')
                print(f"  ✅ Moved to: {match.path}")
                self.logger.log_user_choice(pdf_path.name, f"choice_{choice}", match.confidence)

                # Cross-domain: offer same-named symlinks in other relevant directories.
                moved_path = self.source_dir / match.path / pdf_path.name
                symlink_targets = self.matcher.filter_cross_domain_targets(matches, match.path)
                if symlink_targets:
                    print("\n  This paper may fit multiple categories. Create same-named symlinks in:")
                    for i, t in enumerate(symlink_targets, 1):
                        print(f"    {i}. {t}")
                    ans = input("\n  Add symlinks? (y/n): ").strip().lower()
                    if ans in ['y', 'yes']:
                        self._create_symlinks(moved_path, match.path, matches,
                                              match.confidence, mode='user')
                return True
        elif choice == 'N' and self.allow_new_dirs:
            return self._create_new_dir_interactive(pdf_path, analyzer)
        else:
            print("  Skipped.")
            self.logger.log_skip(pdf_path.name, "user_skip")
            return False

    def _create_new_dir_interactive(self, pdf_path: Path, analyzer: PDFAnalyzer) -> bool:
        """Interactive new directory creation."""
        analysis = analyzer.analyze()
        title = analysis['title'][:30].replace(' ', '_')

        suggestions = [
            f"09_{title}/",
            f"01_Recsys/{title}/",
            f"03_LLM/{title}/"
        ]

        print("\n  Suggest new directory names:")
        for i, name in enumerate(suggestions, 1):
            print(f"    {i}. {name}")

        custom = input("\n  Or enter custom name (or 'cancel'): ").strip()
        if custom.lower() == 'cancel':
            print("  Cancelled.")
            return False

        new_dir = custom if custom else suggestions[0]
        self._create_and_move(pdf_path, new_dir, analysis, dry_run=False)
        print(f"  ✅ Created and moved to: {new_dir}")
        return True

    def _create_symlinks(self, pdf_path: Path, primary: str, matches: List[CategoryMatch],
                         confidence: float, mode: str = "auto", dry_run: bool = False) -> int:
        """
        For a cross-domain paper, create a same-named symlink in each additional relevant
        directory so the paper is discoverable from every applicable category.

        The file itself is only ever stored once (in `primary`); all other directory
        matches receive a symlink pointing at it.

        Args:
            pdf_path: The (already moved) PDF file in the primary directory.
            primary: The primary placement directory (relative to source root).
            matches: Ranked category candidates from the matcher.
            confidence: Confidence behind the primary choice.
            mode: 'auto' or 'user'.
            dry_run: If True, just report candidate links without creating them.

        Returns:
            Number of symlinks created (or would be created in dry-run).
        """
        targets = self.matcher.filter_cross_domain_targets(matches, primary)
        if not targets:
            return 0

        source_file = pdf_path.name
        created = 0

        for target in targets:
            target_dir = self.source_dir / target
            target_dir.mkdir(parents=True, exist_ok=True)
            link_path = target_dir / source_file

            # Don't overwrite an existing symlink/file of a different content.
            if link_path.exists() or link_path.is_symlink():
                if link_path.resolve() == pdf_path.resolve():
                    existing = "existing"
                else:
                    existing = "conflict"
                print(f"    ℹ️  {target}: {existing} link, skipping")
                continue

            if dry_run:
                print(f"    🔗 would symlink to: {target}/{source_file}")
                created += 1
                continue

            # Relative symlink so the collection stays portable between machines.
            # The link lives in `target_dir`; it must point back at the moved file.
            rel_target = os.path.relpath(pdf_path, start=os.path.dirname(link_path))
            try:
                link_path.symlink_to(rel_target)
            except OSError as e:
                print(f"    ⚠️  Failed to symlink into {target}: {e}")
                self.logger.log_error(source_file, "symlink_error", str(e))
                continue

            target_conf = next((m.confidence for m in matches if m.path == target), confidence)
            self.logger.log_symlink(
                file=source_file,
                source=str(pdf_path.parent),
                target=target,
                confidence=round(target_conf, 3),
                reason="cross-domain paper: same-named symlink",
                mode=mode
            )
            self.logger.log_move(
                file=source_file,
                source=str(pdf_path.parent),
                target=target,
                confidence=round(target_conf, 3),
                reason="cross-domain paper: linked placement",
                mode=mode
            )
            print(f"    🔗 Symlinked to: {target}/{source_file}")
            created += 1

        return created

    def _create_and_move(self, pdf_path: Path, new_dir: str, analysis: Dict, dry_run: bool):
        """Create new directory and move file."""
        full_path = self.source_dir / new_dir
        full_path.mkdir(parents=True, exist_ok=True)

        if not dry_run:
            self.logger.log_create_dir(
                str(new_dir),
                reason=f"new category from paper: {analysis['title']}",
                parent_category=str(full_path.parent.name)
            )
            self._move_file(pdf_path, new_dir, 0.5, "new category created", mode='new_dir')

    def _move_file(self, pdf_path: Path, target_dir: str, confidence: float,
                  reason: str, mode: str = 'auto'):
        """Actually move the file."""
        target_path = self.source_dir / target_dir
        target_path.mkdir(parents=True, exist_ok=True)

        destination = target_path / pdf_path.name

        # Handle filename conflict
        counter = 1
        original_dest = destination
        while destination.exists():
            stem = pdf_path.stem
            suffix = pdf_path.suffix
            destination = target_path / f"{stem}_{counter}{suffix}"
            counter += 1

        if destination != original_dest:
            print(f"    ⚠️  File exists, using alternate name: {destination.name}")

        pdf_path.rename(destination)
        self.logger.log_move(
            file=pdf_path.name,
            source=str(pdf_path.parent),
            target=str(destination.parent.relative_to(self.source_dir)),
            confidence=confidence,
            reason=reason,
            mode=mode
        )

    def run(self, dry_run: bool = False) -> dict:
        """
        Run classification on all PDFs in source directory.

        Args:
            dry_run: If True, only show recommendations without moving

        Returns:
            Statistics dictionary
        """
        print("="*60)
        print("PAPER CLASSIFIER")
        print("="*60)
        print(f"Source directory: {self.source_dir}")
        print(f"Auto-threshold: {self.auto_threshold}")
        print(f"Dry run: {dry_run}")
        print("="*60)

        pdfs = self.find_pdfs()
        total = len(pdfs)

        if total == 0:
            print("\nNo PDF files found in root directory.")
            return {'total': 0, 'moved': 0, 'skipped': 0, 'errors': 0}

        print(f"\nFound {total} PDF file(s) to process.\n")

        stats = {'total': total, 'moved': 0, 'skipped': 0, 'errors': 0}

        for i, pdf_path in enumerate(pdfs, 1):
            print(f"\n[{i}/{total}]")
            success = self.process_file(pdf_path, dry_run=dry_run)
            if success:
                stats['moved'] += 1
            else:
                stats['skipped'] += 1

        print("\n" + "="*60)
        print("CLASSIFICATION COMPLETE")
        print("="*60)
        print(f"Total:  {stats['total']}")
        print(f"Moved:  {stats['moved']}")
        print(f"Skipped: {stats['skipped']}")
        print(f"Errors: {stats['errors']}")

        # Print log summary
        self.logger.print_summary()

        return stats


def main():
    """Command-line entry point."""
    parser = argparse.ArgumentParser(
        description='Batch classify PDF papers into appropriate directories'
    )
    parser.add_argument('--dir', '-d', default='.',
                       help='Source directory containing PDFs (default: current)')
    parser.add_argument('--log', '-l', default=None,
                       help='Log file path (default: auto-generated)')
    parser.add_argument('--auto-threshold', '-t', type=float, default=0.8,
                       help='Confidence threshold for auto-move (default: 0.8)')
    parser.add_argument('--dry-run', '-n', action='store_true',
                       help='Show recommendations without moving files')
    parser.add_argument('--allow-new-dirs', '-a', action='store_true',
                       help='Allow creating new directories')

    args = parser.parse_args()

    try:
        classifier = PaperClassifier(
            source_dir=args.dir,
            log_file=args.log,
            auto_threshold=args.auto_threshold,
            allow_new_dirs=args.allow_new_dirs
        )
        stats = classifier.run(dry_run=args.dry_run)
        sys.exit(0 if stats['errors'] == 0 else 1)

    except Exception as e:
        print(f"❌ Fatal error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
