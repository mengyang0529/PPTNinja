"""
Script for reviewing presentation ideas using a reflection-enabled LLM agent.
Supports CLI usage for evaluating a list of proposed ideas based on a reviewer role.
"""

import json
import argparse
from typing import List, Dict, Any

from multi_agent.ideaninja.llm import create_client
from multi_agent.ideaninja.agent_base import BaseAgent
from multi_agent.ideaninja.utils import (
    extract_review_json, merge_decision_and_ideas,
    load_json_file, load_env
)

# —— Prompt building helpers ——————————————————————————

INITIAL_PROMPT = """
Please confirm your role based on:{task_description}
Respond in the following format:

THOUGHT:
<THOUGHT>

In <THOUGHT>, provide your evaluation criteria based on your assigned role.
Also provide your assessment of these proposals accordingly.
Summarize the content of all proposals and conduct a horizontal comparison to identify their differences. 
Determine which proposal best aligns with your intended role or perspective.
Explain your evaluation and reasoning in detail. Be sure to mention any assumptions you made, your opinions, and any critiques.
Be specific and avoid vague or generic comments. Explain the reasoning behind your assessment. 

```json
<JSON>
```
In <JSON>, provide the new idea in JSON format with the following fields:
{output_format}
"""

REFLECTION_PROMPT = """Round {current_round}/{num_reflections}.
In your thoughts, carefully reassess the review you just generated for the proposal ideas.

Please check the following points:
1. Whether the summary of each proposal is accurate
2. Whether the evaluation of each proposal is fair and reasonable
3. Whether the assigned prioritization scores are consistent with your justification
4. How to improve each proposal

If necessary, revise and improve the review. Stick to the spirit of the original evaluation unless there are clear issues or missing considerations.

Respond in the same format as before:
THOUGHT:
<THOUGHT>

REVIEW JSON:
```json
<JSON>
```

If there is nothing to improve, simply repeat the previous JSON EXACTLY after the thought and include "I am done" at the end of the thoughts but before the JSON.
ONLY INCLUDE "I am done" IF YOU ARE MAKING NO MORE CHANGES.
"""

# —— Core class ————————————————————————————————————————

class IdeaReviewer(BaseAgent):
    """Idea review agent for evaluating presentation ideas."""

    def __init__(self, ideas: List[Dict[str, Any]], **kwargs):
        """Initialize the idea reviewer.

        Args:
            ideas: List of idea dictionaries to review
            **kwargs: Additional arguments passed to BaseAgent
        """
        super().__init__(**kwargs)
        self.ideas = ideas
        self.reviewer_system_prompt_neg = None
        self.original_system_prompt = None

    def prepare_initial_prompt(self) -> str:
        """Prepare initial review prompt containing all ideas."""
        system_prompt = self.prompt_json.get("role", "")
        self.reviewer_system_prompt_neg = (
            system_prompt
            + " If a paper is bad or you are unsure, give it bad scores and reject it."
        )

        idea_sections = []
        for idea in self.ideas:
            raw_json = json.dumps(idea, ensure_ascii=False, indent=2)
            section = f"\n{raw_json}"
            idea_sections.append(section)
        all_ideas_block = "\n\n".join(idea_sections)

        base_prompt = INITIAL_PROMPT.format(
            task_description=self.task_description,
            output_format=self.output_format
        )
        return (
            base_prompt
            + "\nNow, please evaluate the following project ideas one by one "
            + "and return a JSON array of reviews."
            + f"\n\n{all_ideas_block}"
        )

    def review_ideas(self, max_reflections: int = 3) -> Dict[str, Any]:
        """Review ideas with reflection loop."""
        prompt = self.prepare_initial_prompt()
        response, self.msg_history = self.get_llm_response(prompt)

        try:
            initial_result, _ = extract_review_json(response)
        except ValueError:
            initial_result = response

        return self.run_reflection_loop(
            initial_result=initial_result,
            reflection_prompt=REFLECTION_PROMPT,
            max_reflection=max_reflections,
            done_signal="I am done"
        )

# —— CLI ————————————————————————————————————————————

def main():
    """Command-line entry point for running IdeaReviewer."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="gpt-4o-2024-05-13", help="LLM model to use")
    parser.add_argument("--prompt", required=True, help="Path to JSON file containing prompt configuration")
    parser.add_argument("--ideas", required=True, help="Path to JSON file containing idea list")
    parser.add_argument("--output", default="reviewed_ideas.json", help="Output file path")
    parser.add_argument("--reflections", type=int, default=3, help="Maximum number of reflection rounds")
    parser.add_argument("--temperature", type=float, default=0.7, help="Temperature for LLM generation")

    args = parser.parse_args()
    load_env()

    with open(args.prompt, "r", encoding="utf-8") as f:
        prompt_json = json.load(f)

    ideas = load_json_file(args.ideas)
    client, resolved_model = create_client(args.model)

    agent = IdeaReviewer(
        ideas=ideas,
        client=client,
        model=resolved_model,
        prompt_json=prompt_json,
        temperature=args.temperature
    )

    result = agent.review_ideas(max_reflections=args.reflections)

    decision = {
        "evaluation_table": result.get("evaluation_table", {}),
        "selected_system": result.get("selected_system", ""),
        "rationale": result.get("rationale", ""),
        "summary": result.get("summary", "")
    }
    output = merge_decision_and_ideas(decision, agent.ideas)
    agent.save_output(output, args.output)


if __name__ == "__main__":
    main()
