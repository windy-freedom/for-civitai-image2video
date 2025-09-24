import os
import requests
import json
import base64
from openai import OpenAI
from config import (
    OPENROUTER_API_KEY, OPENROUTER_API_BASE, OPENROUTER_GEMINI_MODEL
)

class ImageScoringService:
    def __init__(self):
        if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "sk-or-v1-f21111111111111111111111111111111111111111111111":
            raise ValueError("Error: OpenRouter API Key is not configured.")
        
        self.client = OpenAI(
            base_url=OPENROUTER_API_BASE,
            api_key=OPENROUTER_API_KEY,
        )
        self.model = OPENROUTER_GEMINI_MODEL # Default to Gemini, but can be extended for other models

    def score_image(self, image_bytes: bytes, prompt: str) -> float:
        """
        Scores an image based on how well it matches the prompt and its aesthetic quality.
        Returns a score between 0 and 10.
        """
        base64_image = base64.b64encode(image_bytes).decode('utf-8')
        
        # Prompt for Gemini to score the image
        scoring_prompt = (
            f"请根据以下提示词和图片内容，对图片进行评分。评分标准包括：\n"
            f"1. 图片的动态效果。\n"
            f"2. 图片的整体美学质量（构图、色彩、光照、细节等）。\n"
            f"3. 图片的创意和独特性。\n"
            f"请给出一个0到10之间的分数，其中0表示非常差，10表示非常优秀。请直接给出分数，不要包含其他文字或解释。\n"
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": [
                        {"type": "text", "text": scoring_prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                    ]}
                ],
                extra_headers={
                    "HTTP-Referer": "http://localhost:3000",
                    "X-Title": "Image2Video App - Image Scoring",
                },
                temperature=0.2, # Keep temperature low for consistent scoring
            )

            if response.choices and response.choices[0].message and response.choices[0].message.content:
                score_str = response.choices[0].message.content.strip()
                try:
                    score = float(score_str)
                    if 0 <= score <= 10:
                        print(f"Image scored: {score}/10")
                        return score
                    else:
                        print(f"Warning: Gemini returned score {score}, which is out of 0-10 range. Returning 0.")
                        return 0.0
                except ValueError:
                    print(f"Warning: Could not parse score from Gemini response: '{score_str}'. Returning 0.")
                    return 0.0
            else:
                print(f"Gemini image scoring failed: Unexpected response format. Response: {response}")
                return 0.0
        except Exception as e:
            print(f"Gemini image scoring failed: {e}")
            return 0.0
