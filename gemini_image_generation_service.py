import os
import requests
import json
import base64 # Import base64
from PIL import Image
from io import BytesIO
from openai import OpenAI # Import the OpenAI library
from config import (
    OPENROUTER_API_KEY, OPENROUTER_API_BASE, OPENROUTER_GEMINI_MODEL,
    FREEIMAGE_API_KEY, FREEIMAGE_UPLOAD_URL
)

# Initialize OpenAI client for OpenRouter
client = OpenAI(
  base_url=OPENROUTER_API_BASE,
  api_key=OPENROUTER_API_KEY,
)

def call_gemini_image_prompt_optimization(keyword: str) -> str:
    """
    Optimizes image generation prompt using Gemini via OpenRouter.
    """
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "sk-or-v1-f21111111111111111111111111111111111111111111111":
        print("Error: OpenRouter API Key is not configured.")
        return None
    
    prompt_template = f"请根据以下关键词，生成一个详细的、富有创意、富有动态的图片生成提示词，要求尽可能发挥创意，包含风格、主题、光照、构图等细节。以便AI绘画模型能生成高质量图片：'{keyword}'。在右上角加个水印“C29”，图片尺寸是9:16。提示词字数在500字符以内，直接给出提示词，不要包含其他内容。"
    
    try:
        completion = client.chat.completions.create(
            model=OPENROUTER_GEMINI_MODEL,
            messages=[
                {"role": "user", "content": prompt_template}
            ],
            extra_headers={
                "HTTP-Referer": "http://localhost:3000", # Replace with your actual site URL
                "X-Title": "Image2Video App", # Replace with your actual site name
            },
        )
        if completion.choices and completion.choices[0].message and completion.choices[0].message.content:
            return completion.choices[0].message.content
        else:
            print(f"OpenRouter Gemini image prompt optimization failed for keyword '{keyword}': Unexpected response format. Response: {completion}")
            return None
    except Exception as e:
        print(f"OpenRouter Gemini image prompt optimization failed for keyword '{keyword}': {e}")
        return None

def generate_image_with_gemini(prompt: str) -> bytes:
    """
    Generates an image using Google Gemini API via OpenRouter and returns the image bytes.
    """
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "sk-or-v1-f21111111111111111111111111111111111111111111111":
        print("Error: OpenRouter API Key is not configured.")
        return None

    try:
        completion = client.chat.completions.create(
            model="google/gemini-2.5-flash-image-preview", # User specified model
            messages=[
                {"role": "user", "content": prompt}
            ],
            extra_headers={
                "HTTP-Referer": "http://localhost:3000", # Replace with your actual site URL
                "X-Title": "Image2Video App", # Replace with your actual site name
            },
        )

        if completion.choices and completion.choices[0].message:
            message = completion.choices[0].message
            if message.images and len(message.images) > 0:
                image_url_data = message.images[0].get('image_url', {}).get('url')
                if image_url_data and image_url_data.startswith('data:image/png;base64,'):
                    base64_data = image_url_data.split(',')[1]
                    image_bytes = base64.b64decode(base64_data)
                    print("OpenRouter Gemini Image Generation Successful: Image bytes extracted.")
                    return image_bytes
                else:
                    print(f"OpenRouter Gemini Image Generation Failed: Image URL not in expected base64 format. URL: {image_url_data}")
                    return None
            elif message.content:
                print("OpenRouter Gemini Image Generation: Received text response, no image data found in 'images' field.")
                print(f"Response content: {message.content}")
                return None
            else:
                print(f"OpenRouter Gemini Image Generation Failed: Unexpected message format. Message: {message}")
                return None
        else:
            print(f"OpenRouter Gemini Image Generation Failed: Unexpected response format. Response: {completion}")
            return None
    except Exception as e:
        print(f"OpenRouter Gemini Image Generation Failed: {e}")
        return None

def upload_image_to_freeimage(image_bytes: bytes) -> str:
    """
    Uploads image bytes to Freeimage.host and returns the public URL.
    This function is reused from the existing image_generation_service.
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
