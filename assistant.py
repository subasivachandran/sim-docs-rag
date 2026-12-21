"""Small, inspectable retriever with optional local generation. No web access needed."""

import argparse
import csv
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

from local_model import chat

HERE = Path(__file__).resolve().parent


def read_rows(name):
    with (HERE / name).open(encoding="utf-8") as file:
        return list(csv.DictReader(file, delimiter="|"))


notes = read_rows("notes.txt")
sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
index = vectorizer.fit_transform([row["topic"] + " " + row["text"] for row in notes])


def retrieve(question, k=3):
    # The vectors are L2-normalised, so their dot product is cosine similarity.
    scores = (index @ vectorizer.transform([question]).T).toarray().ravel()
    return [(notes[i], float(scores[i])) for i in scores.argsort()[::-1][:k] if scores[i] >= 0.12]


def answer(question, llm=False, guard=True):
    hits = retrieve(question)
    ids = [row["id"] for row, _ in hits]
    empty = {"answer": "INSUFFICIENT", "source": "NONE", "url": "", "title": "", "hits": ids}
    if not hits:
        return empty
    best, score = hits[0]
    # A single generic term such as "file" can create a high but irrelevant match.
    # This heuristic was chosen after reviewing the development set.
    if guard:
        tokens = vectorizer.build_analyzer()
        overlap = set(tokens(question)) & set(tokens(best["topic"] + " " + best["text"]))
        if score < 0.30 and len(overlap) < 2:
            return empty
    text = best["text"]
    if llm:
        # Keep the citation under program control. Only the best note is supplied.
        messages = [
            {
                "role": "system",
                "content": "Answer using only the supplied note. Keep literal "
                "numbers, units and API names. If unsupported return INSUFFICIENT. No URLs.",
            },
            {"role": "user", "content": f"Question: {question}\nEvidence: {text}"},
        ]
        text = chat(messages)["content"].strip()
        if not text or text.upper().startswith("INSUFFICIENT"):
            return empty
    title, url = sources[best["id"][0]]
    return {
        "answer": text,
        "source": best["id"],
        "url": url,
        "title": title,
        "hits": ids,
        "score": score,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("question", nargs="?", default="How do I calculate S11 from voltage waves?")
    cli.add_argument("--llm", action="store_true")
    args = cli.parse_args()
    try:
        result = answer(args.question, args.llm)
    except RuntimeError as err:
        cli.error(str(err))
    print("Ollama + retrieval" if args.llm else "Extractive baseline | TF-IDF")
    print(result["answer"])
    if result["url"]:
        print(f"[{result['source']}] {result['title']}\n{result['url']}")
    else:
        print("No supporting note. Consult the manual or narrow the question.")
