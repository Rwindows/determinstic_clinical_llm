"""
Block 5: LLM Inference — async, semaphore-gated
Sends discharge summary prompts to the LLM concurrently (up to MAX_CONCURRENCY
patients at once) and stores each narrative alongside its ground-truth oracle.

Uses the `instructor` library to force structured output (Pydantic DischargeSummary).
This saves both the human-readable narrative AND structured claim lists into the
test case JSON, enabling Block 6 to validate directly without NER extraction.

NOTE: Structured output (narrative + JSON claims) requires more response tokens
than a plain narrative. If LLM_MAX_TOKENS is set below ~1500, complex cases with
many observations may be truncated. Recommend LLM_MAX_TOKENS >= 1500.
"""
import asyncio
import json
import sys
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import config
from blocks_1_to_5.schemas import DischargeSummary


async def _call_openai_async(
    system_prompt: str,
    user_prompt: str,
    semaphore: asyncio.Semaphore,
) -> Optional[DischargeSummary]:
    """Call OpenAI via instructor, returning a validated DischargeSummary."""
    async with semaphore:
        try:
            import instructor
            from openai import AsyncOpenAI
            aclient = instructor.from_openai(AsyncOpenAI(api_key=config.OPENAI_API_KEY))
            response = await aclient.chat.completions.create(
                model=config.LLM_MODEL,
                response_model=DischargeSummary,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=config.LLM_TEMPERATURE,
                max_tokens=config.LLM_MAX_TOKENS,
                max_retries=2,
            )
            return response
        except Exception as e:
            print(f"    OpenAI error: {e}")
            return None


def _create_test_case(
    patient_id: str,
    anchor_enc: str,
    anchor_date: str,
    observations: List[Dict[str, Any]],
    conditions: List[Dict[str, Any]],
    medications: List[Dict[str, Any]],
    summary: DischargeSummary,
    prompt: Dict[str, Any],
) -> Dict[str, Any]:
    narrative = summary.narrative
    return {
        "test_case_id": f"{patient_id[:20]}_{anchor_enc.split(':')[-1][:8]}",
        "patient_id": patient_id,
        "anchor_encounter_ref": anchor_enc,
        "anchor_date": anchor_date,
        "model": config.LLM_MODEL,
        "timestamp": datetime.now().isoformat(),
        "oracle": {
            "observations": observations,
            "conditions": conditions,
            "medications": medications,
        },
        "input": {
            "observation_count": len(observations),
            "condition_count": len(conditions),
            "medication_count": len(medications),
            "observation_table": prompt.get("observation_table", ""),
        },
        "output": {
            "narrative": narrative,
            "word_count": len(narrative.split()) if narrative else 0,
            "structured": {
                "observations": [o.model_dump() for o in summary.observations],
                "conditions":   [c.model_dump() for c in summary.conditions],
                "medications":  [m.model_dump() for m in summary.medications],
            },
        },
        "prompts": {
            "system": prompt["system"],
            "user": prompt["user"],
        },
    }


async def _process_patient(
    fhir_path: str,
    case_index: int,
    output_dir: Path,
    semaphore: asyncio.Semaphore,
) -> Optional[str]:
    """Full Blocks 1–5 pipeline for one patient. Returns saved path or None."""
    from blocks_1_to_5.encounter_scoper import select_anchor_encounter
    from blocks_1_to_5.prompt_builder import build_prompt

    patient_id = Path(fhir_path).stem
    print(f"  [{case_index}] Starting: {patient_id[:50]}")

    try:
        anchor = select_anchor_encounter(fhir_path)
        if not anchor:
            print(f"  [{case_index}] Skipping — no suitable encounter")
            return None

        obs   = anchor["observations"]
        conds = anchor["conditions"]
        meds  = anchor["medications"]
        enc   = anchor["anchor_encounter_ref"]
        date  = anchor["anchor_date"]

        prompt = build_prompt(obs, conds, meds, anchor_date=date)

        print(f"  [{case_index}] Calling {config.LLM_MODEL} ({len(obs)} obs, {len(conds)} cond, {len(meds)} meds)...")
        summary = await _call_openai_async(prompt["system"], prompt["user"], semaphore)
        if not summary:
            print(f"  [{case_index}] LLM call failed, skipping")
            return None

        print(f"  [{case_index}] Structured: {len(summary.observations)} obs, {len(summary.conditions)} cond, {len(summary.medications)} meds claimed")

        test_case = _create_test_case(
            patient_id=patient_id,
            anchor_enc=enc,
            anchor_date=date,
            observations=prompt["observations"],
            conditions=conds,
            medications=meds,
            summary=summary,
            prompt=prompt,
        )

        enc_short = enc.split(":")[-1][:8]
        out_path = output_dir / f"test_case_{case_index:02d}_{patient_id[:20]}_{enc_short}.json"
        with open(out_path, "w") as f:
            json.dump(test_case, f, indent=2)

        print(f"  [{case_index}] Saved: {out_path.name}")
        return str(out_path)

    except Exception as e:
        print(f"  [{case_index}] Error: {e}")
        import traceback
        traceback.print_exc()
        return None


async def _run_async(fhir_paths: List[str], output_dir: Path) -> List[str]:
    """Fire all patients concurrently, gated by MAX_CONCURRENCY semaphore."""
    semaphore = asyncio.Semaphore(config.MAX_CONCURRENCY)

    patient_paths = [
        p for p in fhir_paths
        if "hospital" not in Path(p).name.lower()
        and "practitioner" not in Path(p).name.lower()
    ][:config.MAX_TEST_CASES]

    tasks = [
        _process_patient(path, idx + 1, output_dir, semaphore)
        for idx, path in enumerate(patient_paths)
    ]

    results = await asyncio.gather(*tasks)
    return [r for r in results if r is not None]


def run_inference_pipeline(fhir_paths: List[str], output_dir: str) -> List[str]:
    """
    Async-backed entry point. Runs all patients concurrently (up to
    MAX_CONCURRENCY at once). Returns list of saved test case JSON paths.
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    saved = asyncio.run(_run_async(fhir_paths, out_dir))
    print(f"\nGenerated {len(saved)} test cases in {out_dir}/")
    return saved


if __name__ == "__main__":
    fhir_files = sorted(config.FHIR_DIR.glob("*.json"))
    print(f"Found {len(fhir_files)} FHIR files — running async (max {config.MAX_CONCURRENCY} concurrent)")
    run_inference_pipeline(
        fhir_paths=[str(p) for p in fhir_files],
        output_dir=str(config.TEST_CASES_DIR),
    )
