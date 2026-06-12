# Error Budget Policy

> **Owner:** Platform SRE Team  
> **Version:** 1.0  
> **Last Updated:** June 2026  
> **Status:** Ratified

---

## 1. Purpose

This policy defines how error budgets for SLO targets govern deployment velocity, incident response, and reliability investment across the platform. It ensures a shared accountability model between Dev and Ops teams.

---

## 2. Error Budget Model

Each service SLO defines a monthly error budget:

| Service | SLO Target | Error Budget (30d) | Budget Window |
|---------|-----------|-------------------|---------------|
| Nginx (Frontend) | 99.9% | ~43m 12s | 30d rolling |
| Node.js API | 99.95% | ~21m 36s | 30d rolling |
| Postgres | 99.99% | ~4m 19s | 30d rolling |

Error budget = `(1 - SLO target) × total time window`

---

## 3. Budget States & Actions

| Budget Remaining | State | Action | Response Time |
|-----------------|-------|--------|---------------|
| > 50% | Healthy | Normal operations. Deploy anytime. | Standard |
| 30–50% | Watch | Monitor burn rate. Review changes. | Next business day |
| 10–30% | Caution | Slow deploys. Require SRE review. | Within 4 hours |
| < 10% | **Deploy Freeze** | All deploys halted. Incident review mandatory. | Immediate |
| 0% (Exhausted) | **Critical** | MTD (Multi-Track Drift) review. | Immediate |

---

## 4. Deploy Freeze Rules

When **any** SLO error budget drops below 10%:

1. **All deployments to the affected service (or any upstream dependent) are frozen immediately.**
2. Only hotfixes for the issue causing budget consumption are permitted.
3. SRE team leads the incident bridge.
4. A blameless postmortem is mandatory within 48 hours.
5. Budget must recover above 15% before deploys resume.

### Freeze Exemptions
- Security patches for CVEs with CVSS >= 7.0
- Changes that directly mitigate the ongoing budget burn
- Approved by SRE Director only

---

## 5. Burn Rate Alerting (Google SRE Model)

Multi-window, multi-burn-rate alerting ensures we detect budget consumption at multiple speeds:

| Alert Type | Window | Burn Rate | Severity | Channel |
|-----------|--------|-----------|----------|---------|
| Fast Burn | 1h | > 14.4x | Critical | Page (PagerDuty) |
| Fast Burn | 6h | > 6x | Critical | Page (PagerDuty) |
| Slow Burn | 6h | > 2x | Warning | Ticket (Slack) |
| Slow Burn | 3d | > 1.25x | Info | Slack |

### Alert Fatigue Prevention
- **Inhibition rules** suppress slow-burn alerts when fast-burn is already firing
- **Grouping intervals** prevent alert storms
- **Repeat intervals** increase as severity decreases

---

## 6. Incident Response

| Budget Consumption Rate | Response Tier | SLA |
|------------------------|--------------|-----|
| Fast burn (> 14.4x) | Tier 1 (Critical) | 5 min acknowledgment |
| Medium burn (6x–14.4x) | Tier 2 (High) | 15 min acknowledgment |
| Slow burn (2x–6x) | Tier 3 (Medium) | 1 hour acknowledgment |
| Budget exhausted | Tier 0 (Blitz) | Immediate bridge |

---

## 7. Responsibilities

### Development Team
- Monitor SLO dashboards before pushing changes
- Participate in error budget reviews
- Add SLI instrumentation to new features
- Respond to warning-level burn rate alerts

### SRE Team
- Own the error budget policy
- Maintain SLO dashboards and alerting rules
- Run the deploy freeze process
- Conduct MTD reviews on budget exhaustion
- Generate weekly SLO compliance reports

### Product Management
- Approve SLO target changes
- Allocate reliability investment based on error budget trends
- Schedule reliability improvements into sprints

---

## 8. SLO Compliance Reviews

- **Weekly:** Automated Slack digest with burn rate summary
- **Monthly:** SRE team reliability review with Dev leads
- **Quarterly:** Executive reliability report with budget trends

---

## 9. Escalation Path

1. On-call SRE → Incident response
2. SRE Lead → Deploy freeze / resource reallocation
3. SRE Director → Policy exception approval
4. VP Engineering → SLO target renegotiation

---

## 10. Policy Exceptions

All exceptions must be:
- Filed as a GitHub issue in this repository
- Approved by SRE Director
- Time-bound (max 7 days)
- Reviewed weekly until resolved

---

## 11. Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | June 2026 | Platform SRE | Initial policy |
