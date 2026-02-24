"""
Memo text file parser for WORKS board uploader.
Parses key:value format memos with multiline body support.
"""

from dataclasses import dataclass, field
from typing import Optional
import config


@dataclass
class MemoData:
    """Holds all parsed form field values from a memo file."""
    # Checkbox / radio fields
    노출여부: str = ""
    카테고리: str = ""
    market: str = ""
    location: str = ""
    year: str = ""

    # Text fields
    제목: str = ""
    뉴스제목: str = ""
    뉴스카테고리명: str = ""
    뉴스카테고리체크: str = "HAEMA NEWS"
    프로젝트명: str = ""
    제목_영문: str = ""
    고객사: str = ""
    대지위치: str = ""
    용도: str = ""
    대지면적: str = ""
    건축면적: str = ""
    연면적: str = ""
    규모: str = ""
    세대: str = ""
    설계준공: str = ""

    # Multiline body
    설계소묘: str = ""

    @property
    def market_english(self) -> str:
        """Convert Korean market name to English checkbox label."""
        return config.MARKET_MAPPING.get(self.market, "")

    @property
    def year_range(self) -> str:
        """Convert year to the matching checkbox range label."""
        try:
            yr = int(self.year)
        except (ValueError, TypeError):
            return ""
        for (low, high), label in config.YEAR_RANGE_MAPPING.items():
            if low <= yr <= high:
                return label
        return ""


# Mapping from memo file keys to MemoData field names
_KEY_MAP = {
    "노출여부": "노출여부",
    "카테고리": "카테고리",
    "MARKET": "market",
    "LOCATION": "location",
    "Year": "year",
    "프로젝트명": "프로젝트명",
    "제목_영문": "제목_영문",
    "고객사": "고객사",
    "대지위치": "대지위치",
    "용도": "용도",
    "대지면적": "대지면적",
    "건축면적": "건축면적",
    "연면적": "연면적",
    "규모": "규모",
    "세대": "세대",
    "설계/준공": "설계준공",
}


