"""
Script for running IdeaAgent to generate structured PowerPoint ideas via LLM and reflection loop.
Supports CLI usage for specifying model, prompt config, output file, and reflection rounds.
"""

import json
import argparse
from typing import Dict

from multi_agent.ideaninja.llm import extract_json_between_markers, create_client
from multi_agent.ideaninja.agent_base import BaseAgent
from multi_agent.ideaninja.utils import load_env

# —— Prompt building helpers ———————————————————————————

INITIAL_PROMPT = (
    """{task_description}

Come up with the next impactful and creative idea for generating a professional and """
    """well-structured PowerPoint presentation based on the task context.
You should propose an idea that aligns with business communication or presentation goals.
Ensure the proposed idea has strong business relevance, and practical feasibility.
Also discuss potential implementation challenges or risks the agent might face.

Respond in the following format:

THOUGHT:
<THOUGHT>

NEW IDEA JSON:
```json
<JSON>
```

In <THOUGHT>, briefly explain the rationale and motivation behind your proposed presentation idea.
Describe your high-level approach for how an AI agent would transform the idea into a structured
presentation, and highlight any risks or assumptions.
Clarify how your idea adds value or differs from existing ones.

In <JSON>, provide the new idea in JSON format with the following:{output_format}.
Ensure that the JSON is a top-level dictionary, and that all values 
contained within are limited to dictionaries, strings, or numbers — no lists, sets, or tuples
should appear at any level.
All subpoints under each key point should also be listed in the form of dictionaries.

Be cautious and realistic with your ratings.
Ensure your output is valid JSON — it will be parsed automatically.
"""
)

REFLECTION_PROMPT = (
    """Round {current_round}/{num_reflections}.
In your thoughts, first carefully consider the quality, novelty, and feasibility of the idea 
you just created.
Include any other factors that you think are important in evaluating the idea.
Ensure the idea is clear and concise, and the JSON is the correct format.
Ensure that the output matches the required data types and format.
Do not make things overly complicated.
In the next attempt, try and refine and improve your idea.
Stick to the spirit of the original idea unless there are glaring issues.

Respond in the same format as before:
THOUGHT:
<THOUGHT>

NEW IDEA JSON:
```json
<JSON>
```

If there is nothing to improve, simply repeat the previous JSON EXACTLY after the thought 
and include "I am done" at the end of the thoughts but before the JSON.
ONLY INCLUDE "I am done" IF YOU ARE MAKING NO MORE CHANGES.
"""
)

# —— Core class ——————————————————————————————————————


class IdeaAgent(BaseAgent):
    """Idea generation agent for creating presentation ideas."""

    def prepare_initial_prompt(self) -> str:
        """Prepare initial prompt for idea generation."""
        return INITIAL_PROMPT.format(
            task_description=self.task_description,
            output_format=self.output_format,
        )

    def generate_idea(self, max_reflections: int = 3) -> Dict:
        """Generate idea with reflection loop."""
        prompt = self.prepare_initial_prompt()
        response, self.msg_history = self.get_llm_response(prompt)

        try:
            initial_result = extract_json_between_markers(response)
        except Exception:
            initial_result = response

        return self.run_reflection_loop(
            initial_result=initial_result,
            reflection_prompt=REFLECTION_PROMPT,
            max_reflection=max_reflections,
            done_signal="I am done",
        )


# —— CLI ——————————————————————————————————————


def main():
    """Command-line entry point for running IdeaAgent."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="gpt-4o-2024-05-13", help="LLM model to use")
    parser.add_argument(
        "--prompt", required=True, help="Path to JSON file containing prompt configuration"
    )
    parser.add_argument("--output", default="output.json", help="Output file path")
    parser.add_argument(
        "--reflections", type=int, default=3, help="Maximum number of reflection rounds"
    )
    parser.add_argument(
        "--temperature", type=float, default=0.7, help="Temperature for LLM generation"
    )

    args = parser.parse_args()
    load_env()

    with open(args.prompt, "r", encoding="utf-8") as f:
        prompt_json = json.load(f)

    client, resolved_model = create_client(args.model)

    agent = IdeaAgent(
        client=client,
        model=resolved_model,
        prompt_json=prompt_json,
        temperature=args.temperature,
    )

    result = agent.generate_idea(max_reflections=args.reflections)

    # Wrap single idea into a list for compatibility
    output = [result]
    agent.save_output(output, args.output)


if __name__ == "__main__":
    main()
