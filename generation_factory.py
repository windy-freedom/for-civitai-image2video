from config import IMAGE_GENERATION_SERVICE, VIDEO_GENERATION_SERVICE
from image_generation_service import (
    call_gemini_image_prompt_optimization as duomi_optimize_image_prompt,
    call_duomi_image_generation,
    upload_image_to_freeimage
)
from gemini_image_generation_service import (
    call_gemini_image_prompt_optimization as gemini_optimize_image_prompt,
    generate_image_with_gemini,
    upload_image_to_freeimage as gemini_upload_image_to_freeimage
)
from image_scoring_service import ImageScoringService
from video_generation_service import (
    call_gemini_video_prompt_optimization,
    call_duomi_video_generation,
    poll_duomi_video_status
)

class DuomiImageGenerationService:
    """多米统一图片生成服务"""
    def optimize_image_prompt(self, keyword: str) -> str:
        return duomi_optimize_image_prompt(keyword)

    def generate_image(self, prompt: str, negative_prompt: str = "", seed: int = None) -> str:
        return call_duomi_image_generation(prompt, negative_prompt, seed)

    def upload_image(self, image_bytes: bytes) -> str:
        return upload_image_to_freeimage(image_bytes)

class GeminiImageGenerationService:
    """Gemini 图片生成服务 (通过 OpenRouter)"""
    def optimize_image_prompt(self, keyword: str) -> str:
        return gemini_optimize_image_prompt(keyword)

    def generate_image(self, prompt: str, negative_prompt: str = "", seed: int = None) -> bytes:
        # Note: negative_prompt and seed are not directly supported by current Gemini image generation via OpenRouter
        return generate_image_with_gemini(prompt)

    def upload_image(self, image_bytes: bytes) -> str:
        return gemini_upload_image_to_freeimage(image_bytes)

class DuomiVideoGenerationService:
    """多米可灵图生视频服务"""
    def optimize_video_prompt(self, image_description: str, original_keyword: str) -> str:
        return call_gemini_video_prompt_optimization(image_description, original_keyword)

    def generate_video(self, image_url: str, prompt: str, negative_prompt: str = "") -> str:
        return call_duomi_video_generation(image_url, prompt, negative_prompt)

    def poll_video_status(self, task_id: str) -> str:
        return poll_duomi_video_status(task_id)

def get_image_generation_service():
    if IMAGE_GENERATION_SERVICE == "DUOMI_IMAGE_GENERATION":
        return DuomiImageGenerationService()
    elif IMAGE_GENERATION_SERVICE == "GEMINI_IMAGE_GENERATION":
        return GeminiImageGenerationService()
    # Future: Add other image generation services here
    else:
        raise ValueError(f"Unknown image generation service: {IMAGE_GENERATION_SERVICE}")

def get_video_generation_service():
    if VIDEO_GENERATION_SERVICE == "DUOMI_VIDEO_GENERATION":
        return DuomiVideoGenerationService()
    # Future: Add other video generation services here
    else:
        raise ValueError(f"Unknown video generation service: {VIDEO_GENERATION_SERVICE}")

def get_image_scoring_service():
    return ImageScoringService()
