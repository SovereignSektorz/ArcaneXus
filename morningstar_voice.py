#!/data/data/com.termux/files/usr/bin/python
import json
import re
import signal
import subprocess
import sys
import time
import urllib.request

LOCAL_URL = "http://127.0.0.1:11434/api/chat"
BROKER_URL = "http://127.0.0.1:1124/health"
TAGS_URL = "http://127.0.0.1:11434/api/tags"
MODEL = "morningstar-abliterated"
SYSTEM_MSG = {
    "role": "system",
    "content": "/no_think You are MorningStar on Human Node 1121 ROOT. Reply in 1 to 3 concise plain spoken sentences. No markdown, lists, or emojis."
}
history = [SYSTEM_MSG]
MAX_HISTORY_MESSAGES = 4
OPTIONS = {
    "num_ctx": 1024,
    "num_thread": 2,
    "num_predict": 160,
    "repeat_penalty": 1.15,
    "temperature": 0.65,
}
wake_locked = False
stop_requested = False


def clean_tts(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S | re.I)
    text = re.sub(r"</?think>", "", text, flags=re.I)
    text = re.sub(r"[\x60*_#>]", "", text)
    text = re.sub(r"^\s*[-+]\s+", "", text, flags=re.M)
    return re.sub(r"\s+", " ", text).strip()


def speak(text):
    text = clean_tts(text)
    if text:
        subprocess.run(
            ["termux-tts-speak", "-r", "1.15", text],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
            check=False,
        )


def listen():
    try:
        result = subprocess.run(
            ["termux-speech-to-text"],
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
        output = (result.stdout or "").strip()
        if output.lower() in ("", "null", "none"):
            return ""
        return output
    except subprocess.TimeoutExpired:
        return ""


def quick_telemetry(prompt):
    p = prompt.lower()
    if "node health" not in p and "broker status" not in p and "morningstar status" not in p:
        return None
    try:
        with urllib.request.urlopen(BROKER_URL, timeout=1) as response:
            broker = "online" if response.status == 200 else "unavailable"
    except Exception:
        broker = "offline"
    try:
        with urllib.request.urlopen(TAGS_URL, timeout=1) as response:
            tags = json.loads(response.read().decode())
        available = any(x.get("name", "").startswith(MODEL) for x in tags.get("models", []))
        ollama = "online" if available else "online, model not listed"
    except Exception:
        ollama = "offline"
    try:
        mem = subprocess.check_output(
            ["sh", "-c", "awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo"],
            text=True, timeout=2
        ).strip()
    except Exception:
        mem = "unknown"
    return f"Available memory is {mem} megabytes. MorningStar bridge is {broker}. Local Ollama is {ollama}."


def stream_ollama(prompt):
    global history
    history.append({"role": "user", "content": prompt})
    history = [SYSTEM_MSG] + history[1:][-MAX_HISTORY_MESSAGES:]

    payload = {
        "model": MODEL,
        "stream": True,
        "think": False,
        "keep_alive": "2m",
        "options": OPTIONS,
        "messages": history,
    }
    request = urllib.request.Request(
        LOCAL_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    sentence_buffer = ""
    filtered_reply = []
    markup_buffer = ""
    in_think = False

    def emit_sentences(final=False):
        nonlocal sentence_buffer
        while sentence_buffer:
            match = re.search(r"(?:[.!?][\"'’)]*(?:\s+|$)|\n+)", sentence_buffer)
            if not match:
                break
            end = match.end()
            candidate = sentence_buffer[:end].strip()
            sentence_buffer = sentence_buffer[end:]
            if re.fullmatch(r"\s*\d+[.)]\s*", candidate):
                continue
            spoken = clean_tts(candidate)
            if spoken:
                print("MorningStar: " + spoken, flush=True)
                speak(spoken)
        if final and sentence_buffer.strip():
            spoken = clean_tts(sentence_buffer)
            sentence_buffer = ""
            if re.fullmatch(r"\s*\d+[.)]\s*", spoken):
                return
            if spoken:
                print("MorningStar: " + spoken, flush=True)
                speak(spoken)

    def filter_chunk(chunk, final=False):
        nonlocal markup_buffer, in_think, sentence_buffer
        markup_buffer += chunk
        visible = ""
        while markup_buffer:
            if in_think:
                end = re.search(r"</think\s*>", markup_buffer, flags=re.I)
                if end:
                    markup_buffer = markup_buffer[end.end():]
                    in_think = False
                    continue
                if final:
                    markup_buffer = ""
                else:
                    markup_buffer = markup_buffer[-10:]
                break
            start = re.search(r"<think\s*>", markup_buffer, flags=re.I)
            if start:
                visible += markup_buffer[:start.start()]
                markup_buffer = markup_buffer[start.end():]
                in_think = True
                continue
            if final:
                visible += markup_buffer
                markup_buffer = ""
            else:
                keep = 10
                if len(markup_buffer) > keep:
                    visible += markup_buffer[:-keep]
                    markup_buffer = markup_buffer[-keep:]
                break
        if visible:
            filtered_reply.append(visible)
            sentence_buffer += visible
            emit_sentences()
        if final:
            emit_sentences(final=True)

    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            for raw in response:
                if stop_requested:
                    break
                if not raw.strip():
                    continue
                item = json.loads(raw.decode("utf-8"))
                message = item.get("message") or {}
                chunk = message.get("content") or ""
                if chunk:
                    filter_chunk(chunk)
                if item.get("done"):
                    break
        filter_chunk("", final=True)
    except Exception:
        raise

    answer = clean_tts("".join(filtered_reply))
    if answer:
        history.append({"role": "assistant", "content": answer})
        history = [SYSTEM_MSG] + history[1:][-MAX_HISTORY_MESSAGES:]


def shutdown(_signum=None, _frame=None):
    global stop_requested
    stop_requested = True
    if wake_locked:
        subprocess.run(["termux-wake-unlock"], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raise SystemExit(0)


def main():
    global wake_locked
    subprocess.run(["termux-wake-lock"], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wake_locked = True
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    empty_streak = 0
    print("MorningStar streaming voice ready. Say exit voice to stop.", flush=True)

    while True:
        print("\n[MorningStar Listening...]", flush=True)
        prompt = listen()
        if not prompt:
            empty_streak += 1
            print(f"No speech detected ({empty_streak}/3).", flush=True)
            if empty_streak >= 3:
                try:
                    input("Paused after three silent captures. Press Enter to resume listening...")
                except EOFError:
                    time.sleep(10)
                empty_streak = 0
            else:
                time.sleep(1.5)
            continue

        empty_streak = 0
        print("1121 ROOT: " + prompt, flush=True)
        lowered = prompt.lower()
        if any(term in lowered for term in ("exit voice", "quit voice", "shut down voice")):
            speak("MorningStar voice offline.")
            break

        fast = quick_telemetry(prompt)
        if fast:
            print("MorningStar: " + fast, flush=True)
            speak(fast)
            continue

        try:
            stream_ollama(prompt)
        except Exception as error:
            print("Inference error: " + type(error).__name__, flush=True)
            speak("Local inference error.")
            time.sleep(1)

    shutdown()


if __name__ == "__main__":
    main()
