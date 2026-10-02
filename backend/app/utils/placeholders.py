"""
Placeholder validation for Prompt Templates.
All 6 placeholders are required in the prompt template per Plan v3.
"""

from typing import List, Tuple

REQUIRED_PLACEHOLDERS = [
    "{topic}",
    "{message}",
    "{outline}",
    "{closing_line}",
    "{used_topics}",
    "{keywords}",
]

def validate_prompt_placeholders(prompt: str) -> Tuple[bool, List[str]]:
    """
    Kiểm tra prompt template có đủ 6 placeholder bắt buộc không.
    Trả về (is_valid, missing_tokens).
    """
    missing = [token for token in REQUIRED_PLACEHOLDERS if token not in prompt]
    return len(missing) == 0, missing
