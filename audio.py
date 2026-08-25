import json
import os
import wave

import numpy as np
import sounddevice as sd

import config
import logger

INPUT_SAMPLE_RATE = config.get_config_value(
    "audio.input_sample_rate"
)

WHISPER_SAMPLE_RATE = config.get_config_value(
    "audio.whisper_sample_rate"
)

CHANNELS = config.get_config_value(
    "audio.channels"
)

from scipy.signal import resample_poly

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")


with open(CONFIG_FILE, "r", encoding="utf-8") as f:
    config = json.load(f)


MIC_NAME = config.get(
    "microphone",
    None
)
WAV_FILE = os.path.join(
    BASE_DIR,
    "temp",
    "record.wav"
)



recording = []
stream = None
is_recording = False

def find_microphone():

    devices = sd.query_devices()

    for index, device in enumerate(devices):

        if device["max_input_channels"] > 0:

            if MIC_NAME is None:
                logger.info(
                    f"Auto selected microphone: {index} {device['name']}"
                )
                return index

            if MIC_NAME.lower() in device["name"].lower():

                print("Using microphone:")
                print(index, device["name"])

                logger.info(
                    f"Selected microphone: {index} {device['name']}"
                )

                return index

    raise RuntimeError("Microphone not found")

def audio_callback(indata, frames, time_info, status):

    if status:
        print(status)

    recording.append(indata.copy())


def start_recording():

    global stream
    global recording
    global is_recording

    print("START RECORD FUNCTION")
    logger.info("Recording start requested")
    logger.info(
    f"Audio config: input={INPUT_SAMPLE_RATE}, whisper={WHISPER_SAMPLE_RATE}, channels={CHANNELS}"
     )

    recording = []

    stream = sd.InputStream(
        samplerate=INPUT_SAMPLE_RATE,
        channels=CHANNELS,
        dtype="float32",
        device=find_microphone(),
        callback=audio_callback
    )

    stream.start()

    is_recording = True

    print("🎙️ Recording...")
    logger.info("Microphone recording started")


def stop_recording():

    global is_recording

    print("STOP RECORD FUNCTION")
    logger.info("Recording stop requested")

    if not is_recording:
        return None


    try:
        stream.stop()
        stream.close()

    except sd.PortAudioError as e:
        print("Stream cleanup error:", e)
    except OSError as e:
        print("OS-level audio error:", e)

    is_recording = False


    if len(recording) == 0:
        print("No audio")
        return None


    audio = np.concatenate(recording, axis=0)

    print("Recording finished")
    logger.info(
    f"Recording finished, samples={audio.shape}"
)

    print("Audio samples:", audio.shape)
    print("Max volume:", np.max(np.abs(audio)))
    
    return audio


def save_wav(audio):

    audio = audio.flatten()

    audio = resample_poly(
        audio,
        WHISPER_SAMPLE_RATE,
        INPUT_SAMPLE_RATE
    )

    audio_int16 = (
        audio * 32767
    ).astype(np.int16)

    with wave.open(WAV_FILE, "wb") as wf:

        wf.setnchannels(CHANNELS)

        wf.setsampwidth(2)

        wf.setframerate(WHISPER_SAMPLE_RATE)

        wf.writeframes(
            audio_int16.tobytes()
        )

    print("WAV saved")
    logger.info(
    f"WAV saved: {WAV_FILE}"
)

    return WAV_FILE
