"""
Central config — loads all settings from .env
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

# OpenAI
OPENAI_API_KEY: str = os.environ["OPENAI_API_KEY"]

# UMLS API (used for condition SNOMED matching only)
UMLS_API_KEY: str = os.getenv("UMLS_API_KEY", "")

# Model
LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.1"))
LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "800"))

# Pipeline — all 55 patient bundles
MAX_TEST_CASES: int = int(os.getenv("MAX_TEST_CASES", "55"))
MIN_OBS: int = int(os.getenv("MIN_OBSERVATIONS_PER_ENCOUNTER", "5"))
MAX_OBS: int = int(os.getenv("MAX_OBSERVATIONS_PER_ENCOUNTER", "40"))
LLM_CALL_DELAY: float = float(os.getenv("LLM_CALL_DELAY_SECONDS", "0.3"))
MAX_CONCURRENCY: int = int(os.getenv("MAX_CONCURRENCY", "10"))

# Validation thresholds
LEVENSHTEIN_THRESHOLD: float = float(os.getenv("LEVENSHTEIN_THRESHOLD", "0.85"))
CONDITION_LEVENSHTEIN_THRESHOLD: float = float(os.getenv("CONDITION_LEVENSHTEIN_THRESHOLD", "0.97"))
NUMERIC_TOLERANCE: float = float(os.getenv("NUMERIC_TOLERANCE", "0.05"))

# Paths
ROOT = Path(__file__).parent
FHIR_DIR: Path = ROOT / os.getenv("FHIR_DIR", "synthetic/output/fhir")
TEST_CASES_DIR: Path = ROOT / os.getenv("TEST_CASES_DIR", "tests")
REPORTS_DIR: Path = ROOT / os.getenv("REPORTS_DIR", "results/validation_reports")

# SciSpaCy
SCISPACY_MODEL: str = os.getenv("SCISPACY_MODEL", "en_core_sci_md")
