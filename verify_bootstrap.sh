#!/bin/bash
# verify_bootstrap.sh — Gate 7 verification checklist
# 
# Purpose: Verify all bootstrap work (Gates 1-6) is complete and functional.
# Run this before tagging bootstrap-done.
#
# Usage: bash verify_bootstrap.sh
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"

echo "=================================================="
echo "Gate 7: Bootstrap Verification"
echo "=================================================="
echo ""

# Activate venv if available
if [ -f "$PROJECT_ROOT/backend/.venv/bin/activate" ]; then
    source "$PROJECT_ROOT/backend/.venv/bin/activate"
    echo "✓ Virtual environment activated"
    echo ""
fi

# Check 1: Database models
echo "[1/6] Checking SQLAlchemy models..."
cd "$PROJECT_ROOT/backend"
if python -c "from app.db.models import Base, Meeting, Chunk, DashboardBlock, ChatSession, ChatMessage; print('✓ All models imported successfully')" 2>/dev/null; then
    echo "✓ Database models OK"
else
    echo "✗ Database models FAILED"
    exit 1
fi

# Check 2: API schemas
echo "[2/6] Checking Pydantic schemas..."
if python -c "from app.tools.schemas import Block, Citation, ChartPayload, TablePayload, MetricPayload, TimelinePayload, HierarchyPayload, TextPayload; print('✓ All schemas imported successfully')" 2>/dev/null; then
    echo "✓ Pydantic schemas OK"
else
    echo "✗ Pydantic schemas FAILED"
    exit 1
fi

# Check 3: FastAPI routes
echo "[3/6] Checking FastAPI routes..."
if python -c "from app.api.routes_meetings import router as meetings_router; from app.api.routes_chat import router as chat_router; print('✓ Routes imported successfully')" 2>/dev/null; then
    echo "✓ FastAPI routes OK"
else
    echo "✗ FastAPI routes FAILED"
    exit 1
fi

# Check 4: App factory
echo "[4/6] Checking FastAPI app factory..."
if python -c "from app.main import app; print('✓ App created successfully'); print(f'  Routes: {len(app.routes)}')" 2>/dev/null; then
    echo "✓ FastAPI app OK"
else
    echo "✗ FastAPI app FAILED"
    exit 1
fi

# Check 5: pytest fixtures
echo "[5/6] Checking pytest fixtures..."
cd "$PROJECT_ROOT"
if python -c "import sys; sys.path.insert(0, 'backend'); from tests.conftest import sample_transcript_txt, sample_transcript_md, sample_transcript_xml, sample_transcript_json, fake_llm_client, db_session; print('✓ All fixtures imported')" 2>/dev/null; then
    echo "✓ pytest fixtures OK"
else
    echo "✗ pytest fixtures FAILED"
    exit 1
fi

# Check 6: Sample transcripts
echo "[6/6] Checking sample transcripts..."
SAMPLES_DIR="$PROJECT_ROOT/data/samples"
expected_files=("q3_kickoff.txt" "q3_roadmap.md" "product_strategy.xml" "daily_standup.json")
all_present=true
for file in "${expected_files[@]}"; do
    if [ ! -f "$SAMPLES_DIR/$file" ]; then
        echo "✗ Missing sample: $file"
        all_present=false
    fi
done
if [ "$all_present" = true ]; then
    echo "✓ Sample transcripts OK"
else
    echo "✗ Sample transcripts FAILED"
    exit 1
fi

echo ""
echo "=================================================="
echo "✓ All checks passed! Bootstrap is ready."
echo "=================================================="
echo ""
echo "Next steps:"
echo "1. Review and commit all changes:"
echo "   git add -A && git commit -m 'bootstrap: gates 1-7 complete'"
echo ""
echo "2. Tag bootstrap-done:"
echo "   git tag bootstrap-done && git push origin bootstrap-done"
echo ""
echo "3. Create branch off main for your work:"
echo "   git checkout -b keystone"
echo ""
echo "4. Post team announcement (see BOOTSTRAP_ANNOUNCEMENT.md)"
echo ""
