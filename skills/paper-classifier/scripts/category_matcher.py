#!/usr/bin/env python3
"""
Category Matcher for paper classification.

Analyzes existing directory structure and matches papers to appropriate categories.
"""

import re
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from pdf_analyzer import PDFAnalyzer


@dataclass
class CategoryMatch:
    """Represents a category match with confidence and reasoning."""
    path: str
    confidence: float
    reason: str
    is_subdir: bool = False
    is_new: bool = False


class CategoryMatcher:
    """Matches papers to category directories based on patterns."""

    def __init__(self, base_dir: str, patterns_file: str = None):
        """
        Initialize matcher.

        Args:
            base_dir: Root directory containing paper categories
            patterns_file: Path to custom patterns file (optional)
        """
        self.base_dir = Path(base_dir).resolve()
        self.existing_dirs = self._scan_existing_directories()
        self.patterns = self._load_patterns(patterns_file)

    def _scan_existing_directories(self) -> Dict[str, Dict]:
        """
        Scan base directory to identify existing category structure.

        Returns:
            Dictionary with category info:
            {
                '01_Recsys': {
                    'path': Path(...),
                    'subdirs': ['Ranking_CTR', 'Retrieval', ...],
                    'papers': [list of paper paths],
                    'keywords': extracted keywords from existing papers
                }
            }
        """
        categories = {}

        for item in self.base_dir.iterdir():
            if item.is_dir() and re.match(r'^\d{2}_', item.name):
                categories[item.name] = {
                    'path': item,
                    'subdirs': [],
                    'papers': [],
                    'keywords': set()
                }

                # Scan subdirectories
                for subitem in item.iterdir():
                    if subitem.is_dir():
                        categories[item.name]['subdirs'].append(subitem.name)

                        # Collect keywords from existing papers
                        for pdf in subitem.glob('*.pdf'):
                            categories[item.name]['papers'].append(pdf)
                            # Simple keyword extraction from filename
                            keywords = self._extract_filename_keywords(pdf.name)
                            categories[item.name]['keywords'].update(keywords)

        return categories

    def _extract_filename_keywords(self, filename: str) -> List[str]:
        """Extract potential topic keywords from a filename."""
        filename_lower = filename.lower()
        common_terms = [
            'retrieval', 'recommend', 'ranking', 'ctr', 'sequential',
            'user', 'behavior', 'attention', 'transformer', 'vision',
            'classification', 'detection', 'contrastive', 'ssl',
            'survey', 'review', 'deep', 'neural', 'network'
        ]

        return [term for term in common_terms if term in filename_lower]

    def _load_patterns(self, patterns_file: str) -> Dict:
        """
        Load category patterns from reference file.

        If file not found, use built-in basic patterns.
        """
        # Basic built-in patterns based on your directory structure
        patterns = {
            '01_Recsys': {
                'keywords': ['recommend', 'recsys', 'ranking', 'ctr', 'click', 'personalization',
                           'collaborative', 'filtering', 'multi-task', 'multi-objective'],
                'subdirs': {
                    'Ranking_CTR': ['ctr', 'ranking', 'click-through', 'predict', 'conversion'],
                    'Retrieval': ['retrieval', 'recall', 'embedding', 'dual-tower', 'two-tower',
                                 'dense', 'sparse', 'ANN', 'approximate nearest'],
                    'Sequence_UserModel': ['sequence', 'sequential', 'user model', 'behavior',
                                          'session', 'time', 'lSTM', 'gru', 'transformer'],
                    'GenerativeRec_SemanticID': ['generative', 'semantic id', 'discrete',
                                                'vq-vae', 'token', 'code']
                }
            },
            '02_IR_Search': {
                'keywords': ['information retrieval', 'ir ', 'search', 'query', 'document',
                           'ranking', 're-ranking', 'bm25', 'relevance'],
                'subdirs': {}
            },
            '03_LLM': {
                'keywords': ['llm', 'large language model', 'transformer', 'attention',
                           'gpt', 'bert', 't5', 'pretrain', 'fine-tune', 'prompt'],
                'subdirs': {
                    'Foundation_Reports': ['technical report', 'gpt-4', 'claude', 'palm'],
                    'Architecture_Attention_SSM': ['architecture', 'attention', 'ssm', 'mamba',
                                                  'state space', 'hawk', 'griffin'],
                    'Agents': ['agent', 'tool use', 'multi-agent', 'autonomous', 'reasoning']
                }
            },
            '04_CV': {
                'keywords': ['computer vision', 'cv ', 'image', 'visual', 'vision transformer',
                           'vit', 'cnn', 'convolution', 'object detection', 'segmentation'],
                'subdirs': {}
            },
            '05_Surveys': {
                'keywords': ['survey', 'review', 'overview', 'taxonomy', 'state-of-the-art',
                           'comprehensive'],
                'subdirs': {}
            },
            '06_Systems': {
                'keywords': ['system', 'distributed', 'mapreduce', 'big data', 'storage',
                           'database', 'streaming', 'kafka', 'spark', 'hadoop'],
                'subdirs': {
                    'Big_Data': ['mapreduce', 'bigtable', 'gfs', 'hdfs', 'hbase']
                }
            },
            '08_ML_Foundation': {
                'keywords': ['machine learning', 'deep learning', 'neural network', 'optimization',
                           'regularization', 'curriculum', 'distillation', 'contrastive', 'ssl'],
                'subdirs': {
                    'NLP_Classic': ['word2vec', 'fasttext', 'glove', 'embedding'],
                    'Training_Tricks': ['distillation', 'knowledge distillation', 'curriculum'],
                    'SSL_Contrastive': ['contrastive', 'self-supervised', 'simclr', 'moco'],
                    'Geometry_Embedding': ['hyperbolic', 'geometry', 'poincare']
                }
            }
        }

        # Try to load from file
        if patterns_file:
            try:
                import yaml
                with open(patterns_file, 'r') as f:
                    file_patterns = yaml.safe_load(f)
                    patterns.update(file_patterns)
            except:
                pass

        return patterns

    def match(self, pdf_analyzer: PDFAnalyzer, auto_threshold: float = 0.8
             ) -> List[CategoryMatch]:
        """
        Find best category match for a PDF.

        Args:
            pdf_analyzer: Analyzed PDF with extracted information
            auto_threshold: Confidence threshold for auto-matching

        Returns:
            List of CategoryMatch objects, sorted by confidence (highest first)
        """
        analysis = pdf_analyzer.analyze()

        # Calculate scores for each candidate
        candidates = []

        for top_dir, info in self.existing_dirs.items():
            # Check top-level directory match
            confidence, reason = self._score_top_level(top_dir, info, analysis)

            if confidence > 0:
                # Try to match subdirectory
                if info['subdirs']:
                    for subdir in info['subdirs']:
                        sub_confidence, subreason = self._score_subdirectory(
                            top_dir, subdir, analysis
                        )
                        if sub_confidence > 0.3:
                            full_path = f"{top_dir}/{subdir}"
                            candidates.append(CategoryMatch(
                                path=full_path,
                                confidence=sub_confidence * 0.9,  # Slight penalty for specificity
                                reason=f"{reason}; {subreason}",
                                is_subdir=True
                            ))

                # Also offer top-level as option
                if confidence > 0.3:
                    candidates.append(CategoryMatch(
                        path=top_dir,
                        confidence=confidence,
                        reason=reason,
                        is_subdir=False
                    ))

        # Sort by confidence
        candidates.sort(key=lambda x: x.confidence, reverse=True)

        # Return top matches (max 3)
        return candidates[:3]

    def _score_top_level(self, top_dir: str, info: Dict, analysis: Dict) -> Tuple[float, str]:
        """Score match against a top-level category."""
        pattern = self.patterns.get(top_dir, {})
        keywords = pattern.get('keywords', [])

        score = 0.0
        reasons = []

        # Filename keyword matching
        filename_lower = analysis.get('filename', '').lower()
        for kw in keywords:
            if kw in filename_lower:
                score += 0.2
                reasons.append(f"filename contains '{kw}'")

        # Content keyword matching
        text_sample = analysis.get('text_sample', '').lower()
        for kw in keywords:
            if kw in text_sample:
                score += 0.15
                if len(reasons) < 2:  # Limit reasons list
                    reasons.append(f"content contains '{kw}'")

        # Domain guess match
        domain_guess = analysis.get('domain_guess')
        if domain_guess:
            domain_mapping = {
                'Recsys': '01_Recsys',
                'IR_Search': '02_IR_Search',
                'LLM': '03_LLM',
                'CV': '04_CV',
                'ML_Foundation': '08_ML_Foundation'
            }
            if domain_guess in domain_mapping and domain_mapping[domain_guess] == top_dir:
                score += 0.3
                reasons.append(f"domain guess '{domain_guess}' matches")

        # Existing directory keyword consistency
        if info['keywords']:
            overlap = len(set(keywords) & info['keywords'])
            if overlap > 0:
                score += 0.1
                reasons.append(f"consistent with existing {top_dir} papers")

        # Cap score at 1.0
        score = min(1.0, score)

        reason_str = "; ".join(reasons) if reasons else "weak keyword overlap"
        return score, reason_str

    def _score_subdirectory(self, top_dir: str, subdir: str, analysis: Dict) -> Tuple[float, str]:
        """Score match against a subdirectory."""
        pattern = self.patterns.get(top_dir, {}).get('subdirs', {})
        subdir_patterns = pattern.get(subdir, [])

        if not subdir_patterns:
            return 0.0, "no patterns defined"

        score = 0.0
        reasons = []

        filename_lower = analysis.get('filename', '').lower()
        text_sample = analysis.get('text_sample', '').lower()

        # Check filename for subdir keywords
        for kw in subdir_patterns:
            if kw in filename_lower:
                score += 0.25
                reasons.append(f"filename '{kw}'")
                break  # Only count one match

        # Check content
        for kw in subdir_patterns:
            if kw in text_sample:
                score += 0.2
                if len(reasons) < 2:
                    reasons.append(f"content '{kw}'")
                break

        reason_str = f"matches {subdir} patterns ({', '.join(reasons)})" if reasons else "weak match"
        return score, reason_str

    def filter_cross_domain_targets(self, matches: List[CategoryMatch],
                                    primary_path: str,
                                    symlink_threshold: float = 0.4) -> List[str]:
        """
        Given ranked matches and the chosen primary placement directory, return the
        other candidate paths that should receive a symlink for a cross-domain paper.

        A paper that fits multiple categories is moved into its primary directory and a
        same-named symlink is created in each of the other relevant directories.

        Rules:
          - Only candidates scoring >= symlink_threshold are considered.
          - The primary path itself is excluded.
          - A candidate that is an ancestor of the primary is skipped (the file already
            lives inside it, so a link would be redundant).
          - When both a parent and a more specific child qualify, only the deepest child
            is kept (e.g. link in 01_Recsys/Retrieval but not also in 01_Recsys).

        Returns:
            List of target directory paths (relative), sorted by match confidence.
        """
        primary_parts = Path(primary_path).parts

        raw = []
        for m in matches:
            if m.path == primary_path or m.confidence < symlink_threshold:
                continue
            cand_parts = Path(m.path).parts
            # Skip candidates that are ancestors of the primary (redundant).
            if cand_parts == primary_parts[:len(cand_parts)]:
                continue
            raw.append((m.path, m.confidence, cand_parts))

        # Prefer deepest (most specific) candidates; drop their ancestors.
        raw.sort(key=lambda x: (len(x[2]), -x[1]), reverse=True)
        kept = []
        for path, _, parts in raw:
            redundant = any(
                parts == Path(k).parts[:len(parts)] for k in kept
            )
            if not redundant:
                kept.append(path)

        # Restore order by match confidence (highest first).
        conf = {m.path: m.confidence for m in matches}
        kept.sort(key=lambda p: -conf.get(p, 0.0))
        return kept

    def suggest_new_category(self, analysis: Dict) -> List[Tuple[str, float, str]]:
        """
        Suggest new category when existing ones don't match well.

        Returns:
            List of (category_name, confidence, reason) tuples
        """
        keywords = analysis.get('keywords', [])
        domain_guess = analysis.get('domain_guess')

        suggestions = []

        # Extract main topic from filename
        title = analysis.get('title', '').lower()
        domain_keywords = {
            'Graph': ['graph', 'gnn', 'network', 'node', 'edge'],
            'Reinforcement': ['reinforcement', 'rl ', 'policy', 'reward', 'actor-critic'],
            'Federated': ['federated', 'distributed', 'privacy', 'decentralized'],
            'Time_Series': ['time series', 'temporal', 'forecast', 'trend'],
            'Knowledge_Graph': ['knowledge graph', 'entity', 'relation', 'kg']
        }

        for domain, dom_keywords in domain_keywords.items():
            score = sum(1 for kw in dom_keywords if any(kw in k for k in keywords))
            if score >= 2:
                suggestions.append((domain, 0.7, f"keywords suggest {domain}"))

        # Also suggest adding subdirectory to most relevant existing category
        if domain_guess and domain_guess in ['Recsys', 'LLM', 'CV']:
            top_cat = {'Recsys': '01_Recsys', 'LLM': '03_LLM', 'CV': '04_CV'}.get(domain_guess)
            if top_cat:
                suggestions.append((
                    f"{top_cat}/{analysis['title'].replace(' ', '_')[:30]}/",
                    0.5,
                    f"specialized subcategory under {top_cat}"
                ))

        return sorted(suggestions, key=lambda x: x[1], reverse=True)[:3]


# Mock for JSONPage import issue
from pdfminer.pdfpage import PDFPage as JSONPage
