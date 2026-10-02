"""Muse DOM selectors. Verified entries and unresolved ones are documented in docs/muse_discovery.md."""
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class MuseSelectors:
    new_side_chat: str = 'button[aria-label="New side chat"]'
    chat_root: str = '[role="log"][aria-label="Chat messages"]'
    input: str = 'textarea[placeholder="Message"]'
    send: str = ''  # Enter is supported; no guessed global submit button.
    assistant_msg: str = os.getenv('MUSE_ASSISTANT_MSG_SELECTOR','[role="log"][aria-label="Chat messages"] > [data-message-role="assistant"]')
    video: str = 'video'
    video_widget: str = 'xpath=ancestor::div[contains(concat(" ", normalize-space(@class), " "), " group/widget-presentation ")][1]'
    download_btn: str = 'button[aria-label="Download video"]'
    login_marker: str = os.getenv('MUSE_LOGIN_MARKER','input[type="password"]')
    busy_indicator: str = os.getenv('MUSE_BUSY_SELECTOR','[aria-busy="true"],[data-streaming="true"],[data-hatch-markdown-streaming="true"]')
    chat_identity: str = os.getenv('MUSE_CHAT_ID_SELECTOR','')
    chat_identity_attribute: str = os.getenv('MUSE_CHAT_ID_ATTRIBUTE','data-thread-id')

SEL = MuseSelectors()
