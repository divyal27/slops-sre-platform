#!/usr/bin/env bash
# =============================================================================
# generate-slo-report.sh
# Generates SLO compliance reports and posts to Slack via Grafana API.
# Part of the SLO Reliability Framework.
#
# Usage:
#   ./scripts/generate-slo-report.sh [options]
#
# Options:
#   --dry-run       Print the Slack message JSON without posting
#   --output FILE   Write markdown report to FILE
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Defaults
GRAFANA_URL="${GRAFANA_URL:-http://localhost:3000}"
GRAFANA_API_TOKEN="${GRAFANA_API_TOKEN:-}"
SLACK_WEBHOOK_URL="${SLACK_WEBHOOK_URL:-}"
DASHBOARD_UID="${DASHBOARD_UID:-slo-compliance}"
DRY_RUN=false
OUTPUT_FILE=""

# Parse arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --dry-run) DRY_RUN=true; shift ;;
        --output) OUTPUT_FILE="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

if [[ -z "$GRAFANA_API_TOKEN" ]]; then
    echo "ERROR: GRAFANA_API_TOKEN is required"
    exit 1
fi

# Run the Python digest script
python3 "$SCRIPT_DIR/slack-digest.py" \
    --grafana-url "$GRAFANA_URL" \
    --grafana-token "$GRAFANA_API_TOKEN" \
    --slack-webhook "$SLACK_WEBHOOK_URL" \
    --dashboard-uid "$DASHBOARD_UID" \
    ${DRY_RUN:+--dry-run} \
    ${OUTPUT_FILE:+--output-markdown "$OUTPUT_FILE"}

echo "SLO report generation complete."
