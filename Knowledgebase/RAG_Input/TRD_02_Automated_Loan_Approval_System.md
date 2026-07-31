# Technical Requirements Document (TRD)
## Project: Automated Loan Approval & Credit Risk Assessment System
**Document ID:** TRD-BANK-2026-014
**Version:** 1.0
**Date:** 2026-03-24
**Source Document:** BRD-BANK-2026-014
**Prepared by:** Core Banking Engineering & Model Risk Team
**Reviewed by:** Engineering Director, Chief Risk Officer's Office, Compliance

---

## 1. Purpose
This document defines the technical architecture, technology stack, PoC scope, and implementation schedule required to deliver the Automated Loan Approval & Credit Risk Assessment System described in BRD-BANK-2026-014, with particular attention to regulatory-driven constraints (explainability, auditability, on-premises data residency).

## 2. Traceability to BRD
| BRD Requirement | TRD Section |
|---|---|
| Credit bureau integration | 4.2 Credit Bureau Gateway |
| Automated risk scoring & decisioning | 4.3 Risk Scoring Engine |
| Manual review routing | 4.4 Underwriter Workflow Service |
| Explainability / adverse action reasons | 4.5 Explainability Module |
| 7-year immutable audit log | 4.6 Audit & Logging Subsystem |
| Model governance | 5. Model Governance Workflow |
| On-prem data residency | 6. Infrastructure & Deployment |

## 3. High-Level Architecture

```
[Loan Origination System (LOS)] --> [Application Intake API] --> [Orchestration Service]
                                                                        |
                        +-----------------------------------------------+---------------------------+
                        |                        |                      |                            |
             [Credit Bureau Gateway]   [Risk Scoring Engine]  [Explainability Module]   [Underwriter Workflow Service]
                        |                        |                      |                            |
                        +------------------> [Decision Engine] <--------+                            |
                                                  |                                                    |
                                          [Audit & Logging Subsystem] <-------------------------------+
                                                  |
                                       [Core Banking Platform Integration]
```

### Component Overview
- **Application Intake API:** REST API receiving applications from the LOS; validates completeness, initiates consent capture for credit pull.
- **Orchestration Service:** Central workflow coordinator (Camunda BPMN engine) managing the end-to-end application lifecycle: intake → credit pull → scoring → decisioning → routing → notification.
- **Credit Bureau Gateway:** Adapter service integrating with Experian, Equifax, and TransUnion APIs; normalizes bureau responses into a common internal credit data model; includes failover logic across bureaus.
- **Risk Scoring Engine:** Computes a risk score using an interpretable model (regularized logistic regression / scorecard model, or Explainable Boosting Machine) trained on 5 years of historical loan performance data.
- **Decision Engine:** Applies business rule thresholds (approve/decline/refer) on top of the risk score; thresholds are configurable and version-controlled, requiring Risk/Compliance sign-off for changes.
- **Explainability Module:** Generates SHAP-based or scorecard-native reason codes mapped to standardized ECOA adverse action reason language; produces the adverse action notice content.
- **Underwriter Workflow Service:** Queue-based system (built on existing case management tooling) presenting borderline applications with full context (score, top risk factors, bureau data) to human underwriters.
- **Audit & Logging Subsystem:** Immutable, append-only log (write-once storage) capturing every input, model version, threshold configuration, and decision outcome; retained 7+ years per regulatory requirement.
- **Core Banking Platform Integration:** Middleware layer (existing ESB/API gateway) connecting decisions back to the core banking mainframe-adjacent system for loan booking.

## 4. Technology Stack

| Layer | Technology | Justification |
|---|---|---|
| API Layer | Java 21, Spring Boot 3 | Enterprise standard at FirstNational; strong security/audit tooling support |
| Workflow Orchestration | Camunda 8 (BPMN) | Auditable, visual workflow definitions required for regulatory review |
| Risk Scoring Model | Scorecard model (logistic regression) + Explainable Boosting Machine (EBM) as challenger | Inherently interpretable, satisfies "no black box" regulatory constraint |
| Explainability | InterpretML (EBM native explanations), SHAP for challenger model validation only | Required for adverse action reason generation |
| Credit Bureau Integration | Existing vendor SDKs (Experian Connect, Equifax API, TransUnion API) | Existing contracts in place |
| Case Management (Underwriter UI) | Existing internal case management platform (extended) | Reuse of existing UI investment, familiar to underwriters |
| Database | Oracle Database (on-prem) for transactional data; PostgreSQL for model metadata | Matches existing bank data governance standards |
| Audit Log Storage | Write-Once-Read-Many (WORM) storage on-prem (Dell EMC Isilon with compliance mode) | Regulatory requirement for immutable 7-year retention |
| Model Training & Validation | Python 3.12, scikit-learn, InterpretML, statsmodels | Standard, auditable, well-documented libraries preferred by Model Risk team |
| Model Registry & Governance | MLflow (deployed on-prem) | Version control and approval workflow for models |
| Infrastructure | On-premises VMware virtualized environment; private cloud (bank-approved OpenShift cluster) for scoring service | Complies with data residency constraint (no public cloud for credit/PII data) |
| Monitoring | Splunk (existing enterprise standard), Prometheus/Grafana for service health | Existing SOC/Compliance monitoring integration |
| CI/CD | GitLab CI, on-prem Nexus artifact repository | Existing enterprise DevOps toolchain |

## 5. Proof of Concept (PoC) Scope

**Objective:** Validate that an interpretable scoring model can meet accuracy and fairness targets while producing regulator-acceptable explanations, and confirm bureau integration latency is acceptable.

