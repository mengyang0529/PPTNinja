#!/usr/bin/env python3
"""Launch ninja script for PPT generation pipeline."""

import sys
import argparse
import subprocess
import shutil
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass

@dataclass
class PipelineConfig:
    """Configuration for the PPT-Ninja pipeline."""
    template_dir: str
    model: str
    output_dir: str
    slides_count: int
    skip_steps: List[str]
    style_file: Optional[str]
    idea_reflections: int
    review_reflections: int
    draft_reflections: int
    temperature: float

    @classmethod
    def from_args(cls, args: argparse.Namespace) -> 'PipelineConfig':
        """Create a configuration from command line arguments."""
        return cls(
            template_dir=args.template_dir,
            model=args.model,
            output_dir=args.output_dir,
            slides_count=args.slides,
            skip_steps=args.skip_steps,
            style_file=args.style_file,
            idea_reflections=args.idea_reflections,
            review_reflections=args.review_reflections,
            draft_reflections=args.draft_reflections,
            temperature=args.temperature
        )

class PresentationPipeline:
    """Manages the presentation generation pipeline."""

    def __init__(self, config: PipelineConfig):
        """Initialize the pipeline with configuration.

        Args:
            config: Pipeline configuration object
        """
        self.config = config
        self.output_dir = Path(config.output_dir)
        self.template_dir = Path(config.template_dir)

        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def run_command(self, command: List[str], description: str) -> None:
        """Execute a command with error handling.

        Args:
            command: Command and its arguments as a list
            description: Description of what the command does

        Raises:
            subprocess.CalledProcessError: If command execution fails
        """
        print(f"\n{description}...")
        try:
            subprocess.run(command, check=True)
        except subprocess.CalledProcessError as e:
            print(f"Error executing {description}: {e}", file=sys.stderr)
            raise

    def generate_proposals(self) -> None:
        """Generate initial presentation proposals."""
        if "proposals" in self.config.skip_steps:
            return

        command = [
            "python", "-m", "multi_agent.ideaninja.generate_ideas",
            "--prompt", str(self.template_dir / "prompts/submitter.json"),
            "--output", str(self.output_dir / "proposals.json"),
            "--model", self.config.model,
            "--reflections", str(self.config.idea_reflections),
            "--temperature", str(self.config.temperature)
        ]
        self.run_command(command, "Generating proposals")

    def review_proposals(self) -> None:
        """Review generated proposals."""
        if "review" in self.config.skip_steps:
            return

        command = [
            "python", "-m", "multi_agent.ideaninja.review_ideas",
            "--prompt", str(self.template_dir / "prompts/reviewer.json"),
            "--ideas", str(self.output_dir / "proposals.json"),
            "--output", str(self.output_dir / "comment.json"),
            "--model", self.config.model,
            "--reflections", str(self.config.review_reflections),
            "--temperature", str(self.config.temperature)
        ]
        self.run_command(command, "Running reviewer")

    def create_draft(self) -> None:
        """Create presentation draft outline."""
        if "draft" in self.config.skip_steps:
            return

        command = [
            "python", "-m", "multi_agent.ideaninja.create_draft",
            "--prompt", str(self.template_dir / "prompts/drafter.json"),
            "--idea", str(self.output_dir / "comment.json"),
            "--output", str(self.output_dir / "draft.md"),
            "--model", self.config.model,
            "--reflections", str(self.config.draft_reflections),
            "--temperature", str(self.config.temperature)
        ]
        self.run_command(command, "Running create draft")

    def generate_pptagent(self) -> None:
        """Generate the final presentation using PPT Agent."""
        if "pptagent" in self.config.skip_steps:
            return

        # Copy template
        source_template = self.template_dir / "slides/source.pptx"
        target_source = self.output_dir / "source.pptx"
        shutil.copy2(source_template, target_source)

        command = [
            "python", "./multi_agent/generate_presentation.py",
            "--workspace", str(self.output_dir),
            "--draft", str(self.output_dir / "draft.md"),
            "--source", str(target_source),
            "--output", str(self.output_dir / "pptagent.pptx"),
            "--slides", str(self.config.slides_count)
        ]
        self.run_command(command, "Generating presentation")

    def generate_template_base(self) -> None:
        """Generate presentation using template-based method."""
        if "template_base" in self.config.skip_steps:
            return

        command = [
            "python", "-m", "template.slides.draft_to_slides",
            "--draft", str(self.output_dir / "draft.md"),
            "--output-file", str(self.output_dir / "template_based.pptx")
        ]
        if self.config.style_file:
            command.extend(["--style-file", str(self.config.style_file)])
        self.run_command(command, "Converting draft to slides")

    def run(self) -> None:
        """Execute the complete pipeline."""
        try:
            self.generate_proposals()
            self.review_proposals()
            self.create_draft()
            self.generate_template_base()
            self.generate_pptagent()
            print("\n✨ Pipeline completed successfully!")
        except Exception as e:
            print(f"\n❌ Pipeline failed: {e}", file=sys.stderr)
            sys.exit(1)


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="PPT-Ninja Presentation Generator",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )

    parser.add_argument("--template-dir", default="template",
                        help="Template directory path")
    parser.add_argument("--model", default="gemini-1.5-flash",
                        help="Model to use for generation")
    parser.add_argument("--output-dir", default="new_experiments",
                        help="Output directory path")
    parser.add_argument("--slides", type=int, default=12,
                        help="Number of slides to generate")
    parser.add_argument("--skip-steps", type=str, nargs="*", default=[],
                        choices=["proposals", "review", "draft", "pptagent",
                                "template_base"],
                        help="Steps to skip")
    parser.add_argument("--style-file",
                        help="Custom style.json file path for "
                             "template-based generation")

    # Agent configuration parameters
    parser.add_argument("--idea-reflections", type=int, default=3,
                        help="Number of reflection rounds for idea "
                             "generation")
    parser.add_argument("--review-reflections", type=int, default=2,
                        help="Number of reflection rounds for idea review")
    parser.add_argument("--draft-reflections", type=int, default=3,
                        help="Number of reflection rounds for draft "
                             "creation")
    parser.add_argument("--temperature", type=float, default=0.7,
                        help="Temperature for LLM generation (0.0-1.0)")

    return parser.parse_args()

def main() -> None:
    """Main entry point."""
    args = parse_args()
    config = PipelineConfig.from_args(args)
    pipeline = PresentationPipeline(config)
    pipeline.run()

if __name__ == "__main__":
    main()
