#!/bin/bash

# Test runner script for YouTube Transcript AI
# This script runs the full test suite with coverage reporting

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}YouTube Transcript AI - Test Suite${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check if pytest is installed
if ! command -v pytest &> /dev/null; then
    echo -e "${RED}Error: pytest not found${NC}"
    echo "Please install test dependencies:"
    echo "  pip install -r requirements-test.txt"
    exit 1
fi

# Parse arguments
RUN_MODE="all"
VERBOSE=""
OPEN_REPORT=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --unit)
            RUN_MODE="unit"
            shift
            ;;
        --integration)
            RUN_MODE="integration"
            shift
            ;;
        --fast)
            RUN_MODE="fast"
            shift
            ;;
        -v|--verbose)
            VERBOSE="-v"
            shift
            ;;
        --open)
            OPEN_REPORT=true
            shift
            ;;
        --help)
            echo "Usage: ./run_tests.sh [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --unit          Run unit tests only"
            echo "  --integration   Run integration tests only"
            echo "  --fast          Run fast tests only (skip slow tests)"
            echo "  -v, --verbose   Verbose output"
            echo "  --open          Open coverage report in browser"
            echo "  --help          Show this help message"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            echo "Run './run_tests.sh --help' for usage"
            exit 1
            ;;
    esac
done

# Run tests based on mode
echo -e "${YELLOW}Running tests...${NC}"
echo ""

case $RUN_MODE in
    unit)
        echo "Mode: Unit tests only"
        pytest $VERBOSE -m "not integration" \
            --cov=app --cov=config \
            --cov-report=term-missing \
            --cov-report=html \
            --cov-branch
        ;;
    integration)
        echo "Mode: Integration tests only"
        pytest $VERBOSE -m integration \
            --cov=app --cov=config \
            --cov-report=term-missing \
            --cov-report=html \
            --cov-branch
        ;;
    fast)
        echo "Mode: Fast tests only (no slow tests)"
        pytest $VERBOSE -m "not slow" \
            --cov=app --cov=config \
            --cov-report=term-missing \
            --cov-report=html \
            --cov-branch
        ;;
    all)
        echo "Mode: All tests"
        pytest $VERBOSE \
            --cov=app --cov=config \
            --cov-report=term-missing \
            --cov-report=html \
            --cov-branch
        ;;
esac

TEST_EXIT_CODE=$?

echo ""
echo -e "${BLUE}========================================${NC}"

if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed!${NC}"
else
    echo -e "${RED}✗ Some tests failed${NC}"
fi

echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "${YELLOW}Coverage report generated:${NC}"
echo "  HTML: htmlcov/index.html"

if [ "$OPEN_REPORT" = true ]; then
    echo ""
    echo -e "${YELLOW}Opening coverage report...${NC}"
    if command -v open &> /dev/null; then
        open htmlcov/index.html
    elif command -v xdg-open &> /dev/null; then
        xdg-open htmlcov/index.html
    else
        echo -e "${RED}Could not open browser automatically${NC}"
        echo "Please open htmlcov/index.html manually"
    fi
fi

exit $TEST_EXIT_CODE
