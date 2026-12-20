import re
def detect_emotion(text):
    words = set(re.findall(r"\w+",text.lower()))
    for emotion, keys in (("sad","sad upset depressed lonely unhappy"),("angry","angry furious annoyed"),("happy","happy excited awesome great glad")):
        if words.intersection(keys.split()):
            return {"emotion": emotion}
    return {"emotion":"neutral"}
