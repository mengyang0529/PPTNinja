# pptx_presentation_builder.py
"""PPTX presentation builder and layout classes."""

import json
from dataclasses import dataclass
from typing import Literal, Optional, Dict, List, Tuple, Union, Any
from pathlib import Path
from pptx import Presentation  # type: ignore
from pptx.util import Emu, Pt  # type: ignore
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE  # type: ignore
from pptx.enum.text import PP_ALIGN, MSO_VERTICAL_ANCHOR, MSO_AUTO_SIZE  # type: ignore
from pptx.dml.color import RGBColor  # type: ignore


def rgb_hex_to_color(hex_str: str):
    """Convert hexadecimal color string to RGBColor object."""
    return RGBColor.from_string(hex_str.upper())


@dataclass
class Element:
    """Base class for PPT elements."""
    name: str
    content: Union[str, List[str]]
    element_type: Literal["text_box", "box", "image"]
    shape: Dict[str, int]  # left, top, width, height in EMU
    font: Optional[Dict[str, Union[str, int]]] = None  # name, size
    align: Optional[str] = None
    vertical_align: Optional[str] = None
    fill: Optional[Dict[str, str]] = None  # Fill properties
    level: int = 0  # Indentation level for list items
    is_bold: bool = False

    def to_dict(self) -> Dict:
        """Convert element to dictionary format."""
        result = {
            "name": self.name,
            "type": self.element_type,
            "shape": self.shape
        }
        if isinstance(self.content, list):
            result["text"] = [{
                "text": item,
                "level": self.level,
                "bold": self.is_bold
            } for item in self.content]
        else:
            result["text"] = self.content

        if self.font:
            result["font"] = self.font
        if self.align:
            result["align"] = self.align
        if self.vertical_align:
            result["vertical_align"] = self.vertical_align
        if self.fill:
            result["fill"] = self.fill

        return result


@dataclass
class Layout:
    """PPT layout class."""
    name: str
    elements: List[Element]
    background_color: Optional[str] = None

    def to_dict(self) -> Dict:
        """Convert layout to dictionary format."""
        result = {
            "slide_name": self.name,
            "shapes": [element.to_dict() for element in self.elements]
        }
        if self.background_color:
            result["background_color"] = self.background_color
        return result


