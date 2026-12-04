"""
Memisahkan vokal dari musik (MDX-Net, onnxruntime) -> output/vocals.wav
Dipakai untuk menganalisis kapan tiap suku kata dinyanyikan (lihat README).
Butuh: pip install onnxruntime librosa soundfile numpy
Model (66MB) diunduh otomatis ke models/ saat pertama dijalankan.
"""
import os, urllib.request
import numpy as np, librosa, soundfile as sf, onnxruntime as ort, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
MODEL = os.path.join(ROOT, "models", "voc.onnx")
if not os.path.exists(MODEL):
    os.makedirs(os.path.dirname(MODEL), exist_ok=True)
    urllib.request.urlretrieve("https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/UVR-MDX-NET-Voc_FT.onnx", MODEL)
N_FFT, HOP, DIM_F, DIM_T = 7680, 1024, 3072, 256
CH = HOP * (DIM_T - 1)
y, sr = librosa.load(os.path.join(ROOT, 'audio', 'Ryuu_Lbra_mp3.mp3'), sr=44100, mono=False)
print(y.shape, sr)
sess = ort.InferenceSession(MODEL, providers=['CPUExecutionProvider'])
print([ (i.name,i.shape) for i in sess.get_inputs()], [(o.name,o.shape) for o in sess.get_outputs()])
L = y.shape[1]
step = CH // 2
pad = CH
ypad = np.pad(y, ((0,0),(pad, pad + CH)))
out = np.zeros_like(ypad); wsum = np.zeros(ypad.shape[1])
win = np.hanning(CH + 2)[1:-1]
t0 = time.time()
starts = list(range(0, L + pad, step))
for k, s in enumerate(starts):
    seg = ypad[:, s:s + CH]
    if seg.shape[1] < CH: seg = np.pad(seg, ((0,0),(0, CH - seg.shape[1])))
    spec = np.stack([librosa.stft(seg[c], n_fft=N_FFT, hop_length=HOP, center=True) for c in range(2)])  # 2,3841,256
    x = np.stack([spec.real, spec.imag], 1).reshape(4, spec.shape[1], spec.shape[2])[:, :DIM_F]
    r = sess.run(None, {sess.get_inputs()[0].name: x[None].astype(np.float32)})[0][0]  # 4,3072,256
    full = np.zeros((4, spec.shape[1], spec.shape[2]), dtype=np.float32); full[:, :DIM_F] = r
    comp = full.reshape(2, 2, spec.shape[1], spec.shape[2])
    cs = comp[:, 0] + 1j * comp[:, 1]
    wav = np.stack([librosa.istft(cs[c], hop_length=HOP, n_fft=N_FFT, center=True, length=CH) for c in range(2)])
    e = min(s + CH, ypad.shape[1])
    out[:, s:e] += wav[:, :e - s] * win[:e - s]
    wsum[s:e] += win[:e - s]
    print(k + 1, len(starts), round(time.time() - t0, 1), flush=True)
voc = (out / np.maximum(wsum, 1e-6))[:, pad:pad + L] * 1.021
sf.write(os.path.join(ROOT, 'output', 'vocals.wav'), voc.T, 44100)
print('done', voc.shape, np.sqrt((voc**2).mean()))