class MemoParser:
    """Parses a memo text file into MemoData."""

    @staticmethod
    def parse(file_path: str) -> MemoData:
        """
        Parse a memo file and return populated MemoData.

        The file format is key:value pairs, one per line.
        Lines after '설계소묘:' are treated as multiline body text.
        Encoding: tries UTF-8 first, falls back to CP949 for Korean Windows.
        """
        text = MemoParser._read_file(file_path)
        return MemoParser._parse_text(text)

    @staticmethod
    def _read_file(file_path: str) -> str:
        """Read file with encoding fallback."""
        for encoding in ("utf-8", "cp949", "euc-kr"):
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    return f.read()
            except (UnicodeDecodeError, UnicodeError):
                continue
        raise ValueError(f"파일 인코딩을 인식할 수 없습니다: {file_path}")

    @staticmethod
    def _parse_text(text: str) -> MemoData:
        """Parse memo text content into MemoData."""
        memo = MemoData()
        lines = text.splitlines()
        in_body = False
        body_lines = []

        memo.제목 = MemoParser._extract_title_from_intro(lines)
        memo.뉴스제목 = MemoParser._extract_news_title_from_intro(lines)
        memo.뉴스카테고리명 = MemoParser._extract_news_category_name(text, lines)
        memo.뉴스카테고리체크 = MemoParser._extract_news_category_checkbox(text)

        for line in lines:
            stripped = line.strip()

            # Check for 설계소묘 section start
            if stripped.startswith("설계소묘"):
                in_body = True
                # If there's content after the colon on the same line
                after_colon = stripped.split(":", 1)[-1].strip() if ":" in stripped else ""
                if after_colon:
                    body_lines.append(after_colon)
                continue

            if in_body:
                body_lines.append(line.rstrip())
                continue

            # Parse key:value pairs
            if ":" not in stripped or not stripped:
                continue

            key, value = stripped.split(":", 1)
            key = key.strip()
            value = value.strip()

            field_name = _KEY_MAP.get(key)
            if field_name and hasattr(memo, field_name):
                setattr(memo, field_name, value)

        # Join body lines, stripping leading/trailing blank lines
        body_text = "\n".join(body_lines).strip()
        memo.설계소묘 = body_text

        return memo

    @staticmethod
    def _extract_title_from_intro(lines: list[str]) -> str:
        """
        Extract WORKS title from the first non-empty line.

        Rule:
        - Use text between '해마건축이' and '에 당선되었습니다.'.
        - If markers are missing or malformed, return empty string.
        """
        first_line = next((line.strip() for line in lines if line.strip()), "")
        if not first_line:
            return ""

        start_marker = "해마건축이"
        end_marker = "에 당선되었습니다."
        start_idx = first_line.find(start_marker)
        end_idx = first_line.find(end_marker)
        if start_idx == -1 or end_idx == -1:
            return ""

        start_idx += len(start_marker)
        if start_idx >= end_idx:
            return ""

        return first_line[start_idx:end_idx].strip()

    @staticmethod
    def _extract_news_title_from_intro(lines: list[str]) -> str:
        """
        Extract NEWS title from the first non-empty line.

        Rules:
        - Base text: after '해마건축이'
        - Action text: word before '되었습니다'
        - Final title: '<base> <action>'

        Examples:
        - '해마건축이 대구대공원 ... 설계공모에 당선되었습니다.'
          -> '대구대공원 ... 설계공모 당선'
        - '해마건축이 설계한 전주수목원 ...이 준공되었습니다'
          -> '전주수목원 ... 준공'
        """
        import re

        first_line = next((line.strip() for line in lines if line.strip()), "")
        if not first_line:
            return ""

        # Pattern 1: "... 에 OO되었습니다"
        m = re.search(r"해마건축이\s*(.+?)에\s*([가-힣A-Za-z]+?)되었습니다\.?$", first_line)
        if m:
            base = (m.group(1) or "").strip()
            action = (m.group(2) or "").strip()
            return f"{base} {action}".strip()

        # Pattern 2: "... [이/가/은/는] OO되었습니다"
        m = re.search(
            r"해마건축이\s*(?:설계한\s*)?(.+?)[이가은는]\s*([가-힣A-Za-z]+?)되었습니다\.?$",
            first_line,
        )
        if m:
            base = (m.group(1) or "").strip()
            action = (m.group(2) or "").strip()
            return f"{base} {action}".strip()

        return ""

    @staticmethod
    def _extract_news_category_name(text: str, lines: list[str]) -> str:
        """
        Extract NEWS category name from memo content.

        Rules:
        - In first sentence:
          '당선' -> '당선소식'
          '준공' -> '준공소식'
          '수주' -> '수주소식'
        - In whole text:
          contains one of ('성료', '개최', '세미나', '프로그램', '개설') -> '해마소식'
          contains '수상' -> '수상소식'
        """
        first_line = next((line.strip() for line in lines if line.strip()), "")
        whole = text or ""

        if "당선" in first_line:
            return "당선소식"
        if "준공" in first_line:
            return "준공소식"
        if "수주" in first_line:
            return "수주소식"
        if any(keyword in whole for keyword in ("기자", "신문", "뉴스")):
            return "언론보도"
        if any(keyword in whole for keyword in ("성료", "개최", "세미나", "프로그램", "개설")):
            return "해마소식"
        if "수상" in whole:
            return "수상소식"
        return ""

    @staticmethod
    def _extract_news_category_checkbox(text: str) -> str:
        """
        Decide NEWS category checkbox label.

        - If memo contains '기자', '신문', or '뉴스' -> 'PRESS RELEASE'
        - Otherwise -> 'HAEMA NEWS'
        """
        whole = text or ""
        if any(keyword in whole for keyword in ("기자", "신문", "뉴스")):
            return "PRESS RELEASE"
        return "HAEMA NEWS"
