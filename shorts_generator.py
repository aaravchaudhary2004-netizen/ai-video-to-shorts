import os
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
    ydl_opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": output_path,
        "quiet": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    return output_path


def analyze_video_multimodal(video_path: str) -> list[dict]:
    print("Uploading video to Gemini for frame & audio analysis...")
    video_file = client.files.upload(file=video_path)

    while video_file.state.name == "PROCESSING":
        time.sleep(5)
        video_file = client.files.get(name=video_file.name)

    if video_file.state.name == "FAILED":
        raise ValueError("Video processing failed on Gemini servers.")

    prompt = """
    Analyze this entire video—both the visual frames (expressions, visual hooks, action, scene changes)
    and the audio track (speech hooks, vocal energy, punchlines, emotional peaks).

    Extract the top 3 to 5 standalone segments (each between 20 and 58 seconds long)
    that would perform best on YouTube Shorts and Instagram Reels.
    Ensure each clip starts with a strong hook and ends on a complete thought.
    """

    response = client.models.generate_content(
        model="gemini-2.5-pro",
        contents=[video_file, prompt],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ClipList,
            temperature=0.2,
        ),
    )

    client.files.delete(name=video_file.name)
    result = json.loads(response.text)
    return result["clips"]


def get_smart_crop_x(video_path: str, start_sec: float, end_sec: float) -> int:
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    target_width = int(height * (9 / 16))

    if target_width >= width:
        cap.release()
        return 0

    mp_face = mp.solutions.face_detection.FaceDetection(
        model_selection=1, min_detection_confidence=0.5
    )

    start_frame = int(start_sec * fps)
    end_frame = int(end_sec * fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
    face_centers = []

    frame_idx = start_frame
    while cap.isOpened() and frame_idx < end_frame:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_idx % 15 == 0:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = mp_face.process(rgb_frame)
            if results.detections:
                bbox = results.detections[0].location_data.relative_bounding_box
                center_x = int((bbox.xmin + bbox.width / 2) * width)
                face_centers.append(center_x)
        frame_idx += 1

    cap.release()
    avg_center = int(sum(face_centers) / len(face_centers)) if face_centers else width // 2
    crop_x = max(0, min(width - target_width, avg_center - target_width // 2))
    return crop_x


def timestamp_to_seconds(ts: str) -> float:
    parts = [float(p) for p in ts.strip().split(":")]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return parts[0] * 60 + parts[1]


def render_vertical_clips(video_path: str, clips: list[dict], output_dir: str = "shorts_output"):
    os.makedirs(output_dir, exist_ok=True)
    cap = cv2.VideoCapture(video_path)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    target_width = min(width, int(height * (9 / 16)))
    cap.release()

    for idx, clip in enumerate(clips, 1):
        start_sec = timestamp_to_seconds(clip["start_time"])
        end_sec = timestamp_to_seconds(clip["end_time"])
        duration = max(1.0, end_sec - start_sec)

        crop_x = get_smart_crop_x(video_path, start_sec, end_sec)
        safe_title = "".join(c if c.isalnum() else "_" for c in clip["title"])[:30]
        out_file = os.path.join(output_dir, f"short_{idx}_{safe_title}.mp4")

        print(f"Rendering Clip {idx}: {clip['title']} ({clip['start_time']} - {clip['end_time']})")

        cmd = [
            "ffmpeg", "-y",
            "-ss", str(start_sec),
            "-i", video_path,
            "-t", str(duration),
            "-vf", f"crop={target_width}:{height}:{crop_x}:0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            out_file,
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"Saved: {out_file} | Reason: {clip['virality_reason']}\n")


if __name__ == "__main__":
    INPUT_SOURCE = "https://youtu.be/TlQNohBQBnU?si=h_WVVmevtqk7Bi2a"

    if INPUT_SOURCE.startswith("http"):
        print("Downloading video...")
        local_video = download_video(INPUT_SOURCE)
    else:
        local_video = INPUT_SOURCE

    extracted_clips = analyze_video_multimodal(local_video)
    render_vertical_clips(local_video, extracted_clips)

