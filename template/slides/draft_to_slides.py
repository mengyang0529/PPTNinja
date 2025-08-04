"""
Module for converting a markdown draft into PPT slides using a style template.
"""

import argparse
import json
from datetime import datetime
from pathlib import Path
from template.slides.presentation_builder import PresentationBuilder
from template.slides.markdown_parser import parse_markdown_sections

def convert_markdown_to_slides(markdown_file: str, output_file: str, style_file: str = None):
    """
    Convert a Markdown file to PPT slides.

    Args:
        markdown_file (str): Markdown file path.
        output_file (str): Output PPT file path.
        style_file (str, optional): Custom style file path.

    Returns:
        None
    """
    # Read Markdown file
    with open(markdown_file, 'r', encoding='utf-8') as f:
        markdown_content = f.read()

    # Parse Markdown content into sections
    sections = parse_markdown_sections(markdown_content)

    # Create PPT generator instance
    base_dir = Path(__file__).resolve().parent
    template_file = Path(style_file) if style_file else base_dir / "style.json"
    if not template_file.exists():
        raise FileNotFoundError(f"Style file not found: {template_file}")

    builder = PresentationBuilder(template_file)

    # Create slides in sections order
    slides = []
    current_section = None

    for section in sections:
        section_type = section.get("type", "")
        if section_type == "Cover":
            slides.append(("Cover", {
                "PresentationTitle": section.get("title", ""),
                "Date": datetime.now().strftime("%Y/%m/%d"),
                "Cover": None,
                "Logo": None
            }))
            continue
        elif section_type == "Section":
            current_section = section.get("title", "")
            slides.append(("Section", {
                "SectionHeader": current_section
            }))
            continue

        elif section_type == "Content":
            # section["content"] is already a list of content items
            if "content" in section:
                content_list = section["content"]
            else:
                content_list = []
            slides.append(("Content", {
                "ContentTitle": current_section or section.get("title", ""),
                "FreeText": content_list,
                "Icon": None
            }))
            continue
        elif section_type == "Blank":
            slides.append(("Blank", {
                "ThankYou": "Thank You"
            }))
            continue
        else:
            print(f"[WARN] Unknown section type: {section_type}")

    # Create presentation
    print("Starting to create presentation...")
    for layout_name, content in slides:
        builder.create_slide(layout_name, content)

    builder.save(output_file)

def main():
    """
    Main function to handle CLI arguments and run the converter.
    """
    parser = argparse.ArgumentParser(description='Convert Markdown draft to PPT slides')
    parser.add_argument('--draft', required=True, help='Input Markdown draft file path')
    parser.add_argument('--output-file', required=True, help='Output PPTX file path')
    parser.add_argument('--style-file', help='Custom style.json file path')
    args = parser.parse_args()

    convert_markdown_to_slides(args.draft, args.output_file, args.style_file)
    print("✨ PPT generation completed!")

if __name__ == '__main__':
    main()
