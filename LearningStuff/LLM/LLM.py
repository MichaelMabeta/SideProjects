import re

with open("the-verdict.txt", "r", encoding="utf-8") as f:
    raw_text = f.read()

preprocessed = re.split(r'([,.:;?"()\']|\s)', raw_text)
preprocessed = [item for item in preprocessed if item.strip]

