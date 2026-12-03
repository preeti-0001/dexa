import os
os.environ["PHONEMIZER_ESPEAK_PATH"] = r"C:\Program Files\eSpeak NG\espeak-ng.exe"

import sounddevice as sd
import numpy as np
import whisper
from TTS.api import TTS
import sounddevice as sd

model_name = "tts_models/en/vctk/vits"
tts = TTS(model_name)

whisper_model = whisper.load_model("tiny")


global start
start=False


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

def listen(duration=5, fs=16000):
    global start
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
        
    if "hello" in text.lower():
        start = True
        return "Let's start!"

    if start:
        if "stop" in text.lower():
            start = False
            return "Goodbye!"
        print("🧠 Transcribing...")
        print(f"👂 {text}")
        return f"You said {text}"
    
    return False


if __name__ == "__main__":
    speak(f"To start say 'hello'. To stop say 'stop'.")
    
    while True:
        user_input = listen()
        
        if user_input != False:
            speak(user_input)
        
            if "goodbye!" in user_input.lower(): 
                break