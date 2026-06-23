"""
SoilPeptide AI — FastAPI backend
Exposes /predict endpoint: runs ESM-2 inference + XAI attention extraction
+ optional InterPro biological lookup.
"""
from __future__ import annotations

import os
import asyncio
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator

# ── Config ──
MODEL_PATH = os.environ.get(
    "SOILPEPTIDE_MODEL_PATH",
    str(Path(__file__).parent.parent / "results" / "model"),
)
CACHE_DIR  = Path(__file__).parent.parent / ".cache" / "huggingface"
MAX_LENGTH = 128


# ── App state ──
class _State:
    model     = None
    tokenizer = None
    ready     = False


state = _State()


# ── Lifespan: load model once on startup ──
@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"[SoilPeptide AI] Loading model from: {MODEL_PATH}")
    try:
        from src.models.esm_wrapper import load_classification_model, load_tokenizer
        state.tokenizer = load_tokenizer(
            model_name_or_path=MODEL_PATH,
            cache_dir=CACHE_DIR,
            local_files_only=Path(MODEL_PATH).exists(),
        )
        state.model = load_classification_model(
            model_name_or_path=MODEL_PATH,
            cache_dir=CACHE_DIR,
            local_files_only=Path(MODEL_PATH).exists(),
            num_labels=2,
            device="cpu",
            attn_implementation="eager",
        )
        state.model.eval()
        state.ready = True
        print("[SoilPeptide AI] Model loaded. API ready.")
    except Exception as e:
        print(f"[SoilPeptide AI] WARNING: Model failed to load — {e}")
        print("[SoilPeptide AI] Endpoints will return 503 until model is available.")
    yield
    print("[SoilPeptide AI] Shutting down.")


app = FastAPI(
    title="SoilPeptide AI",
    description="Explainable AI for soil carbon classification via protein language models.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ── Schemas ──
class PredictRequest(BaseModel):
    sequence: str

    @field_validator("sequence")
    @classmethod
    def validate_sequence(cls, v: str) -> str:
        clean = v.strip().upper()
        if len(clean) < 10:
            raise ValueError("Sequence must be at least 10 amino acids long.")
        if len(clean) > 1024:
            raise ValueError("Sequence must be at most 1024 amino acids long.")
        valid_aa = set("ACDEFGHIKLMNPQRSTVWYBXZJUO")
        invalid  = set(clean) - valid_aa
        if invalid:
            raise ValueError(f"Invalid characters in sequence: {', '.join(sorted(invalid))}")
        return clean


class BiologicalContext(BaseModel):
    family_name:      str
    accession:        str
    biological_role:  str
    carbon_connection: str
    interpro_url:     str


class PredictResponse(BaseModel):
    sequence:           str
    label:              int           # 0=low SOC, 1=high SOC
    probability_high_soc: float
    probability_low_soc:  float
    attention_scores:   list[float]
    peak_motif:         str
    peak_start:         int
    biological_context: Optional[BiologicalContext]


# ── Endpoints ──
@app.get("/health")
def health():
    return {"status": "ok", "model_ready": state.ready, "model_path": MODEL_PATH}


@app.post("/predict", response_model=PredictResponse)
async def predict(req: PredictRequest):
    if not state.ready:
        raise HTTPException(
            status_code=503,
            detail="Model is not loaded. Check server logs for details.",
        )

    full_sequence = req.sequence
    sequence = full_sequence[:MAX_LENGTH]

    # ── 1. XAI: attention scores + peak motif ──
    try:
        from api.xai import extract_attention_scores
        xai_result = extract_attention_scores(
            model=state.model,
            tokenizer=state.tokenizer,
            sequence=sequence,
            max_length=MAX_LENGTH,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"XAI extraction failed: {e}")

    # ── 2. Classification probabilities ──
    try:
        import torch
        encoded = state.tokenizer(
            sequence,
            return_tensors="pt",
            truncation=True,
            max_length=MAX_LENGTH,
            padding=False,
        )
        with torch.no_grad():
            outputs = state.model(**encoded)
            probs   = torch.nn.functional.softmax(outputs.logits, dim=-1)[0]
        prob_low  = float(probs[0].item())
        prob_high = float(probs[1].item())
        label     = 1 if prob_high >= prob_low else 0
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inference failed: {e}")

    # ── 3. InterPro biological lookup (non-blocking) ──
    bio_ctx = None
    try:
        from api.interpro_client import IPRSCAN_JOB_TIMEOUT_SECONDS, lookup_sequence
        raw = await asyncio.wait_for(
            lookup_sequence(full_sequence),
            timeout=IPRSCAN_JOB_TIMEOUT_SECONDS + 10.0,
        )
        if raw:
            bio_ctx = BiologicalContext(**raw)
    except Exception:
        bio_ctx = None   # Graceful degradation — frontend handles None

    return PredictResponse(
        sequence=sequence,
        label=label,
        probability_high_soc=prob_high,
        probability_low_soc=prob_low,
        attention_scores=xai_result["scores"],
        peak_motif=xai_result["peak_motif"],
        peak_start=xai_result["peak_start"],
        biological_context=bio_ctx,
    )
