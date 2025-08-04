"""
Markdown parser module for structured slide generation.
"""

import re
from typing import Dict, List, Any, Tuple


def parse_content_line(line: str) -> Tuple[int, str, bool]:
    """
    Parse a content line, return indentation level, text content and bold status.

    Args:
        line: Single line of text content.

    Returns:
        Tuple[int, str, bool]: (indentation level, processed text, bold status)
    """
    level = 0
    content = line.strip()
    is_bold = False

    # Ordered and unordered list detection
    if re.match(r'^\s*-\s+.+$', line) and not re.match(r'^\s{2,}-\s+.+$', line):
        level = 1
        content = re.sub(r'^\s*-\s+', '', line)
    elif re.match(r'^\s*\d+\.\s+.+$', line):
        level = 2
        content = re.sub(r'^\s*\d+\.\s+', '', line)
    elif re.match(r'^\s{2,}-\s+.+$', line):
        level = 3
        content = re.sub(r'^\s{2,}-\s+', '', line)

    # Detect full-line bold (strict)
    bold_match = re.match(r'^\*\*(.+)\*\*$', content)
    if bold_match:
        content = bold_match.group(1)
        is_bold = True

    return level, content.strip(), is_bold


def parse_markdown_sections(markdown_content: str) -> List[Dict[str, Any]]:
    """
    Parse Markdown content into hierarchical sections.

    Args:
        markdown_content: Raw Markdown text.

    Returns:
        List[Dict[str, Any]]: List of parsed sections.
    """
    sections = []
    current_section = None
    current_content = []
    current_type = None
    has_subsection = False

    lines = markdown_content.split('\n')
    for line in lines:
        line = line.rstrip()

        # Level 1 heading (#)
        h1 = re.match(r'^#\s+(.+)$', line)
        if h1:
            if current_section:
                sections.extend(
                    _process_current_section(current_section, current_content, current_type)
                )
            current_section = h1.group(1)
            current_content = []
            current_type = 'Cover'
            continue

        # Level 2 heading (##)
        h2 = re.match(r'^##\s+(.+)$', line)
        if h2:
            if current_section:
                sections.extend(
                    _process_current_section(current_section, current_content, current_type)
                )
            current_section = h2.group(1)
            current_content = []
            current_type = 'Section'
            continue

        # Level 3+ heading (###, ####, etc)
        h3 = re.match(r'^#{3,}\s+(.+)$', line)
        if h3:
            if current_section:
                sections.extend(
                    _process_current_section(current_section, current_content, current_type)
                )
            current_section = h3.group(1)
            current_content = []
            current_type = 'Content'
            continue

        # Skip separators
        if re.match(r'^-{3,}$', line.strip()):
            continue

        # Process normal content lines
        if current_section and line.strip() and not line.strip().startswith('**Note**:'):
            level, text, is_bold = parse_content_line(line)
            if level == 1:
                prefix = "• "
            elif level == 2:
                prefix = "  - "
            elif level == 3:
                prefix = "    ○ "
            else:
                prefix = ""
            content_item = {
                "text": f"{prefix}{text}",
                "bold": is_bold,
                "level": level
            }
            current_content.append(content_item)

    # Process the last section
    if current_section:
        sections.extend(
            _process_current_section(current_section, current_content, current_type)
        )

    # Optionally add blank page
    sections.append({"type": "Blank"})

    return sections


def _process_current_section(
    title: str,
    content: List[Dict[str, Any]],
    slide_type: str,
) -> List[Dict[str, Any]]:
    """
    Process current section content.

    Args:
        title: Section title.
        content: Section content list.
        slide_type: Slide type.

    Returns:
        List[Dict[str, Any]]: List of processed sections.
    """
    result = [{"title": title, "type": slide_type}]
    if content:
        result.append({
            "title": title,
            "content": content,
            "type": "Content"
        })
    return result
