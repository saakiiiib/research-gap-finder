#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Usage: $0 <topic-slug> <search-query> [extra rgf scan flags...]"
  echo "Example: $0 rag-hallucinations \"retrieval augmented generation hallucination\" --year-from 2022 --download-pdfs 5"
  exit 1
fi

TOPIC="$1"
QUERY="$2"
shift 2

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

PYTHONPATH="${REPO_ROOT}/src" python3 -m research_gap_finder --workspace "${REPO_ROOT}" scan "${TOPIC}" --query "${QUERY}" "$@"
