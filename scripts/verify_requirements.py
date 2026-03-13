#!/usr/bin/env python3
"""
Verification script: runs all tests and reports status.
Use this to verify all requirements are met.
"""
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent


def main():
    print("=" * 60)
    print("AI Agent Backend Benchmark - Requirement Verification")
    print("=" * 60)
    print()

    # 1. Environment check
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")
    has_openai = bool(os.getenv("OPENAI_API_KEY"))
    print(f"OPENAI_API_KEY: {'OK Set' if has_openai else 'MISSING (add to .env)'}")
    chroma_exists = (PROJECT_ROOT / "chroma_data").exists()
    print(f"ChromaDB initialized: {'OK Yes' if chroma_exists else 'NO (run python -m setup.init_all)'}")
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=os.getenv("POSTGRES_DB", "lending_benchmark"),
            user=os.getenv("POSTGRES_USER", "benchmark"),
            password=os.getenv("POSTGRES_PASSWORD", "benchmark123")
        )
        conn.close()
        print("PostgreSQL: OK Reachable")
        pg_ok = True
    except Exception as e:
        print(f"PostgreSQL: FAIL - {e} (run docker-compose up -d)")
        pg_ok = False
    print()

    # 2. Run pytest
    print("Running pytest...")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=no", "-q"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True
    )
    out = result.stdout + result.stderr
    passed = out.count(" PASSED")
    skipped = out.count(" SKIPPED")
    failed = out.count(" FAILED")
    errors = out.count(" ERROR")
    print(out)
    print()
    print("Summary:")
    print(f"  Passed:  {passed}")
    print(f"  Skipped: {skipped}")
    print(f"  Failed:  {failed}")
    print(f"  Errors:  {errors}")
    print()

    if failed > 0 or errors > 0:
        print("FAIL: Some tests failed. Fix the issues above.")
        return 1
    if not has_openai or not chroma_exists or not pg_ok:
        print("NOTE: Some tests were skipped. For full verification:")
        print("  1. Add OPENAI_API_KEY to .env")
        print("  2. Run: docker-compose up -d")
        print("  3. Run: python -m setup.init_all")
        print("  4. Re-run: python scripts/verify_requirements.py")
        return 0
    print("OK: All requirements verified successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
