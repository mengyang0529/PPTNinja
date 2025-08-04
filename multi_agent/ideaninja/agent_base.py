"""
BaseAgent module for LLM-based task automation.
Provides a reusable interface for LLM interaction, reflection loop, and output persistence.
"""

import json
from typing import List, Dict, Any, Optional, Tuple

from multi_agent.ideaninja.llm import get_response_from_llm, extract_json_between_markers


class BaseAgent:
    """
    Base agent class providing shared LLM interaction functionality.
    All task-specific agent classes should inherit from this base class.
    """

    def __init__(self, client, model: str, prompt_json: dict, temperature: float = 0.7):
        """
        Initialize base agent.

        Args:
            client: LLM API client instance
            model: LLM model name to use
            prompt_json: Dictionary containing prompt configuration
            temperature: LLM sampling temperature
        """
        self.client = client
        self.model = model
        self.prompt_json = prompt_json
        self.temperature = temperature
        self.msg_history = []
        self.system_prompt = prompt_json.get("role", "")

        # Extract task description from prompt_json
        keys = ["objective", "task", "focus_areas"]
        self.task_description = [prompt_json.get(k) for k in keys]
        self.output_format = prompt_json.get("output_format", "")

    def get_llm_response(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        msg_history: Optional[List[Dict[str, str]]] = None,
    ) -> Tuple[str, List[Dict[str, str]]]:
        """
        Get LLM response.

        Args:
            prompt: Prompt to send to LLM
            system_message: Optional system message, uses default system_prompt if not provided
            msg_history: Optional message history, uses default self.msg_history if not provided

        Returns:
            Tuple[str, List[Dict[str, str]]]: Contains LLM response content and updated message history
        """
        if system_message is None:
            system_message = self.system_prompt

        if msg_history is None:
            msg_history = self.msg_history

        content, self.msg_history = get_response_from_llm(
            prompt,
            self.client,
            self.model,
            system_message,
            temperature=self.temperature,
            msg_history=msg_history,
        )
        return content, self.msg_history

    def run_reflection_loop(
        self,
        initial_result: Any,
        reflection_prompt: str,
        max_reflection: int = 3,
        done_signal: str = "I am done",
    ) -> Any:
        """
        Run reflection loop to iteratively improve initial result.

        Args:
            initial_result: Initial result (usually dictionary or JSON string)
            reflection_prompt: Reflection prompt template
            max_reflection: Maximum number of reflection rounds
            done_signal: Signal string indicating completion

        Returns:
            Any: Result after reflection improvements
        """
        current = initial_result
        msg_history = None
        for i in range(2, max_reflection + 1):
            prompt = reflection_prompt.format(
                current_round=i,
                num_reflections=max_reflection,
            )

            if isinstance(current, dict):
                prompt += f"\n\n{json.dumps(current, ensure_ascii=False, indent=2)}"
            else:
                prompt += f"\n\n{current}"

            text, msg_history = self.get_llm_response(prompt, msg_history=msg_history)

            if done_signal in text:
                break

            try:
                if isinstance(current, dict):
                    if "json" in self.output_format.lower():
                        updated = extract_json_between_markers(text)
                        if updated and isinstance(updated, dict):
                            current = updated
                    else:
                        current = text
                else:
                    current = text
            except (json.JSONDecodeError, ValueError):
                continue

        return current

    def save_output(self, output: Any, output_file: str) -> None:
        """
        Save output to file.

        Args:
            output: Output to save (dictionary or string)
            output_file: Output file path
        """
        with open(output_file, "w", encoding="utf-8") as f:
            if isinstance(output, (dict, list)):
                json.dump(output, f, ensure_ascii=False, indent=2)
            else:
                f.write(str(output))
        print(f"✅ Saved to {output_file}")
