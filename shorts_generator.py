import sys
﻿import os
import time
import json
import subprocess
import cv2
import mediapipe as mp
import yt_dlp
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

client = genai.Client()


class VideoClip(BaseModel):
    title: str = Field(description="Catchy title for the Short/Reel")
    start_time: str = Field(description="Start timestamp in MM:SS or HH:MM:SS format")
    end_time: str = Field(description="End timestamp in MM:SS or HH:MM:SS format")
    virality_reason: str = Field(description="Why this audio + visual moment works as a short")


class ClipList(BaseModel):
    clips: list[VideoClip]


def download_video(url: str, output_path: str = "input_video.mp4") -> str:
    if os.path.exists(output_path):
        os.remove(output_path)
    max_h = int(os.getenv("MAX_VIDEO_HEIGHT", "720"))
    if max_h > 0:
        fmt = (
            f"bestvideo[height<={max_h}][ext=mp4]+bestaudio[ext=m4a]/"
            f"best[height<={max_h}][ext=mp4]/"
            f"best[height<={max_h}]/best"
        )
    else:
        fmt = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
    ydl_opts = {
        "format": fmt,
        "merge_output_format": "mp4",
        "outtmpl": output_path,
        "quiet": True,
        "remote_components": ["ejs:github"],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    return output_path

if __name__ == "__main__":
    INPUT_SOURCE = sys.argv[1] if len(sys.argv) > 1 else "https://youtu.be/KffYsBqrBVo?si=0azju18R-gwmRTzt"

    if INPUT_SOURCE.startswith("http"):
        print("Downloading video...")
        local_video = download_video(INPUT_SOURCE)
    else:
        local_video = INPUT_SOURCE

    extracted_clips = analyze_video_multimodal(local_video)
    render_vertical_clips(local_video, extracted_clips)
ydl_opts = {
        "format": (
            "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/"
            "best[height<=1080][ext=mp4]/"
            "best[height<=1080]/best"
        ),
        "merge_output_format": "mp4",
        "outtmpl": "input_video.%(ext)s",
        "noplaylist": True,
        "remote_components": ["ejs:github"],
    }

