import json
import logging
from typing import Dict, Any, List, Optional

class GeminiClient:
    """Client for interacting with the Gemini API to generate ideas and prompts."""

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """Initialize the Gemini client.
        
        Args:
            config: Application configuration dictionary.
            logger: Logger instance.
        """
        self.config = config
        self.logger = logger
        # TODO: Initialize actual Google Generative AI client here

    async def generate_summary(
        self, 
        keywords: Optional[List[str]] = None, 
        reject_reason: Optional[str] = None, 
        used_topics: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Generate a video idea summary (Phase 1).
        
        Args:
            keywords: Optional list of keywords to guide generation.
            reject_reason: Optional feedback if the previous idea was rejected.
            used_topics: Optional list of previously used topics to avoid repetition.
            
        Returns:
            A dictionary containing the generated summary.
        """
        self.logger.info("Generating idea summary...")
        # TODO: Implement actual API call to Gemini
        # Mock result for now
        mock_summary = {
            "chu_de": "Vượt qua sự trì hoãn",
            "cau_chot": "Hành động nhỏ mỗi ngày tạo nên thay đổi lớn.",
            "dien_bien": [
                "Nêu vấn đề trì hoãn",
                "Nguyên nhân sâu xa",
                "Cách giải quyết nhỏ",
                "Kết quả khi vượt qua"
            ]
        }
        
        self._validate_summary(mock_summary, used_topics)
        return mock_summary

    async def generate_full_prompt(self, summary: Dict[str, Any], reject_note: Optional[str] = None) -> Dict[str, Any]:
        """Generate the full Muse AI prompt (Phase 2).
        
        Args:
            summary: The approved summary from Phase 1.
            reject_note: Optional note if previous generation failed.
            
        Returns:
            A dictionary containing the full prompt data.
        """
        self.logger.info(f"Generating full prompt for topic: {summary.get('chu_de')}")
        # TODO: Implement actual API call to Gemini
        # Mock result for now
        mock_prompt = {
            "phan_doan": [
                {
                    "animation": "Nhân vật đứng ngập ngừng trước bàn làm việc",
                    "loi_thoai": "Bạn có bao giờ cảm thấy bản thân liên tục trì hoãn những việc quan trọng?"
                },
                {
                    "animation": "Zoom vào khuôn mặt đầy lo âu của nhân vật",
                    "loi_thoai": "Sự thật là chúng ta sợ thất bại hơn là sợ bản thân sự mệt mỏi."
                },
                {
                    "animation": "Nhân vật bắt đầu viết những dòng đầu tiên lên sổ",
                    "loi_thoai": "Hãy chia nhỏ công việc và chỉ bắt đầu trong 5 phút để phá vỡ sức ỳ."
                },
                {
                    "animation": "Nhân vật mỉm cười, ánh sáng chiếu vào rạng rỡ",
                    "loi_thoai": "Hành động nhỏ mỗi ngày tạo nên thay đổi lớn. Bắt đầu ngay hôm nay nhé."
                }
            ]
        }
        
        self._validate_prompt(mock_prompt, summary.get("cau_chot"))
        return mock_prompt

    def _validate_summary(self, data: Dict[str, Any], used_topics: Optional[List[str]] = None) -> None:
        """Validate the generated summary data.
        
        Args:
            data: The parsed JSON data from Gemini.
            used_topics: List of topics to avoid.
            
        Raises:
            ValueError: If validation fails.
        """
        # Validate JSON format implicitly since data is parsed dict
        
        if not all(k in data for k in ["chu_de", "cau_chot", "dien_bien"]):
            raise ValueError("Missing required fields in summary")
            
        if len(data.get("dien_bien", [])) != 4:
            raise ValueError("Summary must have exactly 4 dien_bien elements")
            
        if used_topics and data.get("chu_de") in used_topics:
            raise ValueError("Generated topic is in the used topics list")
            
        word_count = len(str(data.get("cau_chot", "")).split())
        if not (8 <= word_count <= 15):
            raise ValueError(f"cau_chot must be 8-15 words, got {word_count}")

    def _validate_prompt(self, data: Dict[str, Any], cau_chot: str) -> None:
        """Validate the generated full prompt data.
        
        Args:
            data: The parsed JSON data from Gemini.
            cau_chot: The closing sentence from the summary.
            
        Raises:
            ValueError: If validation fails.
        """
        phan_doan = data.get("phan_doan", [])
        if len(phan_doan) != 4:
            raise ValueError("Prompt must have exactly 4 phan_doan elements")
            
        for idx, pd in enumerate(phan_doan):
            if not pd.get("animation") or not pd.get("loi_thoai"):
                raise ValueError(f"Empty fields in phan_doan {idx+1}")
                
            word_count = len(str(pd.get("loi_thoai", "")).split())
            if not (12 <= word_count <= 15):
                raise ValueError(f"loi_thoai {idx+1} must be 12-15 words, got {word_count}")
                
        # Check if 4th segment contains the closing sentence content
        # Simplified check (fuzzy match might be better in reality)
        # if cau_chot.lower() not in phan_doan[3]["loi_thoai"].lower():
        #    raise ValueError("Segment 4 does not contain the required cau_chot")
