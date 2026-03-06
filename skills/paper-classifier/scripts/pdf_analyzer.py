#!/usr/bin/env python3
"""
PDF Analyzer for paper classification.

Extracts metadata and text content from PDF files to determine topic/category.
"""

import re
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from pdfminer.high_level import extract_text
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfparser import PDFParser


class PDFAnalyzer:
    """Analyzes PDF files to extract information for classification."""

    # Common academic venues and their typical domains
    VENUE_KEYWORDS = {
        'recsys': ['recsys', 'recommender systems', 'kdd', 'www', 'cikm', 'sigir', 'recommenders'],
        'ir': ['sigir', 'cikm', 'ecir', 'wsp', 'information retrieval', 'search'],
        'llm': ['acl', 'emnlp', 'naacl', 'coling', 'neural', 'transformer', 'bert', 'gpt', 'llm'],
        'cv': ['cvpr', 'iccv', 'eccv', 'computer vision', 'visual', 'image'],
        'ml': ['icml', 'neurips', 'iclr', 'machine learning', 'deep learning']
    }

    def __init__(self, pdf_path: str):
        """
        Initialize analyzer for a PDF file.

        Args:
            pdf_path: Path to PDF file
        """
        self.pdf_path = Path(pdf_path)
        self.filename = self.pdf_path.name
        self.text_content = ""
        self.metadata = {}
        self.analysis_cache = {}

    def analyze(self) -> Dict[str, Any]:
        """
        Perform full analysis of the PDF.

        Returns:
            Dictionary with analysis results:
            - title (extracted or from filename)
            - year (extracted or None)
            - text_sample (first ~2000 chars)
            - word_count
            - keywords (list)
            - venue_guess (estimated venue)
            - domain_guess (estimated domain)
            - has_abstract (bool)
            - has_introduction (bool)
        """
        if self.analysis_cache:
            return self.analysis_cache

        result = {
            "filename": self.filename,
            "title": self._extract_title(),
            "year": self._extract_year(),
            "text_sample": "",
            "word_count": 0,
            "keywords": [],
            "venue_guess": None,
            "domain_guess": None,
            "has_abstract": False,
            "has_introduction": False,
            "extraction_success": False
        }

        try:
            # Extract text (first 5 pages max to save time)
            self.text_content = self._extract_text_sample(max_pages=5)
            result["text_sample"] = self.text_content[:2000]
            result["word_count"] = len(self.text_content.split())
            result["extraction_success"] = True

            # Extract metadata if available
            result["metadata"] = self._extract_metadata()

            # Analyze content
            result["keywords"] = self._extract_keywords()
            result["venue_guess"] = self._guess_venue()
            result["domain_guess"] = self._guess_domain()
            result["has_abstract"] = self._has_section("abstract")
            result["has_introduction"] = self._has_section("introduction")

        except Exception as e:
            result["error"] = str(e)
            result["extraction_success"] = False

        self.analysis_cache = result
        return result

    def _extract_title(self) -> str:
        """Extract title from filename or PDF content."""
        # Try filename first: 2023-BART-Pretraining.pdf → BART Pretraining
        name_without_ext = self.filename.replace('.pdf', '')

        # Remove year prefix
        name = re.sub(r'^\d{4}[-_]\s*', '', name_without_ext)

        # Replace hyphens/underscores with spaces
        name = re.sub(r'[-_]', ' ', name).strip()

        # If filename is too short or generic, try PDF content
        if len(name.split()) < 2 or name.lower() in ['paper', 'document', 'untitled']:
            # Could extract from PDF first page, but for now return filename-based
            pass

        return name

    def _extract_year(self) -> Optional[int]:
        """Extract year from filename."""
        match = re.search(r'(\d{4})', self.filename)
        if match:
            year = int(match.group(1))
            # Validate reasonable range
            if 1980 <= year <= 2030:
                return year
        return None

    def _extract_text_sample(self, max_pages: int = 5) -> str:
        """
        Extract text from first N pages of PDF.

        Args:
            max_pages: Maximum number of pages to extract

        Returns:
            Extracted text as string
        """
        text_parts = []

        try:
            with open(self.pdf_path, 'rb') as fp:
                parser = PDFParser(fp)
                document = PDFDocument(parser)

                for i, page in enumerate(PDFPage.create_pages(document)):
                    if i >= max_pages:
                        break

                    try:
                        page_text = extract_text(fp, page_numbers=[i])
                        if page_text:
                            text_parts.append(page_text)
                    except Exception:
                        # Skip problematic pages
                        continue

        except Exception as e:
            raise Exception(f"Failed to extract text: {str(e)}")

        return "\n".join(text_parts)

    def _extract_metadata(self) -> Dict[str, Any]:
        """Extract PDF metadata (author, title, etc.)."""
        metadata = {}

        try:
            with open(self.pdf_path, 'rb') as fp:
                parser = PDFParser(fp)
                document = PDFDocument(parser)

                if document.info:
                    for key, value in document.info.items():
                        if isinstance(value, bytes):
                            try:
                                value = value.decode('utf-8', errors='ignore')
                            except:
                                value = str(value)
                        metadata[key] = value
        except:
            pass

        return metadata

    def _extract_keywords(self) -> list:
        """Extract topic keywords from filename and text."""
        keywords = []

        # From filename
        filename_lower = self.filename.lower()
        potential_keywords = [
            'retrieval', 'recommend', 'ranking', 'ctr', 'ranking',
            'transformer', 'attention', 'bert', 'gpt', 'llm',
            'vision', 'image', 'classification', 'detection',
            'contrastive', 'self-supervised', 'ssl',
            'sequence', 'user model', 'behavior',
            'survey', 'review', 'overview'
        ]

        for kw in potential_keywords:
            if kw in filename_lower:
                keywords.append(kw)

        # From text sample
        text_lower = self.text_content.lower()
        word_freq = {}
        for kw in potential_keywords:
            count = text_lower.count(kw)
            if count > 0:
                word_freq[kw] = count

        # Sort by frequency and add top keywords
        sorted_keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        for kw, count in sorted_keywords[:5]:
            if kw not in keywords:
                keywords.append(kw)

        return list(set(keywords))

    def _guess_venue(self) -> Optional[str]:
        """Guess likely publication venue from filename/content."""
        filename_lower = self.filename.lower()
        text_sample_lower = self.text_content.lower()

        # Known conference/journal patterns
        venues = {
            'NeurIPS': ['neurips', 'nips'],
            'ICML': ['icml'],
            'ICLR': ['iclr'],
            'KDD': ['kdd'],
            'SIGIR': ['sigir'],
            'CVPR': ['cvpr'],
            'ACL': ['acl', 'emnlp', 'naacl'],
            'WWW': ['www'],
            'CIKM': ['cikm'],
            'ECIR': ['ecir']
        }

        for venue, patterns in venues.items():
            for pattern in patterns:
                if pattern in filename_lower or pattern in text_sample_lower[:5000]:
                    return venue

        return None

    def _guess_domain(self) -> Optional[str]:
        """Guess primary domain based on keywords."""
        keywords = [kw.lower() for kw in self._extract_keywords()]

        domain_scores = {
            'Recsys': ['recommend', 'recsys', 'ctr', 'ranking', 'user', 'personalization'],
            'IR_Search': ['retrieval', 'search', 'query', 'document', 'passage'],
            'LLM': ['transformer', 'bert', 'gpt', 'llm', 'language model', 'attention', 'pretrain'],
            'CV': ['vision', 'image', 'visual', 'classification', 'detection', 'segmentation'],
            'ML_Foundation': ['learning', 'neural', 'optimization', 'regularization']
        }

        scores = {}
        for domain, domain_keywords in domain_scores.items():
            score = sum(1 for kw in keywords if any(dk in kw for dk in domain_keywords))
            if score > 0:
                scores[domain] = score

        if scores:
            return max(scores, key=scores.get)
        return None

    def _has_section(self, section_name: str) -> bool:
        """Check if PDF likely contains a specific section."""
        text_lower = self.text_content.lower()
        # Look for section header patterns
        patterns = [
            f"\n{section_name}\n",
            f"\n{section_name}. ",
            f"\n1. {section_name}",
            f"\n2. {section_name}",
            section_name + " introduction" if section_name == "introduction" else None
        ]

        for pattern in patterns:
            if pattern and pattern in text_lower:
                return True

        return False

    def get_keyword_density(self, keyword: str) -> float:
        """
        Calculate density of a keyword in the text.

        Args:
            keyword: Keyword to count

        Returns:
            Density (0.0 - 1.0)
        """
        if not self.text_content:
            return 0.0

        words = self.text_content.lower().split()
        total_words = len(words)

        if total_words == 0:
            return 0.0

        keyword_lower = keyword.lower()
        count = sum(1 for word in words if keyword_lower in word)

        return count / total_words

    def get_text_sample(self, length: int = 1000) -> str:
        """Get a text sample of specified length."""
        return self.text_content[:length]

    @property
    def keywords(self):
        """Accessor for extracted keywords."""
        if not self.analysis_cache:
            self.analyze()
        return self.analysis_cache.get("keywords", [])

    @property
    def word_count(self):
        """Accessor for word count."""
        if not self.analysis_cache:
            self.analyze()
        return self.analysis_cache.get("word_count", 0)


if __name__ == "__main__":
    # Test analyzer
    import sys
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
        analyzer = PDFAnalyzer(pdf_path)
        result = analyzer.analyze()

        print(f"Analyzing: {pdf_path}")
        print(f"Title: {result['title']}")
        print(f"Year: {result['year']}")
        print(f"Word count: {result['word_count']}")
        print(f"Keywords: {', '.join(result['keywords'])}")
        print(f"Domain guess: {result['domain_guess']}")
        print(f"Venue guess: {result['venue_guess']}")
        print(f"\nText sample:\n{result['text_sample'][:500]}...")
