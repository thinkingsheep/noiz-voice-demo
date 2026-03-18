"""
Noiz.ai API Demo
Base URL: https://noiz.ai/v1
Auth:     Authorization: <API_KEY>  (原始 base64 字符串，无需 Bearer)
请求体:   TTS 用 multipart/form-data，Voices 用 JSON
"""

import requests
import json
import os
import sys

API_KEY = "Yzc1YTUwNDQtM2EwZS00ZWI0LTk4NDItYTM1M2EzZDhiNmE5JHRoaW5raW5nc2hlZXA4MEBnbWFpbC5jb20="
BASE_URL = "https://noiz.ai/v1"
HEADERS = {"Authorization": API_KEY}


# ─────────────────────────────────────────────
# 声音管理
# ─────────────────────────────────────────────

def list_voices(voice_type=None, keyword=None, skip=0, limit=10):
    """列出可用声音（built-in 或 custom）"""
    params = {"skip": skip, "limit": limit}
    if voice_type:
        params["voice_type"] = voice_type  # "custom" | "built-in"
    if keyword:
        params["keyword"] = keyword
    resp = requests.get(f"{BASE_URL}/voices", headers=HEADERS, params=params)
    data = resp.json()
    voices = data.get("data", {}).get("voices", [])
    print(f"[list_voices] 共 {data.get('data',{}).get('total_count',0)} 个声音")
    for v in voices:
        print(f"  {v['voice_id']}  {v['display_name']}  [{v.get('language','')} {v.get('gender','')}] {v.get('labels','')}")
    return voices


def get_voice(voice_id):
    """获取某个声音详情"""
    resp = requests.get(f"{BASE_URL}/voices/{voice_id}", headers=HEADERS)
    return resp.json()


def clone_voice(audio_path=None, audio_url=None, display_name="cloned_voice",
                denoise=True, language="zh"):
    """
    克隆声音（二选一）
    - audio_path: 本地 WAV/MP3/M4A 文件路径
    - audio_url:  远程音频 URL
    """
    data = {
        "display_name": display_name,
        "denoise": str(denoise).lower(),
        "language": language,
    }
    if audio_path:
        with open(audio_path, "rb") as f:
            files = {"file": (os.path.basename(audio_path), f)}
            resp = requests.post(f"{BASE_URL}/voices", headers=HEADERS, data=data, files=files)
    elif audio_url:
        data["voice_url"] = audio_url
        resp = requests.post(f"{BASE_URL}/voices", headers=HEADERS, data=data)
    else:
        raise ValueError("audio_path 或 audio_url 必须提供一个")
    result = resp.json()
    print(f"[clone_voice] {resp.status_code} => {json.dumps(result, ensure_ascii=False)}")
    return result


def delete_voice(voice_id):
    """删除（软删除）声音"""
    resp = requests.delete(f"{BASE_URL}/voices/{voice_id}", headers=HEADERS)
    return resp.json()


# ─────────────────────────────────────────────
# 情绪增强
# ─────────────────────────────────────────────

def emotion_enhance(text):
    """
    自动为文本添加情绪标注，返回带标注的文本
    示例输出: "[😊#Happy:7]:今天天气真好！"
    """
    resp = requests.post(f"{BASE_URL}/emotion-enhance",
                         headers={**HEADERS, "Content-Type": "application/json"},
                         json={"text": text})
    if resp.status_code == 200:
        ct = resp.headers.get("Content-Type", "")
        if "json" in ct:
            data = resp.json()
            print(f"[emotion_enhance] => {json.dumps(data, ensure_ascii=False)}")
            return data
        else:
            print(f"[emotion_enhance] => {resp.text[:300]}")
            return resp.text
    else:
        print(f"[emotion_enhance] {resp.status_code} {resp.text[:200]}")
        return None


# ─────────────────────────────────────────────
# 文字转语音
# ─────────────────────────────────────────────

