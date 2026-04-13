from TTS.api import TTS

tts = TTS()

# This returns ModelManager
manager = tts.list_models()

# Now call method to get actual list
models = manager.list_models()

for m in models:
    print(m)