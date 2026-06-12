#!/usr/bin/env python3
"""
Weekly SLO Compliance Digest — Slack Integration

Generates a weekly error budget report and posts it to Slack.
Designed to run as a cron job or GitHub Action workflow.

Usage:
    python scripts/slack-digest.py \
        --grafana-url https://grafana.example.com \
        --grafana-token $GRAFANA_API_TOKEN \
        --slack-webhook $SLACK_WEBHOOK_URL \
        --dashboard-uid slo-compliance

Requirements:
    pip install requests
"""

import argparse
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Any

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("slack-digest")


class SLODigest:
    """Fetches SLO data from Grafana and posts a Slack digest."""

    def __init__(
        self,
        grafana_url: str,
        grafana_token: str,
        slack_webhook: str,
        dashboard_uid: str,
    ):
        self.grafana_url = grafana_url.rstrip("/")
        self.grafana_headers = {
            "Authorization": f"Bearer {grafana_token}",
            "Content-Type": "application/json",
        }
        self.slack_webhook = slack_webhook
        self.dashboard_uid = dashboard_uid

    def fetch_annotations(self, query: str, hours: int = 168) -> list[dict]:
        """Fetch Grafana annotations for the given time window."""
        now = datetime.now(timezone.utc)
        params = {
            "from": int((now - timedelta(hours=hours)).timestamp() * 1000),
            "to": int(now.timestamp() * 1000),
            "query": query,
            "type": "alert",
        }
        resp = requests.get(
            f"{self.grafana_url}/api/annotations",
            headers=self.grafana_headers,
            params=params,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()

    def fetch_dashboard(self) -> dict[str, Any]:
        """Fetch dashboard JSON to extract panel data."""
        resp = requests.get(
            f"{self.grafana_url}/api/dashboards/uid/{self.dashboard_uid}",
            headers=self.grafana_headers,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()

    def query_prometheus(
        self, promql: str, hours: int = 168
    ) -> list[dict[str, Any]]:
        """Query Grafana's Prometheus datasource for SLO metrics."""
        now = datetime.now(timezone.utc)
        params = {
            "query": promql,
            "time": int(now.timestamp()),
            "range": f"{hours}h",
        }
        resp = requests.get(
            f"{self.grafana_url}/api/ds/query",
            headers=self.grafana_headers,
            params=params,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json().get("results", [])

    def build_slo_summary(self) -> list[dict[str, Any]]:
        """Query recording rules for each SLO and build summary."""
        slo_queries = {
            "Nginx 99.9%": {
                "budget": 'slo:nginx_request_success_rate:error_budget_remaining_ratio * 100',
                "compliance": 'avg_over_time(sli:nginx_request_success_rate:ratio_rate5m[1w]) * 100',
                "burn_rate": 'avg(slo:nginx_request_success_rate:burn_rate_1h)',
            },
            "Node.js API 99.95%": {
                "budget": 'slo:nodejs_request_success_rate:error_budget_remaining_ratio * 100',
                "compliance": 'avg_over_time(sli:nodejs_request_success_rate:ratio_rate5m[1w]) * 100',
                "burn_rate": 'avg(slo:nodejs_request_success_rate:burn_rate_1h)',
            },
            "Postgres 99.99%": {
                "budget": 'slo:postgres_availability:error_budget_remaining_ratio * 100',
                "compliance": 'avg_over_time(sli:postgres_availability:ratio_rate5m[1w]) * 100',
                "burn_rate": None,
            },
        }

        summary = []
        for name, queries in slo_queries.items():
            row = {"name": name, "budget": "N/A", "compliance": "N/A", "burn_rate": "N/A"}

            try:
                result = self.query_prometheus(queries["budget"])
                if result:
                    row["budget"] = f"{float(result[0].get('value', [0])[1]):.2f}%"
            except Exception as e:
                logger.warning("Failed to query budget for %s: %s", name, e)

            try:
                result = self.query_prometheus(queries["compliance"])
                if result:
                    row["compliance"] = f"{float(result[0].get('value', [0])[1]):.4f}%"
            except Exception as e:
                logger.warning("Failed to query compliance for %s: %s", name, e)

            if queries["burn_rate"]:
                try:
                    result = self.query_prometheus(queries["burn_rate"])
                    if result:
                        burn = float(result[0].get("value", [0])[1])
                        emoji = "🟢" if burn < 2 else "🟡" if burn < 6 else "🔴"
                        row["burn_rate"] = f"{emoji} {burn:.2f}x"
                except Exception as e:
                    logger.warning("Failed to query burn rate for %s: %s", name, e)

            summary.append(row)
        return summary

    def count_alerts(
        self, hours: int = 168
    ) -> dict[str, int]:
        """Count firing alerts by severity over the time window."""
        annotations = self.fetch_annotations("ErrorBudget", hours=hours)
        counts: dict[str, int] = {"critical": 0, "warning": 0, "info": 0}
        for ann in annotations:
            severity = ann.get("tags", {}).get("severity", "info")
            counts[severity] = counts.get(severity, 0) + 1
        return counts

    def build_slack_message(self) -> dict[str, Any]:
        """Construct the Slack message payload."""
        summary = self.build_slo_summary()
        alerts = self.count_alerts()
        week_end = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        week_start = (datetime.now(timezone.utc) - timedelta(days=7)).strftime(
            "%Y-%m-%d"
        )

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📊 SLO Compliance Digest — {week_start} to {week_end}",
                },
            },
            {"type": "divider"},
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*Weekly Error Budget Summary*",
                },
            },
        ]

        # SLO summary table
        for slo in summary:
            status = "🟢" if float(slo["budget"].rstrip("%")) > 30 else "🟡" if float(slo["budget"].rstrip("%")) > 10 else "🔴"
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"{status} *{slo['name']}*\n"
                            f"  • Budget: {slo['budget']}\n"
                            f"  • 7d Compliance: {slo['compliance']}\n"
                            f"  • Burn Rate (1h): {slo['burn_rate']}"
                        ),
                    },
                }
            )

        blocks.append({"type": "divider"})
        blocks.append(
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"*Alert Summary (last 7d)*\n"
                        f"  🔴 Critical: {alerts.get('critical', 0)}\n"
                        f"  🟡 Warning: {alerts.get('warning', 0)}\n"
                        f"  🔵 Info: {alerts.get('info', 0)}"
                    ),
                },
            }
        )

        blocks.append(
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"<{self.grafana_url}/d/{self.dashboard_uid}|Open SLO Dashboard> | "
                        f"<{self.grafana_url}/d/slo-burn-rate|Open Burn Rate Dashboard>"
                    ),
                },
            }
        )

        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"🤖 Auto-generated by SLO Reliability Framework | {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
                    }
                ],
            }
        )

        return {
            "text": f"SLO Compliance Digest — {week_start} to {week_end}",
            "blocks": blocks,
            "unfurl_links": False,
        }

    def post_to_slack(self) -> bool:
        """Post the digest to Slack."""
        message = self.build_slack_message()
        resp = requests.post(
            self.slack_webhook,
            json=message,
            timeout=30,
        )
        try:
            resp.raise_for_status()
            logger.info("Slack digest posted successfully")
            return True
        except requests.RequestException as e:
            logger.error("Failed to post to Slack: %s", e)
            return False

    def generate_report_markdown(self) -> str:
        """Generate a markdown report for GitHub Actions artifact."""
        summary = self.build_slo_summary()
        alerts = self.count_alerts()
        week_end = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        lines = [
            f"# SLO Compliance Report — {week_end}",
            "",
            "## Error Budget Summary",
            "| Service | SLO | Budget Remaining | 7d Compliance | Burn Rate |",
            "|---------|-----|------------------|---------------|-----------|",
        ]
        for slo in summary:
            lines.append(
                f"| {slo['name']} | - | {slo['budget']} | {slo['compliance']} | {slo['burn_rate']} |"
            )

        lines.extend(
            [
                "",
                "## Alert Summary",
                f"- Critical: {alerts.get('critical', 0)}",
                f"- Warning: {alerts.get('warning', 0)}",
                f"- Info: {alerts.get('info', 0)}",
                "",
                "---",
                f"Generated by SLO Reliability Framework | {datetime.now(timezone.utc).isoformat()}",
            ]
        )
        return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Weekly SLO Compliance Slack Digest"
    )
    parser.add_argument(
        "--grafana-url",
        default=os.getenv("GRAFANA_URL", "http://localhost:3000"),
        help="Grafana instance URL",
    )
    parser.add_argument(
        "--grafana-token",
        default=os.getenv("GRAFANA_API_TOKEN", ""),
        help="Grafana API token",
    )
    parser.add_argument(
        "--slack-webhook",
        default=os.getenv("SLACK_WEBHOOK_URL", ""),
        help="Slack webhook URL",
    )
    parser.add_argument(
        "--dashboard-uid",
        default="slo-compliance",
        help="Grafana dashboard UID for SLO compliance",
    )
    parser.add_argument(
        "--output-markdown",
        default=None,
        help="Write markdown report to file (for GitHub artifacts)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print Slack message without posting",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not args.grafana_token:
        logger.error("GRAFANA_API_TOKEN is required")
        return 1

    digest = SLODigest(
        grafana_url=args.grafana_url,
        grafana_token=args.grafana_token,
        slack_webhook=args.slack_webhook,
        dashboard_uid=args.dashboard_uid,
    )

    if args.dry_run:
        message = digest.build_slack_message()
        print(json.dumps(message, indent=2))
        return 0

    if args.slack_webhook:
        if not digest.post_to_slack():
            logger.error("Failed to post Slack digest")
            return 1
    else:
        logger.info("No Slack webhook configured; skipping Slack post")

    if args.output_markdown:
        report = digest.generate_report_markdown()
        with open(args.output_markdown, "w") as f:
            f.write(report)
        logger.info("Report written to %s", args.output_markdown)

    return 0


if __name__ == "__main__":
    sys.exit(main())
