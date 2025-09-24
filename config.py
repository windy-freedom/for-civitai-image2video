# config.py

# Gemini API Key (从 Google Cloud Platform 获取)
# 请将 'YOUR_GEMINI_API_KEY' 替换为您的实际API密钥
GEMINI_API_KEY = "AIzaSyDRCodg2AJR54LLo9RgYNuwhytgM_bpxQ0"

# Duomi API Key (从 Duomi API 平台获取)
# 请将 'YOUR_DUOMI_API_KEY' 替换为您的实际API密钥
DUOMI_API_KEY = "hpZyr8TglNSwMXcwlFnqVH4IgN"

# Duomi 图片生成 API 端点
DUOMI_IMAGE_GENERATION_URL = "https://duomiapi.com/v1/images/generations"

# Duomi 视频生成 API 端点
DUOMI_VIDEO_GENERATION_URL = "https://duomiapi.com/api/video/kling/v1/videos/image2video"

# Duomi 视频生成状态查询 API 端点模板
# {task_id} 将在运行时替换
DUOMI_VIDEO_STATUS_URL_TEMPLATE = "https://duomiapi.com/api/video/kling/v1/videos/image2video/{task_id}"

# Duomi 图片生成模型 (可根据需求修改)
DUOMI_IMAGE_MODEL = "black-forest-labs/FLUX.1-schnell"
# Duomi 图片尺寸 (可根据需求修改)
DUOMI_IMAGE_SIZE = "720x1280"
# Duomi 图片生成步数
DUOMI_IMAGE_NUM_INFERENCE_STEPS = 20
# Duomi 图片生成指导尺度
DUOMI_IMAGE_GUIDANCE_SCALE = 7.5

# Duomi 视频生成模型 (可根据需求修改)
DUOMI_VIDEO_MODEL = "kling-v2-1"
# Duomi 视频时长 (秒)
DUOMI_VIDEO_DURATION = 5
# Duomi 视频生成 CFG Scale
DUOMI_VIDEO_CFG_SCALE = 0.5

# 视频状态查询轮询间隔 (秒)
VIDEO_STATUS_POLLING_INTERVAL = 60
# 视频状态查询最大尝试次数
VIDEO_STATUS_MAX_RETRIES = 60 # 5 minutes total wait time (60 * 5 seconds)

# Freeimage.host API 配置
FREEIMAGE_API_KEY = "6d207e02198a847aa98d0a2a901485a5"
FREEIMAGE_UPLOAD_URL = "https://freeimage.host/api/1/upload"

# OpenRouter API 配置
OPENROUTER_API_KEY = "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" # 替换为您的实际 OpenRouter API 密钥
OPENROUTER_API_BASE = "https://openrouter.ai/api/v1"
OPENROUTER_GEMINI_MODEL = "google/gemini-2.5-flash" # OpenRouter 上 Gemini Pro 的模型名称

# 输出视频保存目录
OUTPUT_VIDEO_DIR = "output_videos"

# 输出图片提示词和关键词保存目录
OUTPUT_PROMPTS_DIR = "output_image_prompts"

# 图片评分阈值 (0-10分)
IMAGE_SCORE_THRESHOLD = 8

# 图像和视频生成服务配置
# 可选值: "DUOMI_IMAGE_GENERATION", "GEMINI_IMAGE_GENERATION" (未来可扩展其他服务)
IMAGE_GENERATION_SERVICE = "GEMINI_IMAGE_GENERATION" # Changed to use Gemini for image generation
VIDEO_GENERATION_SERVICE = "DUOMI_VIDEO_GENERATION"
