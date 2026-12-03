"""Transcribe the French release's speech lines with Whisper: transcribe_fr.py <wav dir> <out.json> [limit]"""
import json, os, sys, time
import torch, torchaudio
from transformers import pipeline

wav_dir, out = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else None
names = sorted(f for f in os.listdir(wav_dir) if f.lower().endswith('.wav'))[:limit]

done = json.load(open(out, encoding='utf-8')) if os.path.exists(out) else {}
todo = [n for n in names if n[:-4] not in done]
print(f'{len(names)} lines, {len(todo)} to do', flush=True)

asr = pipeline('automatic-speech-recognition', model='openai/whisper-large-v3-turbo',
               dtype=torch.float16, device='cuda:0')

def load(name):
    wave, rate = torchaudio.load(os.path.join(wav_dir, name))
    wave = wave.mean(0)
    if wave.numel() < 1600:  # an empty or near-silent file: a second of silence
        wave = torch.zeros(16000); rate = 16000
    if rate != 16000:
        wave = torchaudio.functional.resample(wave, rate, 16000)
    return {'raw': wave.numpy(), 'sampling_rate': 16000}

start = time.time()
batch = 8
for i in range(0, len(todo), batch):
    chunk = todo[i:i + batch]
    audio = [load(n) for n in chunk]
    if all(len(a['raw']) <= 30 * 16000 for a in audio):
        results = asr(audio, batch_size=batch,
                      generate_kwargs={'language': 'french', 'task': 'transcribe', 'max_new_tokens': 160})
    else:  # a line longer than Whisper's 30 seconds: one at a time, with timestamps
        results = [asr(a, return_timestamps=True,
                       generate_kwargs={'language': 'french', 'task': 'transcribe'}) for a in audio]
    for n, r in zip(chunk, results):
        done[n[:-4]] = r['text'].strip()
    json.dump(done, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'{i + len(chunk)}/{len(todo)} {time.time() - start:.0f}s', flush=True)
print('done', flush=True)
