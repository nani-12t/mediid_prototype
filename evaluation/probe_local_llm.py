"""One-off synthetic evidence probe for an optional local generative model."""

import os

from dotenv import load_dotenv

load_dotenv()

from transformers import AutoModelForSeq2SeqLM, AutoTokenizer


MODEL = os.getenv("LOCAL_LLM_MODEL", "google/flan-t5-small")


def main():
    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL)
    evidence = "Hemoglobin measured 11.2 g/dL on 12 March 2026."
    for question in ("What was the hemoglobin result?", "What is the patient's blood type?"):
        prompt = f"Answer the question using only the evidence. If it is not answered, say INSUFFICIENT_EVIDENCE. Evidence: {evidence} Question: {question} Answer:"
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
        output = model.generate(**inputs, max_new_tokens=64, do_sample=False)
        print(question, "=>", tokenizer.decode(output[0], skip_special_tokens=True))


if __name__ == "__main__":
    main()