def tts(text, voice_id, output_path="output.mp3",
        target_lang="zh", speed=1.0, output_format="mp3",
        emo=None, similarity_enh=False, trim_silence=False):
    """
    文字转语音（POST /v1/text-to-speech，form-data）

    参数:
    - text:           最多 5000 字符
    - voice_id:       声音 ID
    - output_path:    保存路径
    - target_lang:    "zh" / "en" / "ja" / "ko" / "zh+en"
    - speed:          语速 0.5~2.0
    - output_format:  "mp3" 或 "wav"
    - emo:            情绪 JSON 字符串（来自 emotion_enhance 的输出）
    - similarity_enh: 是否增强声音相似度
    - trim_silence:   是否裁掉首尾静音
    """
    data = {
        "text": text,
        "voice_id": voice_id,
        "target_lang": target_lang,
        "speed": speed,
        "output_format": output_format,
        "similarity_enh": str(similarity_enh).lower(),
        "trim_silence": str(trim_silence).lower(),
    }
    if emo:
        data["emo"] = emo if isinstance(emo, str) else json.dumps(emo)

    resp = requests.post(f"{BASE_URL}/text-to-speech", headers=HEADERS, data=data)
    ct = resp.headers.get("Content-Type", "")

    if resp.status_code == 200 and ("audio" in ct or "octet" in ct):
        with open(output_path, "wb") as f:
            f.write(resp.content)
        dur = resp.headers.get("X-Audio-Duration") or resp.headers.get("x-audio-duration")
        ts  = resp.headers.get("X-Timestamp") or resp.headers.get("x-timestamp")
        print(f"[tts] 保存到 {output_path}  大小={len(resp.content)}字节  时长={dur}s  时间戳={ts}")
        return output_path
    else:
        try:
            err = resp.json()
            print(f"[tts] 错误 {resp.status_code}: {json.dumps(err, ensure_ascii=False)}")
        except Exception:
            print(f"[tts] 错误 {resp.status_code}: {resp.text[:200]}")
        return None


# ─────────────────────────────────────────────
# 运行示例
# ─────────────────────────────────────────────

if __name__ == "__main__":
    output_dir = os.path.dirname(os.path.abspath(__file__))

    print("=" * 60)
    print("1. 列出内置声音（中文）")
    print("=" * 60)
    zh_voices = list_voices(voice_type="built-in", keyword="中文", limit=5)
    if not zh_voices:
        all_voices = list_voices(voice_type="built-in", limit=15)
        zh_voices = [v for v in all_voices if v.get("language") == "zh"]

    zh_voice_id = zh_voices[0]["voice_id"] if zh_voices else "3b9f1e27"
    print(f"\n使用声音: {zh_voice_id}")

    print("\n" + "=" * 60)
    print("2. 基础 TTS（中文）")
    print("=" * 60)
    tts(
        text="你好，这是 Noiz AI 语音合成测试。今天天气晴朗，心情愉快！",
        voice_id=zh_voice_id,
        output_path=os.path.join(output_dir, "output_basic.mp3"),
        target_lang="zh",
    )

    print("\n" + "=" * 60)
    print("3. 情绪增强 + TTS")
    print("=" * 60)
    emo_text = "什么？！你说你把我的代码全删了？！……好吧，其实我刚备份了，没事的。"
    emo_result = emotion_enhance(emo_text)

    # 如果 emotion_enhance 返回带标注的文本，直接用于 TTS
    annotated_text = emo_text
    if isinstance(emo_result, str) and emo_result:
        annotated_text = emo_result
    elif isinstance(emo_result, dict):
        annotated_text = emo_result.get("text") or emo_result.get("data") or emo_text

    tts(
        text=annotated_text,
        voice_id=zh_voice_id,
        output_path=os.path.join(output_dir, "output_emotion.mp3"),
        target_lang="zh",
    )

    print("\n" + "=" * 60)
    print("4. 英文 TTS（内置英文声音）")
    print("=" * 60)
    en_voices = [v for v in list_voices(voice_type="built-in", limit=15)
                 if v.get("language") == "en"]
    en_voice_id = en_voices[0]["voice_id"] if en_voices else "0e4ab6ec"
    tts(
        text="Hello! This is a voice synthesis demo using Noiz AI. The voice sounds natural and expressive.",
        voice_id=en_voice_id,
        output_path=os.path.join(output_dir, "output_english.mp3"),
        target_lang="en",
    )

    # ── 克隆声音示例（有本地音频文件时取消注释）──
    # print("\n" + "=" * 60)
    # print("5. 克隆声音 + TTS")
    # print("=" * 60)
    # result = clone_voice(
    #     audio_path="sample_voice.wav",   # 替换为你的 10~30 秒音频
    #     display_name="my_clone",
    #     language="zh",
    # )
    # cloned_id = (result.get("data") or {}).get("voice_id") or result.get("voice_id")
    # if cloned_id:
    #     tts("用我自己的声音说这句话", cloned_id, "output_cloned.mp3")
