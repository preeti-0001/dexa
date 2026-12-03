import os
os.environ["PHONEMIZER_ESPEAK_PATH"] = r"C:\Program Files\eSpeak NG\espeak-ng.exe"

import sounddevice as sd
import numpy as np
import whisper
from TTS.api import TTS
import sounddevice as sd

import msvcrt



model_name = "tts_models/en/vctk/vits"
tts = TTS(model_name)

whisper_model = whisper.load_model("tiny").to("cuda")


def speak(text, speaker="p225"):
    print(f"🗣️ {text}")

    wav = tts.tts(text=text, speaker=speaker)

    wav = np.array(wav, dtype=np.float32)
    sr = tts.synthesizer.output_sample_rate

    sd.play(wav, samplerate=sr)
    sd.wait()

def transcribe(audio):
    result = whisper_model.transcribe(audio)
    return result["text"]

import numpy as np
import sounddevice as sd

def listen(duration=5, fs=16000):
    print("🎤 Listening...")

    recording = sd.rec(
        int(duration * fs),
        samplerate=fs,
        channels=1,
        dtype="float32"
    )
    sd.wait()
        
    audio = recording.flatten()
    audio = audio / max(0.01, np.max(np.abs(audio)))

    text = transcribe(audio)
     
    print("Transcribing...")
    print(f"{text}")
    return f"You said {text}"


if __name__ == "__main__":
    print("Press keys (s to Start) (ESC to exit)")

    while True:
        key = msvcrt.getch()  # get single key press

        if key == b's':
            print("Start pressed")
            speak("Hello, I am your voice assistant.")
            user_input = listen()
            speak(user_input)


        elif key == b'\x1b':  # ESC key
            print("Exiting...")
            break
    
        
        