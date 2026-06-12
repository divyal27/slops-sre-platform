# Architecture: SLO Reliability Framework

## Data Flow

```
App (instrumented)
  │
  ▼
Prometheus (scrape /metrics every 15s)
  │
  ├──► Recording Rules (compute SLI ratios, error budget, burn rate)
  │
  ├──► Alertmanager (multi-window multi-burn-rate alerts)
  │     ├── PagerDuty (critical severity)
  │     └── Slack (#sre-alerts, #sre-reliability)
  │
  ├──► Grafana Dashboards
  │     ├── Error Budget (remaining %, burn rate, alert history)
  │     ├── Burn Rate (multi-window, heatmap)
  │     └── SLO Compliance (heatmap, weekly trends, p99 latency)
  │
  └──► Grafana Reporting API → Weekly Slack digest
```

## Component Architecture

```
┌─────────────────────────────────────────────────────┐
│                    AWS EKS Cluster                   │
│                                                      │
│  ┌──────────┐    ┌──────────────┐    ┌────────────┐ │
│  │  Nginx    │───▶│  Node.js     │───▶│  Postgres  │ │
│  │ (3 pods)  │    │  API (3 pods)│    │  (1 pod)   │ │
│  └────┬─────┘    └──────┬───────┘    └─────┬──────┘ │
│       │                 │                  │         │
│       ▼                 ▼                  ▼         │
│  ┌──────────────────────────────────────────────┐   │
│  │           Prometheus Operator                 │   │
│  │  ┌─────────┐  ┌──────────┐  ┌─────────────┐  │   │
│  │  │Service  │  │Recording │  │ Alerting     │  │   │
│  │  │Monitors │  │ Rules    │  │ Rules        │  │   │
│  │  └─────────┘  └──────────┘  └─────────────┘  │   │
│  └──────────────────────────────────────────────┘   │
│                         │                           │
│                         ▼                           │
│  ┌──────────────────────────────────────────────┐   │
│  │              Alertmanager                     │   │
│  │  ┌──────────┐  ┌──────────┐  ┌────────────┐  │   │
│  │  │PagerDuty │  │  Slack   │  │Inhibition  │  │   │
│  │  │(critical)│  │  (all)   │  │ Rules      │  │   │
│  │  └──────────┘  └──────────┘  └────────────┘  │   │
│  └──────────────────────────────────────────────┘   │
│                         │                           │
│                         ▼                           │
│  ┌──────────────────────────────────────────────┐   │
│  │  Grafana                                      │   │
│  │  ┌──────────┐  ┌──────────┐  ┌────────────┐  │   │
│  │  │Error     │  │Burn Rate│  │Compliance  │  │   │
│  │  │Budget    │  │         │  │Heatmap     │  │   │
│  │  └──────────┘  └──────────┘  └────────────┘  │   │
│  └──────────────────────────────────────────────┘   │
│                                                      │
│  ┌──────────────────────────────────────────────┐   │
│  │           Chaos Mesh (sre-chaos ns)           │   │
│  │  ┌──────────┐  ┌──────────┐  ┌────────────┐  │   │
│  │  │Pod       │  │Network  │  │Stress/IO   │  │   │
│  │  │Failure   │  │Partition│  │Chaos       │  │   │
│  │  └──────────┘  └──────────┘  └────────────┘  │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

## SLO Definitions (OpenSLO)

| Service | SLI | SLO Target | Error Budget |
|---------|-----|-----------|-------------|
| Nginx | Request Success Rate | 99.9% | ~43m / 30d |
| Nginx | p99 Latency | < 500ms | — |
| Node.js | Request Success Rate | 99.95% | ~21m / 30d |
| Node.js | p99 Latency | < 200ms | — |
| Node.js | Error Rate | < 0.1% | — |
| Postgres | Availability | 99.99% | ~4m / 30d |
| Postgres | Query Latency | < 100ms | — |

## Multi-Window Multi-Burn-Rate Alerting

| Burn Rate | Window | Severity | Channel | Use Case |
|-----------|--------|----------|---------|----------|
| > 14.4x | 1h | Critical | PagerDuty | Rapid degradation (e.g., deployment rollback needed) |
| > 6x | 6h | Critical | PagerDuty | Sustained failure (e.g., partial outage) |
| > 2x | 6h | Warning | Slack | Degraded performance (e.g., increased latency) |
| > 1.25x | 3d | Info | Slack | Gradual trend (e.g., capacity pressure) |

## Error Budget Policy States

```
Healthy (> 50%) ──► Watch (30-50%) ──► Caution (10-30%) ──► Freeze (< 10%) ──► Exhausted (0%)
   Deploy anytime      Monitor           SRE review          No deploys          MTD review
```

## Instrumentation

- **Nginx**: `nginx_http_requests_total` (status), `nginx_http_request_duration_seconds_bucket` (latency)
- **Node.js**: `http_requests_total` (status), `http_request_duration_seconds_bucket` (latency)
- **Postgres**: `pg_stat_database_tup_fetched/inserted/updated/deleted`, `pg_stat_database_conflicts`

## Slack Digest Workflow

1. GitHub Action triggers weekly (Monday 09:00 UTC)
2. Python script queries Grafana API for SLO metrics
3. Builds Slack message blocks with budget, compliance, burn rate
4. Posts to `#sre-reliability` channel
5. Markdown report uploaded as GitHub Actions artifact