**PoC Duration:** 8 weeks (includes regulatory pilot review)

**In-Scope for PoC:**
- Train scorecard/EBM model on personal loans only (excluding small business, Phase 2) using 5 years of historical data (~350,000 loans).
- Run backtesting against historical outcomes to validate discriminatory power (Gini coefficient / KS statistic).
- Conduct disparate impact analysis across protected classes (race, gender, age) per Fair Lending requirements.
- Generate sample adverse action notices for Compliance/Legal review.
- Benchmark end-to-end latency: application intake → bureau pull → score → decision (target <2 minutes for standard cases).
- Present PoC results to Compliance and Risk committees for pilot approval.

**PoC Success Criteria:**
- Gini coefficient ≥ 0.55 (comparable to or better than current manual process benchmark).
- No statistically significant disparate impact identified across protected classes (4/5ths rule compliance).
- Compliance/Legal sign-off on adverse action notice format and content.
- End-to-end latency <2 minutes for 95% of standard applications (excluding manual review queue time).

**Out of Scope for PoC:**
- Small business loan scoring.
- Full underwriter workflow UI integration.
- Production-scale audit log infrastructure (WORM storage setup deferred to full build).

## 6. Non-Functional Requirements
- **Explainability:** Every automated decision must produce a complete, human-readable explanation traceable to specific input factors — no purely "black box" model may be used for final decisioning.
- **Auditability:** All decisions, model versions, and configuration changes logged immutably; audit logs retained minimum 7 years, retrievable within 24 hours for regulatory examination.
- **Security:** All PII and credit data encrypted at rest (AES-256) and in transit (TLS 1.3); role-based access control aligned with least-privilege principle; full compliance with bank's existing InfoSec standards.
- **Availability:** 99.9% uptime during business hours (6 AM - 10 PM local time across serviced regions); scheduled maintenance windows outside business hours.
- **Data Residency:** All credit and PII data processed and stored on-premises or within the bank's approved private cloud; no public cloud usage for regulated data without additional legal/compliance approval.
- **Performance:** 95% of standard applications decisioned (auto-approve/decline/refer) within 4 hours end-to-end, per BRD target.

## 7. Model Governance Workflow
- All models and risk thresholds subject to a formal governance process: Model Risk Team validation → Compliance review → Risk Committee approval → controlled deployment via MLflow-gated release.
- Quarterly fairness/bias monitoring (disparate impact testing) with automated alerting if drift exceeds defined thresholds.
- Annual independent model validation per bank's Model Risk Management policy (SR 11-7 aligned).
- Any threshold or model change requires documented sign-off before promotion to production, logged in the audit subsystem.

## 8. APIs & Data Contracts

**POST /v1/loan-applications/{applicationId}/decision**
```json
Request: {
  "applicationId": "string",
  "applicantId": "string",
  "loanAmount": "number",
  "loanType": "personal | small_business",
  "consentTimestamp": "ISO8601 datetime"
}
Response: {
  "decision": "approve | decline | refer",
  "riskScore": "float",
  "modelVersion": "string",
  "reasonCodes": ["string"],
  "explanationSummary": "string",
  "auditLogId": "string"
}
```

## 9. Architecture Decision Records (Key Decisions)
- **ADR-01:** Chose scorecard/EBM interpretable models over gradient-boosted black-box models as the primary decisioning model, due to explicit regulatory constraint against non-explainable models for final decisions.
- **ADR-02:** Chose on-premises/private cloud deployment over public cloud due to bank's data governance policy for regulated PII/credit data.
- **ADR-03:** Chose Camunda BPMN engine for orchestration to provide auditable, visually-reviewable workflow definitions for regulatory examiners.

## 10. Schedule & Milestones

| Phase | Duration | Deliverable |
|---|---|---|
| Discovery & Regulatory Consultation | 6 weeks | Confirmed regulatory constraints, approved modeling approach |
| Architecture & Design | 4 weeks | Approved architecture, API contracts, data model |
| Model Development & Validation | 12 weeks | Validated scorecard/EBM model, fairness testing complete |
| PoC & Regulatory Pilot | 8 weeks | PoC results, Compliance/Risk Committee approval |
| Full Development & Core Banking Integration | 10 weeks | Fully integrated system, underwriter workflow live |
| UAT & Regulatory Sign-off | 6 weeks | UAT complete, final regulatory sign-off obtained |
| Phased Production Rollout | 4 weeks | 10% → 50% → 100% of standard personal loan volume |
| **Total** | **~50 weeks (~9 months)** | Aligned with BRD timeline |

## 11. Risks & Technical Mitigations
| Risk | Mitigation |
|---|---|
| Regulatory rejection of explainability approach | Early Compliance/Legal involvement, use of pre-vetted interpretable model classes |
| Disparate impact detected in testing | Threshold recalibration, feature review to remove proxy variables for protected classes |
| Core banking integration complexity (legacy mainframe-adjacent system) | Dedicated integration sprint, use of existing ESB adapters, extensive integration testing |
| Bureau API outages | Multi-bureau failover, defined SLA with fallback to manual review if all bureaus unavailable |

## 12. Team & Resource Allocation
- 2 Backend Engineers (Java/Spring Boot, Camunda)
- 2 Data Scientists / Model Risk Analysts (scorecard/EBM modeling, fairness testing)
- 1 Integration Engineer (core banking, bureau APIs)
- 1 DevOps Engineer (on-prem/private cloud infrastructure)
- 1 Compliance Liaison (embedded part-time)
- 1 QA Engineer
- 1 Tech Lead / Architect
