import os
import requests
import json
import time
import sys
from urllib.parse import urlparse, urlunparse
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import (
    OUTPUT_VIDEO_DIR, OUTPUT_PROMPTS_DIR,
    VIDEO_STATUS_POLLING_INTERVAL, VIDEO_STATUS_MAX_RETRIES,
    IMAGE_SCORE_THRESHOLD
)
from generation_factory import get_image_generation_service, get_video_generation_service, get_image_scoring_service

# --- Main Execution Flow ---
if __name__ == "__main__":
    print("\n--- Starting Image to Video Generation Flow ---")

    image_service = get_image_generation_service()
    video_service = get_video_generation_service()
    image_scoring_service = get_image_scoring_service()

    while True:
        image_keyword = input("请输入图片生成关键词 (e.g., '赛博朋克城市') 或输入 'exit' 退出: ")
        if image_keyword.lower() == 'exit':
            print("Exiting program.")
            break
        if not image_keyword:
            print("图片关键词不能为空，请重新输入。")
            continue

        num_loops_str = input("请输入要循环的次数 (输入 '1' 为单次运行): ")
        try:
            num_loops = int(num_loops_str)
            if num_loops <= 0:
                print("循环次数必须是正整数，请重新输入。")
                continue
        except ValueError:
            print("无效的循环次数，请输入一个数字。")
            continue

        for i in range(num_loops):
            print(f"\n--- Starting Loop {i+1}/{num_loops} for keyword: {image_keyword} ---")

            # 1. Get image generation keyword from user and optimize with Gemini (via OpenRouter)
            print(f"Original Image Keyword: {image_keyword}")

            print("\n--- Step 1: Optimizing image prompt with Gemini (via OpenRouter) ---")
            optimized_image_prompt = image_service.optimize_image_prompt(image_keyword)
            if not optimized_image_prompt:
                print("Gemini 图片提示词优化失败。跳过当前循环。")
                continue
            print(f"Optimized Image Prompt: {optimized_image_prompt}")

            # 2. Duomi 图片生成
            print("\n--- Step 2: Generating image ---")
            generated_image_result = image_service.generate_image(optimized_image_prompt, negative_prompt="blurry, low quality, deformed, bad anatomy")
            
            if not generated_image_result:
                print("图片生成失败。跳过当前循环。")
                continue

            image_bytes = None
            public_image_url = None

            # Check if the result is bytes (from Gemini) or a URL string (from Duomi)
            if isinstance(generated_image_result, bytes):
                print("Image generated successfully (bytes received).")
                image_bytes = generated_image_result
            elif isinstance(generated_image_result, str):
                print(f"Image generated successfully. Image URL: {generated_image_result}")
                # This is a URL, so download the image
                print("\n--- Step 3: Downloading image from URL ---")
                session = requests.Session()
                retries = Retry(total=5, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
                session.mount('http://', HTTPAdapter(max_retries=retries))
                session.mount('https://', HTTPAdapter(max_retries=retries))

                try:
                    image_response = session.get(generated_image_result, timeout=60)
                    image_response.raise_for_status()
                    image_bytes = image_response.content
                    print("Image downloaded successfully.")
                except requests.exceptions.RequestException as e:
                    print(f"Error downloading image from URL after retries: {e}. Skipping current loop.")
                    continue
            else:
                print(f"Unexpected image generation result type: {type(generated_image_result)}. Skipping current loop.")
                continue

            if not image_bytes:
                print("无法获取图片字节。跳过当前循环。")
                continue

            # Save the generated image to the specified directory
            image_filename = None
            try:
                os.makedirs("output_images", exist_ok=True) # Ensure output_images directory exists
                datetime_str = time.strftime("%Y%m%d_%H%M%S")
                sanitized_keyword = "".join([c for c in image_keyword if c.isalnum() or c in (' ', '_')]).strip()
                sanitized_keyword = sanitized_keyword.replace(' ', '_')
                
                image_filename = os.path.join("output_images", f"{datetime_str}_{sanitized_keyword}_image.png")
                
                with open(image_filename, 'wb') as f:
                    f.write(image_bytes)
                print(f"Generated image saved to: {image_filename}")
            except Exception as e:
                print(f"Error saving generated image locally: {e}. Skipping current loop.")
                continue

            # 5. Score the generated image
            print("\n--- Step 5: Scoring the generated image ---")
            image_score = image_scoring_service.score_image(image_bytes, optimized_image_prompt)
            print(f"图片得分: {image_score} (阈值: {IMAGE_SCORE_THRESHOLD})")

            if image_score < IMAGE_SCORE_THRESHOLD:
                print(f"图片得分 {image_score} 低于阈值 {IMAGE_SCORE_THRESHOLD}。跳过该图片的视频生成。")
                continue

            # Upload the image to Freeimage.host
            print("\n--- Step 4: Uploading image to Freeimage.host ---")
            public_image_url = image_service.upload_image(image_bytes)
            if not public_image_url:
                print("图片上传到 Freeimage.host 失败。跳过当前循环。")
                continue
            print(f"Public Image URL from Freeimage.host: {public_image_url}")

            # 3. Optimize video generation prompt with Gemini (via OpenRouter)
            image_description_for_video = optimized_image_prompt 
            print(f"Image Description for Video Prompt Optimization (derived from optimized image prompt): {image_description_for_video}")

            print("\n--- Step 6: Optimizing video prompt with Gemini (via OpenRouter) ---")
            optimized_video_prompt = video_service.optimize_video_prompt(image_description_for_video, image_keyword)
            if not optimized_video_prompt:
                print("Gemini 视频提示词优化失败。跳过当前循环。")
                continue
            print(f"Optimized Video Prompt: {optimized_video_prompt}")

            # 4. Duomi 视频生成
            print("\n--- Step 7: Generating video with Duomi API ---")
            video_task_id = video_service.generate_video(public_image_url, optimized_video_prompt, negative_prompt="blurry, low quality, static, deformed")
            if not video_task_id:
                print("Duomi 视频生成请求失败。无法进行视频状态检查。跳过当前循环。")
                continue
            print(f"Duomi Video Generation Task ID: {video_task_id}")

            # 6. Duomi 视频状态轮询
            print(f"\n--- Step 8: Polling Duomi Video Status for Task ID: {video_task_id} ---")
            final_video_url = video_service.poll_video_status(video_task_id)
            if final_video_url:
                print(f"\n--- 视频生成成功！最终视频 URL: {final_video_url} ---")
            else:
                print("\n--- Duomi 视频生成或轮询失败。跳过当前循环。---")
                continue

            print("\n--- 图像到视频生成流程完成 ---")
            print("\n在继续之前，请确保 config.py 中的 DUOMI_API_KEY, FREEIMAGE_API_KEY, 和 OPENROUTER_API_KEY 已正确设置。")

            # Save the final video to the specified directory
            if final_video_url:
                try:
                    os.makedirs(OUTPUT_VIDEO_DIR, exist_ok=True)
                    datetime_str = time.strftime("%Y%m%d_%H%M%S")
                    sanitized_keyword = "".join([c for c in image_keyword if c.isalnum() or c in (' ', '_')]).strip()
                    sanitized_keyword = sanitized_keyword.replace(' ', '_')
                    
                    video_filename = os.path.join(OUTPUT_VIDEO_DIR, f"{datetime_str}_{sanitized_keyword}_video.mp4")
                    
                    print(f"\n--- Step 9: Downloading final video from {final_video_url} to {video_filename} ---")
                    
                    video_session = requests.Session()
                    video_retries = Retry(total=5, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
                    video_session.mount('http://', HTTPAdapter(max_retries=video_retries))
                    video_session.mount('https://', HTTPAdapter(max_retries=video_retries))

                    video_response = video_session.get(final_video_url, stream=True, timeout=120)
                    video_response.raise_for_status()
                    
                    total_size = int(video_response.headers.get('content-length', 0))
                    downloaded_size = 0
                    
                    with open(video_filename, 'wb') as f:
                        for chunk in video_response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                                downloaded_size += len(chunk)
                    print(f"Final video saved to: {video_filename} (Total size: {downloaded_size} bytes)")
                except requests.exceptions.HTTPError as e:
                    print(f"Error downloading final video - HTTP Error: {e}. Skipping current loop.")
                    continue
                except requests.exceptions.ConnectionError as e:
                    print(f"Error downloading final video - Connection Error: {e}. Skipping current loop.")
                    continue
                except requests.exceptions.Timeout as e:
                    print(f"Error downloading final video - Timeout Error: {e}. Skipping current loop.")
                    continue
                except requests.exceptions.RequestException as e:
                    print(f"Error downloading final video - Request Exception: {e}. Skipping current loop.")
                    continue
                except Exception as e:
                    print(f"An unexpected error occurred while saving the video: {e}. Skipping current loop.")
                    continue

            # Save keywords, prompts, and image URL to a file
            try:
                os.makedirs(OUTPUT_PROMPTS_DIR, exist_ok=True)
                datetime_str = time.strftime("%Y%m%d_%H%M%S")
                sanitized_keyword = "".join([c for c in image_keyword if c.isalnum() or c in (' ', '_')]).strip()
                sanitized_keyword = sanitized_keyword.replace(' ', '_')
                
                output_filename = os.path.join(OUTPUT_PROMPTS_DIR, f"{datetime_str}_{sanitized_keyword}_prompts.txt")
                
                with open(output_filename, 'w', encoding='utf-8') as f:
                    f.write(f"Original Image Keyword: {image_keyword}\n")
                    f.write(f"Optimized Image Prompt: {optimized_image_prompt}\n")
                    f.write(f"Optimized Video Prompt: {optimized_video_prompt}\n")
                    f.write(f"Public Image URL: {public_image_url}\n")
                print(f"Keywords, prompts, and image URL saved to: {output_filename}")
            except Exception as e:
                print(f"Error saving keywords, prompts, and image URL: {e}. Skipping current loop.")
                continue
