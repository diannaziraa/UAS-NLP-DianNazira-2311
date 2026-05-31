import os
import json
import pandas as pd
import matplotlib.pyplot as plt

from jiwer import wer, cer

# =====================================================
# CONFIG
# =====================================================

RESULTS_DIR = "results"

CSV_PATH = os.path.join(
    RESULTS_DIR,
    "experiment_results.csv"
)

JSON_PATH = os.path.join(
    RESULTS_DIR,
    "evaluation.json"
)

CHART_DIR = os.path.join(
    RESULTS_DIR,
    "charts"
)

CHART_PATH = os.path.join(
    CHART_DIR,
    "evaluation.png"
)

# =====================================================
# CREATE DIRECTORY
# =====================================================

os.makedirs(
    CHART_DIR,
    exist_ok=True
)

# =====================================================
# CHECK FILE
# =====================================================

if not os.path.exists(CSV_PATH):

    raise FileNotFoundError(
        f"File tidak ditemukan: {CSV_PATH}"
    )

# =====================================================
# LOAD CSV
# =====================================================

df = pd.read_csv(CSV_PATH)

print("\n===================================")
print("LOAD EXPERIMENT RESULTS")
print("===================================")

print(
    f"Total data: {len(df)}"
)

# =====================================================
# FILTER SUCCESS ONLY
# =====================================================

if "status" in df.columns:

    df = df[
        df["status"] == "success"
    ]

print(
    f"Data sukses: {len(df)}"
)

# =====================================================
# VALIDASI KOLOM
# =====================================================

required_columns = [
    "normalized",
    "transcript"
]

for col in required_columns:

    if col not in df.columns:

        raise Exception(
            f"Kolom '{col}' tidak ditemukan"
        )

# =====================================================
# REMOVE EMPTY DATA
# =====================================================

df = df.dropna(
    subset=[
        "normalized",
        "transcript"
    ]
)

df["normalized"] = (
    df["normalized"]
    .astype(str)
    .str.strip()
)

df["transcript"] = (
    df["transcript"]
    .astype(str)
    .str.strip()
)

df = df[
    (df["normalized"] != "")
    &
    (df["transcript"] != "")
]

# =====================================================
# FINAL VALIDATION
# =====================================================

if len(df) == 0:

    raise Exception(
        "Tidak ada data valid untuk evaluasi"
    )

# =====================================================
# REFERENCES & HYPOTHESIS
# =====================================================

references = df["normalized"].tolist()

hypothesis = df["transcript"].tolist()

# =====================================================
# HITUNG WER & CER
# =====================================================

wer_score = wer(
    references,
    hypothesis
)

cer_score = cer(
    references,
    hypothesis
)

# =====================================================
# AVERAGE LATENCY
# =====================================================

avg_stt_latency = round(

    df["stt_latency"].mean(),

    2

) if "stt_latency" in df.columns else 0

avg_llm_latency = round(

    df["llm_latency"].mean(),

    2

) if "llm_latency" in df.columns else 0

avg_tts_latency = round(

    df["tts_latency"].mean(),

    2

) if "tts_latency" in df.columns else 0

avg_total_latency = round(

    df["total_latency"].mean(),

    2

) if "total_latency" in df.columns else 0

# =====================================================
# EVALUATION RESULT
# =====================================================

evaluation = {

    "total_files":
        int(len(df)),

    "WER":
        round(wer_score, 4),

    "CER":
        round(cer_score, 4),

    "average_stt_latency":
        avg_stt_latency,

    "average_llm_latency":
        avg_llm_latency,

    "average_tts_latency":
        avg_tts_latency,

    "average_total_latency":
        avg_total_latency
}

# =====================================================
# SAVE JSON
# =====================================================

with open(
    JSON_PATH,
    "w",
    encoding="utf-8"
) as f:

    json.dump(

        evaluation,

        f,

        indent=4,

        ensure_ascii=False
    )

# =====================================================
# PRINT RESULT
# =====================================================

print("\n===================================")
print("EVALUATION RESULT")
print("===================================")

for key, value in evaluation.items():

    print(
        f"{key}: {value}"
    )

# =====================================================
# VISUALIZATION
# =====================================================

labels = [

    "WER",
    "CER"

]

values = [

    wer_score,
    cer_score
]

plt.figure(
    figsize=(6, 5)
)

bars = plt.bar(
    labels,
    values
)

plt.title(
    "STT Evaluation Metrics"
)

plt.ylabel(
    "Score"
)

plt.ylim(
    0,
    max(values) + 0.1
)

# =====================================================
# ADD VALUE LABELS
# =====================================================

for bar in bars:

    height = bar.get_height()

    plt.text(

        bar.get_x() + bar.get_width() / 2,

        height + 0.01,

        f"{height:.3f}",

        ha="center"
    )

# =====================================================
# SAVE CHART
# =====================================================

plt.tight_layout()

plt.savefig(
    CHART_PATH
)

plt.close()

print("\n===================================")
print("FILES SAVED")
print("===================================")

print(
    f"JSON  : {JSON_PATH}"
)

print(
    f"Chart : {CHART_PATH}"
)

print(
    "\nEvaluasi selesai 🚀"
)