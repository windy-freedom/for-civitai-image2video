import os
import requests
import json
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import (
    DUOMI_API_KEY, DUOMI_VIDEO_GENERATION_URL, DUOMI_VIDEO_STATUS_URL_TEMPLATE,
    DUOMI_VIDEO_MODEL, DUOMI_VIDEO_DURATION, DUOMI_VIDEO_CFG_SCALE,
    VIDEO_STATUS_POLLING_INTERVAL, VIDEO_STATUS_MAX_RETRIES,
    OPENROUTER_API_KEY, OPENROUTER_API_BASE, OPENROUTER_GEMINI_MODEL
)

# Create a session with retry logic for Duomi API calls
duomi_session = requests.Session()
duomi_retries = Retry(total=5, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
duomi_session.mount('http://', HTTPAdapter(max_retries=duomi_retries))
duomi_session.mount('https://', HTTPAdapter(max_retries=duomi_retries))

def call_gemini_video_prompt_optimization(image_description: str, original_keyword: str) -> str:
    """
    调用 Gemini API (通过 OpenRouter) 优化视频生成提示词。
    """
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "sk-or-v1-f21111111111111111111111111111111111111111111111":
        print("Error: OpenRouter API Key is not configured.")
        return None
    
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Simplified prompt template for video generation, explicitly asking for only the prompt
    prompt_template = f"请根据图片描述：'{image_description}' 和关键词：'{original_keyword}'，生成一个简洁的视频生成提示词，富有动态，侧重于核心动作或场景，避免过于复杂的细节，在左下角打上“C29”的水印，以便AI视频模型能生成高质量视频。请直接给出提示词内容，不要包含任何解释性文字或额外说明。"
    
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
            print(f"OpenRouter Gemini video prompt optimization failed for keyword '{original_keyword}': Unexpected response format. Response: {result}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"OpenRouter Gemini video prompt optimization failed for keyword '{original_keyword}': {e}")
        return None

def call_duomi_video_generation(image_url: str, prompt: str, negative_prompt: str = "") -> str:
    """
    调用 Duomi 视频生成 API。
    返回视频任务 ID (task_id)，如果失败则返回 None。
    """
    if not DUOMI_API_KEY or DUOMI_API_KEY == "YOUR_DUOMI_API_KEY":
        print("Error: Duomi API Key is not configured. Please update config.py")
        return None

    headers = {
        'Authorization': DUOMI_API_KEY,
        'Content-Type': 'application/json'
    }
    payload = {
        "model_name": DUOMI_VIDEO_MODEL,
        "image_list": [{"image": image_url}],
        "prompt": prompt,
        "negative_prompt": negative_prompt,
        "cfg_scale": DUOMI_VIDEO_CFG_SCALE,
        "mode": "std",
        "duration": DUOMI_VIDEO_DURATION,
        "callback_url": "https://webhook.site/your-callback-url" # 替换为您的实际回调URL
    }

    try:
        response = duomi_session.post(DUOMI_VIDEO_GENERATION_URL, headers=headers, data=json.dumps(payload), timeout=60)
        response.raise_for_status()
        result = response.json()

        if result and "data" in result and "task_id" in result["data"]:
            task_id = result["data"]["task_id"]
            print(f"Duomi Video Generation Request Successful. Task ID: {task_id}")
            return task_id
        else:
            print(f"Duomi Video Generation Failed: Unexpected response format. Response: {result}")
            return None
    except requests.exceptions.HTTPError as e:
        print(f"Duomi Video Generation Failed with HTTP Error: {e}")
        print(f"Response Status Code: {e.response.status_code}")
        print(f"Response Body: {e.response.text}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Duomi Video Generation Failed: {e}")
        return None

def poll_duomi_video_status(task_id: str) -> str:
    """
    轮询 Duomi 视频生成状态 API。
    返回最终视频 URL，如果失败或超时则返回 None。
    """
    if not DUOMI_API_KEY or DUOMI_API_KEY == "YOUR_DUOMI_API_KEY":
        print("Error: Duomi API Key is not configured. Please update config.py")
        return None

    if not task_id:
        print("Error: No task_id provided for Duomi Video Status polling.")
        return None

    print(f"Polling for video status for Task ID: {task_id} (max {VIDEO_STATUS_MAX_RETRIES} retries, {VIDEO_STATUS_POLLING_INTERVAL}s interval)...")
    
    headers = {
        'Authorization': DUOMI_API_KEY
    }

    for i in range(VIDEO_STATUS_MAX_RETRIES):
        print(f"Attempt {i+1}/{VIDEO_STATUS_MAX_RETRIES}...")
        status_url = DUOMI_VIDEO_STATUS_URL_TEMPLATE.format(task_id=task_id)
        try:
            response = duomi_session.get(status_url, headers=headers, timeout=60)
            response.raise_for_status()
            result = response.json()

            if result and "data" in result and "task_status" in result["data"]:
                status = result["data"]["task_status"]
                print(f"Current Status: {status}")
                if status == "completed" or status == "succeed":
                    if "task_result" in result["data"] and "videos" in result["data"]["task_result"] and len(result["data"]["task_result"]["videos"]) > 0:
                        video_url = result["data"]["task_result"]["videos"][0]["url"]
                        print(f"Video generation completed. Video URL: {video_url}")
                        return video_url
                    else:
                        print(f"Video completed, but no video URL found in response: {result}")
                        return None
                elif status == "failed":
                    print(f"Video generation failed. Response: {result}")
                    return None
            else:
                print(f"Duomi Video Status Polling Failed: Unexpected response format. Response: {result}")
                return None
        except requests.exceptions.HTTPError as e:
            print(f"Duomi Video Status Polling Failed with HTTP Error: {e}")
            print(f"Response Status Code: {e.response.status_code}")
            print(f"Response Body: {e.response.text}")
            return None
        except requests.exceptions.RequestException as e:
            print(f"Duomi Video Status Polling Failed: {e}")
            return None
        
        time.sleep(VIDEO_STATUS_POLLING_INTERVAL)
    
    print("Video status polling timed out.")
    return None
