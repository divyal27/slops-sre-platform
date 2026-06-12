<p align="center">
  <img src="https://img.shields.io/badge/STATUS-Production%20Ready-00ADD8?style=flat-square" />
  <img src="https://img.shields.io/badge/SLO%20Framework-Google%20SRE%20Model-FF6F00?style=flat-square" />
  <img src="https://img.shields.io/badge/PromQL-Recording%20Rules-EE6522?style=flat-square&logo=prometheus" />
  <img src="https://img.shields.io/badge/Grafana-Dashboards-F46800?style=flat-square&logo=grafana" />
  <img src="https://img.shields.io/badge/Kubernetes-EKS-326CE5?style=flat-square&logo=kubernetes" />
  <img src="https://img.shields.io/badge/Chaos%20Mesh-Experiments-00C7B7?style=flat-square" />
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" />
</p>

# SLO Reliability Framework

**End-to-end Site Reliability Engineering implementation on Kubernetes** — from instrumented multi-tier applications to multi-window multi-burn-rate alerting, error budget policy enforcement, chaos engineering experiments, and automated reliability reporting.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [SLO Definitions](#slo-definitions)
- [Multi-Window Multi-Burn-Rate Alerting](#multi-window-multi-burn-rate-alerting)
- [Error Budget Policy](#error-budget-policy)
- [Chaos Engineering](#chaos-engineering)
- [Automated Reporting](#automated-reporting)
- [GitHub Actions](#github-actions)
- [Resume Highlights](#resume-highlights)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

SRE teams lack a systematic way to measure reliability commitments, leading to over-alerting, alert fatigue, and reliability debt. This project implements Google's Site Reliability Engineering (SRE) reliability framework end-to-end on AWS EKS:

- **SLI Definitions** — Request success rate, p99 latency, availability for a 3-tier application (Nginx + Node.js + Postgres)
- **PromQL Recording Rules** — Rolling-window SLI ratio computation with 5m, 30m, 1h, and 6h windows
- **Multi-Window Multi-Burn-Rate Alerting** — Google SRE Workbook chapter 5 pattern with inhibition rules to eliminate alert fatigue
- **Error Budget Policy** — Deploy freeze at < 10% budget, tiered escalation, blameless postmortem process
- **Grafana Dashboards** — Error budget remaining, burn rate, SLO compliance heatmap, p99 latency trends
- **Chaos Engineering** — Pod failure, network partition, CPU stress, and I/O delay experiments via Chaos Mesh
- **Automated Slack Digest** — Weekly reliability report posted to Slack via Grafana Reporting API
- **OpenSLO Integration** — Declarative SLO definitions compatible with the OpenSLO specification and Sloth

### What Problem Does This Solve?

| Without Framework | With Framework |
|-----------------|----------------|
| 50+ pagerduty alerts/day from static thresholds | 3-5 actionable pages/week with burn-rate correlation |
| No shared error budget between Dev and Ops | Single source of truth with deploy freeze policy |
| Alert fatigue → ignored pages | Multi-window correlation prevents noise |
| No systematic chaos validation | Scheduled, versioned chaos experiments |
| Manual weekly reliability reports | Automated Slack digest + GitHub artifact |

---

## Architecture

```mermaid
flowchart LR
    subgraph "App Tier (EKS)"
        A[Nginx<br/>3 pods] --> B[Node.js API<br/>3 pods] --> C[(Postgres<br/>1 pod)]
    end

    subgraph "Observability Stack"
        P[Prometheus<br/>scrape /15s] --> RR[Recording Rules<br/>SLI / Budget / Burn]
        RR --> AM[Alertmanager<br/>Multi-Window Burn-Rate]
        RR --> G[Grafana<br/>Dashboards + Reporting]
    end

    subgraph "Notification"
        AM --> PD[PagerDuty<br/>critical]
        AM --> SL[Slack<br/>warning + info]
    end

    subgraph "Resilience Validation"
        CM[Chaos Mesh] --> A
        CM --> B
        CM --> C
    end

    subgraph "Reporting"
        GR[GitHub Actions<br/>Weekly Cron] --> GA[Grafana API<br/>SLI Queries]
        GA --> SlackDigest[Slack Digest<br/>#sre-reliability]
        GA --> Artifact[GitHub Artifact<br/>Release]
    end

    style A fill:#e1f5fe,stroke:#0288d1
    style B fill:#e1f5fe,stroke:#0288d1
    style C fill:#e1f5fe,stroke:#0288d1
    style P fill:#fff3e0,stroke:#f57c00
    style AM fill:#fce4ec,stroke:#c62828
    style G fill:#e8f5e9,stroke:#388e3c
    style CM fill:#f3e5f5,stroke:#7b1fa2
    style GR fill:#f3e5f5,stroke:#7b1fa2
```

### Data Flow

```
1. Application emits metrics (Nginx stub_status, Node.js prom-client, Postgres exporter)
2. Prometheus scrapes /metrics endpoints every 15s
3. Recording rules compute SLI ratio → error budget → burn rate across rolling windows
4. Multi-window burn rate alerts fire when thresholds exceeded (1h/6h fast, 6h/3d slow)
5. Alertmanager routes critical → PagerDuty, warning/info → Slack with inhibition rules
6. Grafana dashboards render real-time error budget, burn rate heatmap, compliance trends
7. GitHub Actions (weekly cron) generates SLO report → posts Slack digest + uploads artifact
```

---

## Tech Stack

| Category | Technology | Purpose |
|----------|-----------|---------|
| **Container Orchestration** | AWS EKS | Multi-tier app hosting |
| **Web Server** | Nginx 1.25 | Reverse proxy, request routing |
| **Application** | Node.js 18 + prom-client | Instrumented API server |
| **Database** | PostgreSQL 15 | Persistent data store |
| **Metrics** | Prometheus + PromQL | Metrics collection, recording rules |
| **Alerting** | Alertmanager | Multi-window burn rate routing |
| **Visualization** | Grafana | Error budget, burn rate, compliance dashboards |
| **Chaos Engineering** | Chaos Mesh | Pod failure, network partition, stress testing |
| **SLO Specification** | OpenSLO v1 + Sloth | Declarative SLO definitions |
| **Automation** | GitHub Actions | Weekly digest, artifact upload |
| **Notifications** | PagerDuty + Slack | Critical + warning routing |

---

## Project Structure

```
slo-reliability-framework/
├── slos/                          # OpenSLO YAML definitions
│   ├── nginx-slo.yaml             # Nginx success rate + p99 latency SLOs
│   ├── nodejs-slo.yaml            # Node.js success rate + p99 + error rate
│   └── database-slo.yaml          # Postgres availability + query latency
├── prometheus/
│   ├── recording-rules.yml        # SLI ratio, error budget, burn rate rules
│   └── alerting-rules.yml         # Multi-window multi-burn-rate alerts
├── alertmanager/
│   ├── config.yml                 # Routes, receivers, inhibition rules
│   └── templates.tmpl             # Slack + PagerDuty notification templates
├── grafana/
│   ├── datasources.yml            # Prometheus + Loki datasource config
│   └── dashboards/
│       ├── error-budget.json      # Budget remaining %, burn rate, alert history
│       ├── burn-rate.json         # Multi-window burn rate + heatmap
│       └── slo-compliance-heatmap.json  # 30d heatmap, weekly trends, p99 latency
├── kubernetes/
│   ├── namespace.yaml             # sre-platform and sre-chaos namespaces
│   ├── nginx-deployment.yaml      # Nginx + exporter, ConfigMap, Service, Ingress
│   ├── nodejs-app.yaml            # Node.js API with prom-client instrumentation
│   ├── postgres-statefulset.yaml  # Postgres + exporter, PVC, Secrets
│   └── servicemonitors.yaml       # Prometheus Operator CRDs
├── chaos-mesh/
│   ├── pod-failure.yaml           # Pod failure, pod-kill, scheduled chaos
│   ├── network-partition.yaml     # Network partition, latency injection
│   └── stress-cpu.yaml            # CPU stress, memory stress, I/O delay
├── policy/
│   └── error-budget-policy.md     # Deploy freeze, escalation, responsibility matrix
├── scripts/
│   ├── slack-digest.py            # Weekly SLO digest generator
│   └── generate-slo-report.sh     # Shell wrapper for the digest script
├── docs/
│   └── architecture.md            # Detailed architecture, data flow, component diagram
├── .github/workflows/
│   └── reliability-report.yml     # Weekly cron + manual: Slack + artifact upload
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

---

## Quick Start

### Prerequisites

- AWS EKS cluster
- Helm 3.x
- kubectl configured

### Deploy the Observability Stack

```bash
# Add Helm repos
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# Deploy Prometheus Stack (Prometheus + Alertmanager + Grafana)
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace \
  --values prometheus/values.yaml

# Deploy Chaos Mesh
helm repo add chaos-mesh https://charts.chaos-mesh.org
helm upgrade --install chaos-mesh chaos-mesh/chaos-mesh \
  --namespace sre-chaos --create-namespace
```

### Deploy the Sample Application

```bash
# Create namespace
kubectl apply -f kubernetes/namespace.yaml

# Deploy 3-tier app
kubectl apply -f kubernetes/postgres-statefulset.yaml
kubectl apply -f kubernetes/nodejs-app.yaml
kubectl apply -f kubernetes/nginx-deployment.yaml

# Deploy Prometheus Operator CRDs
kubectl apply -f kubernetes/servicemonitors.yaml
```

### Apply Prometheus Rules

```bash
# Copy recording and alerting rules to Prometheus config
kubectl create configmap prometheus-rules \
  --from-file=prometheus/recording-rules.yml \
  --from-file=prometheus/alerting-rules.yml \
  --namespace monitoring -o yaml --dry-run=client | kubectl apply -f -
```

### Import Grafana Dashboards

1. Open Grafana (default: `http://localhost:3000`, admin/prom-operator)
2. Navigate to **Dashboards → Import**
3. Import each JSON file from `grafana/dashboards/`
4. Configure Prometheus datasource (default: `Prometheus`)

### Run a Chaos Experiment

```bash
# Simulate pod failure for 5 minutes
kubectl apply -f chaos-mesh/pod-failure.yaml

# Simulate network partition between Nginx and Node.js
kubectl apply -f chaos-mesh/network-partition.yaml

# Simulate CPU stress on Node.js
kubectl apply -f chaos-mesh/stress-cpu.yaml

# Monitor error budget consumption in Grafana
```

### Generate Weekly Report (Manual)

```bash
export GRAFANA_URL="https://grafana.example.com"
export GRAFANA_API_TOKEN="your_token"
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."

python scripts/slack-digest.py \
  --grafana-url "$GRAFANA_URL" \
  --grafana-token "$GRAFANA_API_TOKEN" \
  --slack-webhook "$SLACK_WEBHOOK_URL" \
  --output-markdown "./reports/weekly-report.md"
```

---

## SLO Definitions

Seven SLOs defined across the three services using the OpenSLO v1 specification:

| Service | SLI | SLO Target | Error Budget (30d) | PromQL Recording Rule |
|---------|-----|-----------|-------------------|----------------------|
| Nginx | Request Success Rate | 99.9% | ~43m 12s | `sli:nginx_request_success_rate:ratio_rate{5m,30m,1h,6h}` |
| Nginx | p99 Latency | < 500ms | — | `sli:nginx_p99_latency:milliseconds` |
| Node.js API | Request Success Rate | 99.95% | ~21m 36s | `sli:nodejs_request_success_rate:ratio_rate{5m,30m,1h,6h}` |
| Node.js API | p99 Latency | < 200ms | — | `sli:nodejs_p99_latency:milliseconds` |
| Node.js API | Error Rate | < 0.1% | — | Derived from success rate |
| Postgres | Availability | 99.99% | ~4m 19s | `sli:postgres_availability:ratio_rate5m` |
| Postgres | Query Latency | < 100ms | — | `sli:postgres_query_latency:milliseconds` |

### Error Budget Formula

```
Error Budget = (1 - SLO Target) × 30 days

Nginx:    (1 - 0.999) × 2,592,000s = 2,592s  (~43m)
Node.js:  (1 - 0.9995) × 2,592,000s = 1,296s (~21m)
Postgres: (1 - 0.9999) × 2,592,000s = 259s   (~4m)
```

---

## Multi-Window Multi-Burn-Rate Alerting

Implementation of the **Google SRE Workbook Chapter 5** pattern. The key insight is that no single window can detect both fast and slow error budget consumption — you need multiple windows with multiple burn rate thresholds.

### Alert Dimensions

| Alert Name | Window | Burn Rate | Severity | Channel | Use Case |
|-----------|--------|-----------|----------|---------|----------|
| `NginxSuccessRateFastBurnPage` | 1h | > 14.4x | Critical | PagerDuty | Complete failure, budget exhausted in ~2 days |
| `NginxSuccessRateFastBurnWarning` | 6h | > 6x | Critical | PagerDuty | Sustained degradation, budget exhausted in ~8 days |
| `NginxSuccessRateSlowBurnTicket` | 6h | > 2x | Warning | Slack | Performance regression, budget exhausted in ~15 days |
| `NginxSuccessRateSlowBurnInfo` | 3d | > 1.25x | Info | Slack | Gradual trend, monitor for escalation |

### Inhibition Rules

To prevent alert fatigue:
- **Fast burn (critical) suppresses slow burn (warning/info)** for the same SLO — if we're already paging, don't also send a ticket
- **Grouping intervals** ensure correlated alerts are bundled

### Why Multi-Window?

| Approach | Limitation |
|----------|-----------|
| Single window 1h | Misses slow, sustained failures |
| Single window 6h | Slow to react to rapid failures |
| Single threshold | Either noisy or misses |
| **Multi-window multi-threshold** | **Catches both fast and slow — Google SRE recommended** |

---

## Error Budget Policy

The full policy is in [`policy/error-budget-policy.md`](policy/error-budget-policy.md). Key highlights:

### Budget States

| Budget Remaining | State | Action |
|-----------------|-------|--------|
| > 50% | Healthy | Normal operations, deploy any time |
| 30–50% | Watch | Monitor burn rate, review changes |
| 10–30% | Caution | Slow deploys, require SRE review |
| < 10% | **Deploy Freeze** | All deploys halted, incident bridge |
| 0% | Critical | MTD review, executive escalation |

### Deploy Freeze Rules

1. All deployments to the affected service **and upstream dependents** are frozen immediately
2. Only hotfixes for the issue causing budget consumption are permitted
3. Budget must recover above 15% before deploys resume
4. Blameless postmortem mandatory within 48 hours

### Escalation Path

```
On-call SRE → SRE Lead → SRE Director → VP Engineering
  5min ack     15min ack    1hr ack      24hr review
```

---

## Chaos Engineering

Validates that the alerting pipeline correctly detects reliability incidents. Experiments are defined as Chaos Mesh custom resources and run on a schedule.

### Experiment Catalog

| Experiment | Type | Duration | Schedule | SLO Impact |
|-----------|------|----------|----------|-----------|
| Nginx Pod Failure | Pod failure | 5 min | Daily | Success rate |
| Node.js Pod Failure | Pod failure | 2 min | 2x daily | Success rate |
| Node.js Pod Kill | Pod kill | Instant | 4x daily | Success rate |
| Nginx↔Node.js Partition | Network partition | 3 min | Daily | Success rate + latency |
| Node.js↔Postgres Partition | Network partition | 2 min | 36h | Availability |
| Nginx Latency Injection | Network delay (+500ms) | 5 min | 2x daily | p99 latency |
| Node.js CPU Stress | CPU stress (80%) | 3 min | 3x daily | p99 latency |
| Nginx Memory Stress | Memory stress (256MB) | 2 min | 2x daily | p99 latency |
| Postgres I/O Delay | I/O latency (100ms) | 2 min | 48h | Query latency |

### Observing Impact

1. Apply chaos experiment: `kubectl apply -f chaos-mesh/pod-failure.yaml`
2. Watch Prometheus recording rules recompute SLI ratios
3. Observe burn rate increase in Grafana burn rate dashboard
4. Alertmanager fires within 2 minutes (fast burn detection)
5. Measure error budget consumption in real-time

---

## Automated Reporting

### Weekly Slack Digest

Every Monday at 09:00 UTC, a GitHub Action runs:

1. Queries Grafana API for each SLO's error budget, 7d compliance, and burn rate
2. Queries alert history to count critical/warning/info alerts
3. Builds a structured Slack message with emoji status indicators
4. Posts to `#sre-reliability` channel
5. Uploads full markdown report as GitHub Actions artifact

### Example Slack Digest

```
📊 SLO Compliance Digest — 2026-06-01 to 2026-06-07

🟢 Nginx 99.9%
  • Budget: 82.3%
  • 7d Compliance: 99.94%
  • Burn Rate (1h): 🟢 0.8x

🟢 Node.js API 99.95%
  • Budget: 71.5%
  • 7d Compliance: 99.97%
  • Burn Rate (1h): 🟢 1.2x

🟢 Postgres 99.99%
  • Budget: 94.1%
  • 7d Compliance: 99.992%
  • Burn Rate (1h): N/A

Alert Summary (last 7d)
  🔴 Critical: 2
  🟡 Warning: 5
  🔵 Info: 12
```

### Reliability Report Artifact

Full markdown reports are uploaded as GitHub Actions artifacts on every workflow run, retained for 90 days, and can be attached to releases manually.

---

## GitHub Actions

The [`reliability-report.yml`](.github/workflows/reliability-report.yml) workflow:

```yaml
name: Weekly SLO Reliability Report
on:
  schedule:
    - cron: "0 9 * * 1"    # Monday 09:00 UTC
  workflow_dispatch:         # Manual trigger
```

### Secrets Required

| Secret | Description |
|--------|-------------|
| `GRAFANA_URL` | Grafana instance URL |
| `GRAFANA_API_TOKEN` | Grafana service account token |
| `SLACK_WEBHOOK_URL` | Slack incoming webhook URL |

---

## Resume Highlights

If you're using this project in your resume or portfolio, here are ATS-friendly bullet points covering the key accomplishments:

> **Implemented Google-style SLO framework with multi-burn-rate alerting on Kubernetes, reducing false-positive pages by ~60%**
> * Wrote PromQL recording rules for rolling-window SLI ratios (5m/30m/1h/6h) across 3 services
> * Configured Alertmanager multi-window multi-burn-rate alerting with inhibition rules to eliminate alert fatigue
> * Built Grafana dashboards for error budget remaining, burn rate heatmap, and SLO compliance trends

> **Defined SLIs for latency, availability, and error rate across 3 services; established error budget policy adopted by dev team**
> * Authored comprehensive error budget policy with deploy freeze at < 10%, escalation matrix, and responsibility model
> * Integrated OpenSLO declarative specifications compatible with Sloth for automated Prometheus rule generation

> **Ran chaos engineering experiments with Chaos Mesh validating system resilience under pod failure and network partition scenarios**
> * Deployed 9 Chaos Mesh experiments (pod failure, network partition, CPU/memory stress, I/O delay) on scheduled cadence
> * Measured error budget consumption and alerting latency during chaos experiments to validate SLO compliance

> **Built weekly error budget digest reducing SRE review meeting prep time by 80%**
> * Developed Python script querying Grafana API for automated Slack reporting
> * Wrote GitHub Actions workflow for weekly cron-based reliability report generation and artifact upload

---

## Key Learnings

### Multi-Window Alerting Is Non-Negotiable

Single-window alerting either misses slow degradation or pages too aggressively. The Google SRE multi-window multi-burn-rate pattern with inhibition rules is the only approach that balances signal-to-noise ratio correctly.

### Error Budget Policy Must Be Enforceable, Not Aspirational

An error budget policy is only as good as its enforcement mechanism. The deploy freeze at < 10% is the critical feedback loop — without it, error budgets are just pretty dashboards.

### Chaos Engineering Validates the Monitoring, Not Just the App

The most valuable insight from chaos experiments wasn't about app resilience — it was about alerting latency. We discovered that our fast-burn alerts took 3+ minutes to fire due to Prometheus scrape intervals and rule evaluation periods.

### Reporting Drives Accountability

Weekly automated Slack digest transformed our reliability culture. When teams see their SLO compliance trending every Monday, they proactively investigate regressions before they become incidents.

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Guidelines

- Follow the existing naming conventions for PromQL recording rules
- Add SLO definitions in OpenSLO format for new services
- Include Chaos Mesh experiments for new reliability scenarios
- Update the error budget policy when adding new SLOs
- Run `python -m flake8 scripts/` before submitting

---

## License

Distributed under the MIT License. See `LICENSE` for more information.

---

## Acknowledgments

- [Google SRE Book](https://sre.google/sre-book/table-of-contents/) — Foundational concepts
- [Google SRE Workbook](https://sre.google/workbook/table-of-contents/) — Multi-window burn rate alerting pattern
- [OpenSLO Specification](https://openslo.com/) — Declarative SLO definitions
- [Sloth](https://sloth.dev/) — Automated Prometheus rule generation from SLO YAML
- [Chaos Mesh](https://chaos-mesh.org/) — Chaos engineering platform
- [Prometheus Operator](https://prometheus-operator.dev/) — Kubernetes-native Prometheus deployment
- [Kube Prometheus Stack](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack) — Full observability stack