class PresentationBuilder:
    """PPT generator class."""
    ALIGN_MAP = {
        'left': PP_ALIGN.LEFT,
        'center': PP_ALIGN.CENTER,
        'right': PP_ALIGN.RIGHT,
        'justify': PP_ALIGN.JUSTIFY,
        'distribute': PP_ALIGN.DISTRIBUTE,
        'thai_distribute': PP_ALIGN.THAI_DISTRIBUTE,
    }
    VERTICAL_ALIGN_MAP = {
        'top': MSO_VERTICAL_ANCHOR.TOP,
        'middle': MSO_VERTICAL_ANCHOR.MIDDLE,
        'bottom': MSO_VERTICAL_ANCHOR.BOTTOM,
    }

    def __init__(self, template_path: Optional[Path] = None):
        """Initialize the PresentationBuilder."""
        self.presentation = Presentation()
        self.layouts: Dict[str, Layout] = {}
        self.bullet_styles: Dict[str, Dict] = {}
        self.slide_width: Optional[int] = None
        self.slide_height: Optional[int] = None
        if template_path:
            self.load_template(template_path)

    def load_template(self, template_path: Path):
        """Load template configuration."""
        with open(template_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            self.slide_width = config.get('slide_width')
            self.slide_height = config.get('slide_height')
            if self.slide_width and self.slide_height:
                self.presentation.slide_width = self.slide_width
                self.presentation.slide_height = self.slide_height
            self.bullet_styles = config.get('bullet_styles', {})
            for layout_data in config.get('layout', []):
                layout = Layout(
                    name=layout_data['slide_name'],
                    background_color=layout_data.get('background_color'),
                    elements=[]
                )
                for shape_data in layout_data.get('shapes', []):
                    element = Element(
                        name=shape_data['name'],
                        content=shape_data.get('text', ''),
                        element_type=shape_data['type'],
                        shape=shape_data['shape'],
                        font=shape_data.get('font'),
                        align=shape_data.get('align'),
                        vertical_align=shape_data.get('vertical_align'),
                        fill=shape_data.get('fill')
                    )
                    layout.elements.append(element)
                self.layouts[layout.name] = layout

    def create_slide(self, layout_name: str, content: Optional[Dict[str, Any]] = None) -> Tuple[Layout, Any]:
        """Create new slide."""
        if layout_name not in self.layouts:
            raise ValueError(f"Unknown layout type: {layout_name}")
        layout = self.layouts[layout_name]
        slide = self.presentation.slides.add_slide(
            self.presentation.slide_layouts[6]
        )
        if layout.background_color:
            fill = slide.background.fill
            fill.solid()
            fill.fore_color.rgb = rgb_hex_to_color(layout.background_color)
        if content:
            for element in layout.elements:
                if element.name in content:
                    if element.element_type == "image":
                        image_path = self._resolve_image_path(layout_name, element.name)
                        element.content = (
                            str(image_path) if image_path and image_path.exists() else None
                        )
                        if element.content is None:
                            print(
                                f"⚠️ Warning: Missing image for '{element.name}', will use placeholder shape instead."
                            )
                    else:
                        element.content = content[element.name]
                    self.add_element(slide, element)
        return layout, slide

    def _resolve_image_path(self, layout_name: str, element_name: str) -> Optional[Path]:
        """Resolve image path for a given slide and element name."""
        root = Path(__file__).parent
        if layout_name == "Cover" and element_name in ["Cover", "Logo"]:
            return root / f"{element_name.lower()}.png"
        if layout_name == "Content" and element_name == "Icon":
            return root / "icon.png"
        return None

    def add_element(self, slide: Any, element: Element):
        """Add an element to the slide."""
        if element.element_type == "text_box":
            self._add_text_box(slide, element)
        elif element.element_type == "box":
            self._add_box(slide, element)
        elif element.element_type == "image":
            self._add_image(slide, element)

    def _add_text_box(self, slide: Any, element: Element):
        """Add a text box element to the slide."""
        shape = slide.shapes.add_textbox(
            Emu(element.shape['left']),
            Emu(element.shape['top']),
            Emu(element.shape['width']),
            Emu(element.shape['height'])
        )
        text_frame = shape.text_frame
        text_frame.word_wrap = True
        text_frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
        text_frame.vertical_anchor = MSO_VERTICAL_ANCHOR.TOP
        self._fill_text_content(text_frame, element)
        self._set_paragraph_style(text_frame, element)

    def _add_box(self, slide: Any, element: Element):
        """Add a rectangle box element to the slide."""
        shape = slide.shapes.add_shape(
            MSO_AUTO_SHAPE_TYPE.RECTANGLE,
            Emu(element.shape['left']),
            Emu(element.shape['top']),
            Emu(element.shape['width']),
            Emu(element.shape['height'])
        )
        if element.fill and element.fill.get('color'):
            shape.fill.solid()
            shape.fill.fore_color.rgb = rgb_hex_to_color(element.fill['color'])
        text_frame = shape.text_frame
        text_frame.word_wrap = True
        self._fill_text_content(text_frame, element)
        self._set_paragraph_style(text_frame, element)

    def _add_image(self, slide: Any, element: Element):
        """Add an image element or placeholder to the slide."""
        image_path = element.content
        if isinstance(image_path, str) and Path(image_path).exists():
            slide.shapes.add_picture(
                image_path,
                Emu(element.shape['left']),
                Emu(element.shape['top']),
                Emu(element.shape['width']),
                Emu(element.shape['height'])
            )
        else:
            shape = slide.shapes.add_shape(
                MSO_AUTO_SHAPE_TYPE.RECTANGLE,
                Emu(element.shape['left']),
                Emu(element.shape['top']),
                Emu(element.shape['width']),
                Emu(element.shape['height'])
            )
            shape.fill.background()
            shape.line.width = Pt(1)
            shape.line.dash_style = 3
            text_frame = shape.text_frame
            text_frame.vertical_anchor = MSO_VERTICAL_ANCHOR.MIDDLE
            p = text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            p.text = f"Missing image: {element.name}"

    def _fill_text_content(self, text_frame: Any, element: Element):
        """Fill text_frame content based on element's content and style."""
        if isinstance(element.content, list):
            text_frame.clear()
            for i, item in enumerate(element.content):
                p = (
                    text_frame.add_paragraph() if i > 0 else text_frame.paragraphs[0]
                )
                if isinstance(item, dict):
                    if item.get('level', 0) > 0:
                        p.level = item['level']
                        level_style = self.bullet_styles.get(
                            f"level{item['level']}", {}
                        )
                        p.text = level_style.get("marker", "• ")
                        if level_style.get("font"):
                            for run in p.runs:
                                run.font.name = level_style["font"].get(
                                    "name", "Helvetica Neue"
                                )
                                run.font.size = Pt(
                                    level_style["font"].get("size", 24)
                                )
                    run = p.add_run()
                    run.text = item.get('text', '')
                    if item.get('bold'):
                        run.font.bold = True
                else:
                    p.text = str(item)
                if element.font:
                    for run in p.runs:
                        run.font.name = element.font.get('name', 'Helvetica Neue')
                        run.font.size = Pt(element.font.get('size', 24))
                        if element.font.get('color'):
                            run.font.fill.solid()
                            run.font.fill.fore_color.rgb = rgb_hex_to_color(
                                element.font['color']
                            )
        else:
            p = text_frame.paragraphs[0]
            p.text = str(element.content)
            if element.font:
                run = p.runs[0]
                run.font.name = element.font.get('name', 'Helvetica Neue')
                run.font.size = Pt(element.font.get('size', 24))
                if element.font.get('color'):
                    run.font.fill.solid()
                    run.font.fill.fore_color.rgb = rgb_hex_to_color(element.font['color'])

    def _set_paragraph_style(self, text_frame: Any, element: Element):
        """Set paragraph style for the given text_frame."""
        if element.align:
            align = self.ALIGN_MAP.get(
                element.align.lower(), PP_ALIGN.LEFT
            )
            text_frame.paragraphs[0].alignment = align
        if element.vertical_align:
            v_align = self.VERTICAL_ALIGN_MAP.get(
                element.vertical_align.lower(), MSO_VERTICAL_ANCHOR.TOP
            )
            text_frame.vertical_anchor = v_align

    def save(self, output_path: str):
        """Save the PPTX presentation to the specified path."""
        self.presentation.save(output_path)
