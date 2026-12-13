def request_messages(instructions, turns, question, *, keep=2):
    if keep < 0:
        raise ValueError("Invalid history size")
    messages = [{"role": "developer", "content": instructions}]
    for prompt, answer in turns[max(0, len(turns) - keep):]:
        messages.extend([
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": answer},
        ])
    messages.append({"role": "user", "content": question})
    return messages

if __name__ == "__main__":
    turns = [("First request", "First answer"), ("Return policy?", "Keep the receipt.")]
    messages = request_messages("Answer using the policy", turns, "What if it is lost?", keep=1)
    assert messages[-2]["content"] == "Keep the receipt."
    assert len(request_messages("Instructions", turns, "Question", keep=0)) == 2
    print(" ".join(item["role"] for item in messages))
