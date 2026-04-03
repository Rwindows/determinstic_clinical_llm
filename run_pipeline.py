"""
Main entry point: Run the full pipeline (Blocks 1-6).

Usage:
    python run_pipeline.py                  # full pipeline (inference + validation)
    python run_pipeline.py --validate-only  # skip inference, validate existing test cases
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import config


def run_inference():
    from blocks_1_to_5.llm_inference import run_inference_pipeline

    fhir_files = sorted(config.FHIR_DIR.glob("*.json"))
    print(f"\n{'='*60}")
    print(f"BLOCKS 1-5: INFERENCE PIPELINE")
    print(f"Found {len(fhir_files)} FHIR bundles — 1 per patient")
    print(f"Model: {config.LLM_MODEL}  |  Max cases: {config.MAX_TEST_CASES}")
    print(f"{'='*60}\n")

    paths = run_inference_pipeline(
        fhir_paths=[str(p) for p in fhir_files],
        output_dir=str(config.TEST_CASES_DIR),
    )
    print(f"\nGenerated {len(paths)} test cases in {config.TEST_CASES_DIR}/")
    return paths


def run_validation():
    from validation.validator import validate_all

    print(f"\n{'='*60}")
    print(f"BLOCK 6: DETERMINISTIC VALIDATION")
    print(f"{'='*60}\n")

    reports = validate_all(str(config.TEST_CASES_DIR), str(config.REPORTS_DIR))
    return reports


def main():
    parser = argparse.ArgumentParser(description="Deterministic Clinical LLM Validation Pipeline")
    parser.add_argument("--validate-only", action="store_true",
                        help="Skip inference, only run validation on existing test cases")
    args = parser.parse_args()

    if not args.validate_only:
        run_inference()

    run_validation()
    print(f"\nDone. Reports in {config.REPORTS_DIR}/")


if __name__ == "__main__":
    main()
