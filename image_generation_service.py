import os
import requests
import json
from urllib.parse import urlparse, urlunparse
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import (
    DUOMI_API_KEY, DUOMI_IMAGE_GENERATION_URL,
    DUOMI_IMAGE_MODEL, DUOMI_IMAGE_SIZE, DUOMI_IMAGE_NUM_INFERENCE_STEPS, DUOMI_IMAGE_GUIDANCE_SCALE,
    FREEIMAGE_API_KEY, FREEIMAGE_UPLOAD_URL,
    OPENROUTER_API_KEY, OPENROUTER_API_BASE, OPENROUTER_GEMINI_MODEL
)

# Create a session with retry logic for Duomi API calls
duomi_session = requests.Session()
duomi_retries = Retry(total=5, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
duomi_session.mount('http://', HTTPAdapter(max_retries=duomi_retries))
duomi_session.mount('https://', HTTPAdapter(max_retries=duomi_retries))

def call_gemini_image_prompt_optimization(keyword: str) -> str:
    """
    调用 Gemini API (通过 OpenRouter) 优化图片生成提示词。
    """
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "sk-or-v1-f21111111111111111111111111111111111111111111111":
        print("Error: OpenRouter API Key is not configured.")
        return None
    
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    prompt_template = f"请根据以下关键词，生成一个详细的、富有创意、富有动态的图片生成提示词，要求尽可能发挥创意，包含风格、主题、光照、构图等细节，在左下角加个水印“C29”，以便AI绘画模型能生成高质量图片：'{keyword}'。字数在500字符以内，直接给出提示词，不要包含其他内容。"
    
    payload = {
        "model": OPENROUTER_GEMINI_MODEL,
        "messages": [
            {"role": "user", "content": prompt_template}
        ]
    }
    
    try:
        response = requests.post(f"{OPENROUTER_API_BASE}/chat/completions", headers=headers, data=json.dumps(payload))
        response.raise_for_status() # Raise an exception for HTTP errors
        result = response.json()
        
        if result and "choices" in result and len(result["choices"]) > 0 and "message" in result["choices"][0] and "content" in result["choices"][0]["message"]:
            return result["choices"][0]["message"]["content"]
        else:
            print(f"OpenRouter Gemini image prompt optimization failed for keyword '{keyword}': Unexpected response format. Response: {result}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"OpenRouter Gemini image prompt optimization failed for keyword '{keyword}': {e}")
        return None

def upload_image_to_freeimage(image_bytes: bytes) -> str:
    """
    将图片字节流上传到 Freeimage.host 并返回公开 URL。
    """
    if not FREEIMAGE_API_KEY or FREEIMAGE_API_KEY == "YOUR_FREEIMAGE_API_KEY":
        print("Error: Freeimage API Key is not configured.")
        return None

    files = {'source': image_bytes}
    payload = {
        'key': FREEIMAGE_API_KEY,
        'action': 'upload',
        'format': 'json'
    }

    try:
        response = requests.post(FREEIMAGE_UPLOAD_URL, data=payload, files=files)
        response.raise_for_status()
        result = response.json()

        if result and result.get("status_code") == 200 and "image" in result and "url" in result["image"]:
            public_url = result["image"]["url"]
            print(f"Image uploaded to Freeimage.host. Public URL: {public_url}")
            return public_url
        else:
            print(f"Freeimage upload failed: Unexpected response format or error. Response: {result}")
            return None
    except requests.exceptions.HTTPError as e:
        print(f"Freeimage upload failed with HTTP Error: {e}")
        print(f"Response Status Code: {e.response.status_code}")
        print(f"Response Body: {e.response.text}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Freeimage upload failed: {e}")
        return None

def call_duomi_image_generation(prompt: str, negative_prompt: str = "", seed: int = None) -> str:
    """
    调用 Duomi 图片生成 API。
    返回生成的图片 URL，如果失败则返回 None。
    """
    if not DUOMI_API_KEY or DUOMI_API_KEY == "YOUR_DUOMI_API_KEY":
        print("Error: Duomi API Key is not configured. Please update config.py")
        return None

    headers = {
        'Authorization': DUOMI_API_KEY,
        'Content-Type': 'application/json'
    }
    payload = {
        "model": DUOMI_IMAGE_MODEL,
        "prompt": prompt,
        "negative_prompt": negative_prompt,
        "image_size": DUOMI_IMAGE_SIZE,
        "batch_size": 1,
        "seed": seed if seed is not None else 12345,
        "num_inference_steps": DUOMI_IMAGE_NUM_INFERENCE_STEPS,
        "guidance_scale": DUOMI_IMAGE_GUIDANCE_SCALE
    }

    try:
        response = duomi_session.post(DUOMI_IMAGE_GENERATION_URL, headers=headers, data=json.dumps(payload), timeout=60)
        response.raise_for_status()
        result = response.json()
        
        if result and "images" in result and len(result["images"]) > 0:
            image_url = result["images"][0]["url"]
            print(f"Duomi Image Generation Successful. Image URL: {image_url}")
            return image_url
        else:
            print(f"Duomi Image Generation Failed: Unexpected response format. Response: {result}")
            return None
    except requests.exceptions.HTTPError as e:
        print(f"Duomi Image Generation Failed with HTTP Error: {e}")
        print(f"Response Status Code: {e.response.status_code}")
        print(f"Response Body: {e.response.text}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Duomi Image Generation Failed: {e}")
        return None
