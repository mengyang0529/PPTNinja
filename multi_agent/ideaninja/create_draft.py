"""
Script for generating structured presentation drafts using OutlineGenerator agent.
Supports CLI usage with reflection-based LLM prompt interaction.
"""

import json
import argparse
from multi_agent.ideaninja.utils import load_json_file, load_env
from multi_agent.ideaninja.agent_base import BaseAgent
from multi_agent.ideaninja.llm import create_client

# —— Prompt building helpers —————————————————————————————

INITIAL_PROMPT = (
    """Job description: {task_description}
<IDEA_STRUCTURE>:{output_format}
Based on the proposal, create a draft.
Consider whether what you said is sufficiently detailed.
Identify which sections require data support, and add some placeholder (hypothetical) data.
"""
)

REFLECTION_PROMPT = (
    """Round {current_round}/{num_reflections}.
Ensure the content is well-structured, compliant, and easy to understand.
Consider whether what you said is sufficiently detailed.
Identify which sections require data support, and add some placeholder (hypothetical) data.

If there is nothing to improve, simply repeat the previous JSON EXACTLY after the thought and include 
"I am done" at the end of the thoughts but before the JSON.
ONLY INCLUDE "I am done" IF YOU ARE MAKING NO MORE CHANGES.
"""
)


# —— Core class ————————————————————————————————————————

class OutlineGenerator(BaseAgent):
    """Outline generation agent for creating presentation drafts."""

    def __init__(self, idea: dict, **kwargs):
        """Initialize the outline generator.

        Args:
            idea: The idea dictionary to base the outline on
            **kwargs: Additional arguments passed to BaseAgent
        """
        super().__init__(**kwargs)
        self.idea = idea

    def prepare_initial_prompt(self) -> str:
        """Prepare initial prompt containing idea information."""
        base_prompt = INITIAL_PROMPT.format(
            task_description=self.task_description,
            output_format=self.output_format
        )
        return base_prompt + "\nThe original proposal as following.\n" + json.dumps(self.idea)

    def generate_draft(self, max_reflections: int = 3) -> dict:
        """Generate draft with reflection loop."""
        prompt = self.prepare_initial_prompt()
        response, self.msg_history = self.get_llm_response(prompt)
        initial_result = response
        return self.run_reflection_loop(
            initial_result=initial_result,
            reflection_prompt=REFLECTION_PROMPT,
            max_reflection=max_reflections,
            done_signal="I am done"
        )


# —— CLI ————————————————————————————————————————————

def main():
    """Command-line interface for running the draft generator."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="gpt-4o-2024-05-13", help="LLM model to use")
    parser.add_argument("--prompt", required=True, help="Path to JSON prompt configuration")
    parser.add_argument("--idea", required=True, help="Path to idea JSON file")
    parser.add_argument("--output", default="output.json", help="Output file path")
    parser.add_argument("--reflections", type=int, default=3, help="Maximum number of reflection rounds")
    parser.add_argument("--temperature", type=float, default=0.7, help="Temperature for LLM generation")

    args = parser.parse_args()
    load_env()

    with open(args.prompt, "r", encoding="utf-8") as f:
        prompt_json = json.load(f)

    idea_data = load_json_file(args.idea)
    client, resolved_model = create_client(args.model)

    agent = OutlineGenerator(
        idea=idea_data,
        client=client,
        model=resolved_model,
        prompt_json=prompt_json,
        temperature=args.temperature
    )

    result = agent.generate_draft(max_reflections=args.reflections)
    agent.save_output(result, args.output)


if __name__ == "__main__":
    main()
