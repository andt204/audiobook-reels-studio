"""
State machine for Ideas and Videos.
"""

from typing import Set

IDEA_TRANSITIONS = {
    "cho_duyet": {"da_duyet", "tu_choi", "bo_qua"},
    "tu_choi": {"cho_duyet"},
    "da_duyet": set(),
    "bo_qua": set()
}

VIDEO_TRANSITIONS = {
    "cho_tao": {"dang_tao"},
    "dang_tao": {"cho_duyet_video", "loi"},
    "cho_duyet_video": {"da_duyet", "tu_choi_video"},
    "tu_choi_video": {"cho_tao"},
    "da_duyet": {"dang_dang"},
    "dang_dang": {"da_dang", "dang_chua_ro", "loi"},
    "da_dang": set(),
    "dang_chua_ro": set(),
    "loi": set()
}

def get_allowed_transitions(entity_type: str, current_status: str) -> Set[str]:
    """Returns the set of allowed target statuses for a given entity type and current status."""
    if entity_type == "idea":
        return IDEA_TRANSITIONS.get(current_status, set())
    elif entity_type == "video":
        return VIDEO_TRANSITIONS.get(current_status, set())
    raise ValueError(f"Unknown entity type: {entity_type}")

def transition_idea(current_status: str, target_status: str) -> bool:
    """Validates an idea state transition."""
    allowed = get_allowed_transitions("idea", current_status)
    if target_status not in allowed:
        raise ValueError(f"Invalid idea transition from '{current_status}' to '{target_status}'. Allowed: {allowed}")
    return True

def transition_video(current_status: str, target_status: str) -> bool:
    """Validates a video state transition."""
    allowed = get_allowed_transitions("video", current_status)
    if target_status not in allowed:
        raise ValueError(f"Invalid video transition from '{current_status}' to '{target_status}'. Allowed: {allowed}")
    return True
