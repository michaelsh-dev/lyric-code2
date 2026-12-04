
import librosa
import librosa.display
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os

# =====================================
# MP3 PITCH ANALYZER
# =====================================

AUDIO_PATH = input("Masukkan lokasi file MP3: ").strip('"')

if not os.path.exists(AUDIO_PATH):
    raise FileNotFoundError("File MP3 tidak ditemukan!")

# Konfigurasi
SR = 44100
HOP_LENGTH = 256
MIN_FREQ = 65
MAX_FREQ = 1500

print("\nMemuat audio...")

# Load audio
y, sr = librosa.load(
    AUDIO_PATH,
    sr=SR,
    mono=True
)

duration = librosa.get_duration(y=y, sr=sr)

print(f"Sample Rate : {sr} Hz")
print(f"Durasi      : {duration:.2f} detik")
print("Menganalisis pitch...\n")

# =====================================
# DETEKSI PITCH MENGGUNAKAN PIPTRACK
# =====================================

pitches, magnitudes = librosa.piptrack(
    y=y,
    sr=sr,
    n_fft=4096,
    hop_length=HOP_LENGTH,
    fmin=MIN_FREQ,
    fmax=MAX_FREQ,
    threshold=0.1
)

results = []

for frame in range(pitches.shape[1]):

    frame_pitches = pitches[:, frame]
    frame_magnitudes = magnitudes[:, frame]

    # Cari komponen frekuensi paling kuat
    valid = np.where(frame_pitches > 0)[0]

    if len(valid) == 0:
        continue

    best_index = valid[
        np.argmax(frame_magnitudes[valid])
    ]

    frequency = frame_pitches[best_index]

    if frequency < MIN_FREQ or frequency > MAX_FREQ:
        continue

    # Konversi frekuensi ke nama nada
    midi_note = librosa.hz_to_midi(frequency)

    note_name = librosa.midi_to_note(
        int(round(midi_note))
    )

    # Timestamp dalam detik
    timestamp = librosa.frames_to_time(
        frame,
        sr=sr,
        hop_length=HOP_LENGTH
    )

    results.append({
        "Timestamp": round(float(timestamp), 4),
        "Frequency_Hz": round(float(frequency), 3),
        "MIDI_Note": round(float(midi_note), 2),
        "Pitch": note_name,
        "Magnitude": round(
            float(frame_magnitudes[best_index]), 4
        )
    })

# =====================================
# SIMPAN HASIL KE CSV
# =====================================

df = pd.DataFrame(results)

output_csv = "pitch_analysis.csv"
df.to_csv(output_csv, index=False)

print("=====================================")
print("HASIL ANALISIS PITCH")
print("=====================================")

print(df.head(30).to_string(index=False))

print("\nTotal frame terdeteksi:", len(df))
print("File CSV tersimpan:", output_csv)

# =====================================
# VISUALISASI PITCH
# =====================================

plt.figure(figsize=(16, 6))

plt.scatter(
    df["Timestamp"],
    df["Frequency_Hz"],
    s=3
)

plt.xlabel("Time (seconds)")
plt.ylabel("Frequency (Hz)")
plt.title("MP3 Pitch Detection")
plt.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("pitch_visualization.png", dpi=200)

plt.show()

# =====================================
# VISUALISASI SPECTROGRAM
# =====================================

plt.figure(figsize=(16, 6))

D = librosa.amplitude_to_db(
    np.abs(
        librosa.stft(
            y,
            n_fft=4096,
            hop_length=HOP_LENGTH
        )
    ),
    ref=np.max
)

librosa.display.specshow(
    D,
    sr=sr,
    hop_length=HOP_LENGTH,
    x_axis="time",
    y_axis="log"
)

plt.colorbar(format="%+2.0f dB")
plt.title("Audio Spectrogram")
plt.tight_layout()
plt.savefig("audio_spectrogram.png", dpi=200)

plt.show()

print("\nAnalisis selesai!")
