import os
import sys
import json
import re
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
from dotenv import load_dotenv

def load_env():
    """Load environment variables and check for required ones.
    
    Raises:
        SystemExit: If any required environment variables are missing
    """
    load_dotenv()
    required_vars = ['OPENAI_API_KEY']
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        print(f"Missing required environment variables: {', '.join(missing_vars)}")
        sys.exit(1)


# —— JSON Processing Utility Functions ——————————————————————————————————

def extract_review_json(text: str) -> Tuple[Dict[str, Any], Any]:
    """Extract selected fields from review JSON content.
    
    Args:
        text: Input text containing the review JSON
        
    Returns:
        Tuple containing:
            - Dictionary with evaluation_table, selected_system, rationale and summary
            - Full parsed JSON content
    """
    # First try to find JSON in REVIEW JSON markers
    json_pattern = r"REVIEW JSON:\s*```json\s*([\s\S]*?)\s*```"
    match = re.search(json_pattern, text)
    json_str = None
    if match:
        json_str = match.group(1).strip()
    else:
        # If no REVIEW JSON markers found, try to parse the entire text as JSON
        try:
            # Check if the entire text is already valid JSON
            json.loads(text.strip())
            json_str = text.strip()
        except json.JSONDecodeError:
            # Try to find any JSON-like content in the text
            json_pattern = r"```json\s*([\s\S]*?)\s*```"
            match = re.search(json_pattern, text)
            if match:
                json_str = match.group(1).strip()
            else:
                print("No JSON content found in the text")
                return {}, {}
    if json_str:
        try:
            full_json = json.loads(json_str)
            # Handle both single review and array of reviews
            if isinstance(full_json, list) and len(full_json) > 0:
                full_json = full_json[0]  # Take the first review if multiple exist
            print("Successfully extracted JSON content")
            return {
                "evaluation_table": full_json.get("evaluation_table", {}),
                "selected_system": full_json.get("selected_system", ""),
                "rationale": full_json.get("rationale", ""),
                "summary": full_json.get("summary", "")
            }, full_json
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            return {}, {}
    
    return {}, {}


def merge_decision_and_ideas(decision: Dict[str, Any], ideas: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Merge decision information with the selected idea.
    
    Args:
        decision: Dictionary containing review decision with selected_system, rationale and summary
        ideas: List of original idea dictionaries, which may contain nested structures
        
    Returns:
        Dict[str, Any]: Dictionary containing merged information with the following structure:
            - All fields from the selected idea
            - rationale: Reasoning behind the selection
            - summary: Brief summary of the selected idea
    """
    selected_system = decision.get("selected_system", "")
    
    def find_system_in_ideas(ideas_list: List[Dict[str, Any]], target: str) -> Dict[str, Any]:
        """Recursively search for the target system in a potentially nested ideas structure.
        
        Args:
            ideas_list: List of ideas to search through
            target: Name of the system to find
            
        Returns:
            Dict[str, Any]: Matching idea dictionary or empty dict if not found
        """
        for idea in ideas_list:
            # Direct match
            if idea.get("system_name") == target:
                return idea.copy()
            
            # Recursively search all list-type values in the dictionary
            for key, value in idea.items():
                if isinstance(value, list) and value:
                    # Check if this list contains dictionaries (potential nested ideas)
                    if all(isinstance(item, dict) for item in value):
                        result = find_system_in_ideas(value, target)
                        if result:
                            return result
        return {}
    
    # Search for matching system in the entire ideas structure
    selected_info = find_system_in_ideas(ideas, selected_system)
    
    # Merge decision information
    return {
        **selected_info,
        "rationale": decision.get("rationale", ""),
        "summary": decision.get("summary", "")
    }





# —— File Processing Utility Functions ——————————————————————————————————

def load_json_file(file_path: str) -> Any:
    """Generic function to load JSON files.
    
    Args:
        file_path: JSON file path
        
    Returns:
        Any: Parsed JSON data
    """
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_text_file(file_path: str) -> str:
    """Generic function to load text files.
    
    Args:
        file_path: Text file path
        
    Returns:
        str: File content
    """
    return Path(file_path).read_text(encoding="utf-8")


# —— Type Processing Utility Functions ——————————————————————————————————

def ensure_string_result(results: Any) -> str:
    """Ensure result is in string format, used for handling GenericAgent return value type conversion.
    
    Args:
        results: Result that might be dictionary or string
        
    Returns:
        str: String format result
    """
    if isinstance(results, dict):
        # If returned value is dictionary, extract content field
        return results.get('content', str(results))
    else:
        return str(results)