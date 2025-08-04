"""Generate presentation using PPT Agent."""

import os
import json
import tempfile
from copy import deepcopy
from dotenv import load_dotenv

import pptagent.induct as induct
from pptagent.document import Document
from pptagent.model_utils import ModelManager, parse_pdf
from pptagent.multimodal import ImageLabeler
from pptagent.presentation import Presentation
from pptagent.pptgen import PPTAgentAsync
from pptagent.utils import Config, ppt_to_images_async
from pptagent.induct import SlideInducter

load_dotenv()

async def generate_presentation(
    workspace_path: str,
    draft_path: str = None,
    source_path: str = None,
    output_path: str = None,
    num_slides: int = 10
):
    """Generate presentation from workspace files."""
    md_path = draft_path or os.path.join(workspace_path, "draft.md")
    output_file = output_path or os.path.join(workspace_path, "output.pptx")
    source_file = source_path or os.path.join(workspace_path, "source.pptx")

    models = ModelManager()
    assert await models.test_connections(), "Failed to communicate with model."

    RUNS_DIR = os.path.join(workspace_path, "exp")
    generation_config = Config(RUNS_DIR)
    pptx_config = Config(os.path.join(RUNS_DIR, "pptx"))
    parsedpdf_dir = os.path.join(RUNS_DIR, "pdf")
    ppt_image_folder = os.path.join(pptx_config.RUN_DIR, "slide_images")
    os.makedirs(pptx_config.RUN_DIR, exist_ok=True)
    os.makedirs(parsedpdf_dir, exist_ok=True)
    print("""
    temp_dir: {}
    generation_config: {}
    pptx_config: {}
    """.format(RUNS_DIR, generation_config, pptx_config))

    try:
        print("==presentation==")
        presentation = Presentation.from_file(source_file, pptx_config)
        template_image_folder = os.path.join(pptx_config.RUN_DIR, "slide_images")
        await ppt_to_images_async(source_file, ppt_image_folder)

        print("==labler==")
        labler = ImageLabeler(presentation, pptx_config)
        if not os.path.exists(os.path.join(pptx_config.RUN_DIR, "image_stats.json")):
            await labler.caption_images_async(models.vision_model)
            with open(
                os.path.join(pptx_config.RUN_DIR, "image_stats.json"),
                "w",
                encoding="utf-8",
            ) as f:
                json.dump(
                    labler.image_stats,
                    f,
                    ensure_ascii=False,
                    indent=4,
                )
        else:
            print("load exist")
            stats_path = os.path.join(pptx_config.RUN_DIR, "image_stats.json")
            with open(stats_path, encoding="utf-8") as f:
                image_stats = json.load(f)
            labler.apply_stats(image_stats)
        print("==PDF==")
        if not os.path.exists(md_path):
            text_content = parse_pdf(
                os.path.join(os.path.dirname(md_path), "draft.pdf"),
                parsedpdf_dir,
                models.marker_model,
            )
        else:
            with open(md_path, encoding="utf-8") as f:
                text_content = f.read()

        print("==Document==")
        refined_doc_path = os.path.join(parsedpdf_dir, "refined_doc.json")
        if not os.path.exists(refined_doc_path):
            source_doc = await Document.from_markdown_async(
                text_content,
                models.language_model,
                models.vision_model,
                pptx_config.RUN_DIR,
            )
            with open(refined_doc_path, "w", encoding="utf-8") as f:
                json.dump(
                    source_doc.to_dict(),
                    f,
                    ensure_ascii=False,
                    indent=4,
                )
        else:
            print("load exist")
            with open(refined_doc_path, encoding="utf-8") as f:
                source_doc = json.load(f)
            source_doc = Document.from_dict(source_doc, pptx_config.RUN_DIR)

        print("==save temp slide==")
        slide_induction_path = os.path.join(
            pptx_config.RUN_DIR, "slide_induction.json"
        )
        if not os.path.exists(slide_induction_path):
            deepcopy(presentation).save(
                os.path.join(pptx_config.RUN_DIR, "temp.pptx"),
                layout_only=True
            )
            await ppt_to_images_async(
                os.path.join(pptx_config.RUN_DIR, "temp.pptx"),
                os.path.join(pptx_config.RUN_DIR, "template_images")
            )
            slide_inducter = induct.SlideInducterAsync(
                presentation,
                template_image_folder,
                os.path.join(pptx_config.RUN_DIR, "template_images"),
                pptx_config,
                models.image_model,
                models.language_model,
                models.vision_model,
            )
            layout_induction = await slide_inducter.layout_induct()
            slide_induction = await slide_inducter.content_induct(
                layout_induction
            )
            with open(
                slide_induction_path,
                "w",
                encoding="utf-8",
            ) as f:
                json.dump(
                    slide_induction,
                    f,
                    ensure_ascii=False,
                    indent=4,
                )
        else:
            print("load exist")
            with open(slide_induction_path, encoding="utf-8") as f:
                slide_induction = json.load(f)

        print("==PPTAgentAsync==")
        ppt_agent = PPTAgentAsync(
            models.text_model,
            models.language_model,
            models.vision_model,
            error_exit=False,
            retry_times=5,
        )

        print("==set_reference==")
        ppt_agent.set_reference(
            pptx_config,
            slide_induction,
            presentation,
        )

        print("==generate_pres==")
        prs, _ = await ppt_agent.generate_pres(
            source_doc=source_doc,
            num_slides=num_slides,
        )
        prs.save(output_file)
        print(f"PPT Generated: {output_file}")

    except Exception as e:
        print(f"Error：{str(e)}")
        raise

if __name__ == "__main__":
    import asyncio
    import argparse

    parser = argparse.ArgumentParser(description="Create PPT")
    parser.add_argument(
        "--workspace",
        required=True,
        help="workspace directory containing project files and artifacts"
    )
    parser.add_argument("--draft", help="path to draft.md file")
    parser.add_argument("--source", help="path to source.pptx file")
    parser.add_argument("--output", help="path to output.pptx file")
    parser.add_argument(
        "--slides", type=int, default=12, help="slide numbers"
    )

    args = parser.parse_args()
    asyncio.run(generate_presentation(
        workspace_path=args.workspace,
        draft_path=args.draft,
        source_path=args.source,
        output_path=args.output,
        num_slides=args.slides
    ))
