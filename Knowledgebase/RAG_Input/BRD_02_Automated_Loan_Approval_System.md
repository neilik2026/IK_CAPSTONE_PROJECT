# Business Requirements Document (BRD)
## Project: Automated Loan Approval & Credit Risk Assessment System
**Document ID:** BRD-BANK-2026-014
**Version:** 1.0
**Date:** 2026-03-05
**Prepared by:** Business Analysis Team, Retail Banking Division
**Sponsor:** Chief Lending Officer

---

## 1. Executive Summary
FirstNational Bank currently processes personal and small-business loan applications through a largely manual underwriting process, resulting in an average approval turnaround time of 5-7 business days. This project aims to introduce an automated loan approval and credit risk assessment system to reduce turnaround time, improve consistency of credit decisions, and reduce operational cost, while maintaining full regulatory compliance.

## 2. Business Objectives
- Reduce average loan decision turnaround time from 5-7 days to under 4 hours for standard personal loans (under $50,000).
- Reduce manual underwriting cost per application by 40%.
- Maintain or improve current default rate (currently 3.2%) through more consistent risk scoring.
- Ensure 100% auditability and explainability of automated credit decisions for regulatory compliance (Fair Lending, ECOA, FCRA).

## 3. Business Problem / Opportunity
Manual underwriting is inconsistent (different underwriters apply risk tolerance differently), slow, and costly ($85 average cost per manual review). Competitor fintech lenders offer same-day decisions, causing FirstNational to lose approximately 18% of qualified applicants to competitors due to slow turnaround, per a recent customer exit survey.

## 4. Scope

### In Scope
- Automated credit risk scoring for personal loans and small business loans up to $250,000.
- Integration with credit bureaus (Experian, Equifax, TransUnion) for credit report retrieval.
- Automated decisioning for "clear approve" and "clear decline" cases; manual review queue for borderline cases.
- Explainability report generation for every automated decision (required for adverse action notices under ECOA).
- Underwriter dashboard for reviewing borderline/flagged applications.
- Audit trail and decision logging for regulatory examination.

### Out of Scope
- Mortgage loan underwriting (separate, more complex regulatory regime — future phase).
- Loan servicing and collections (handled by existing systems).
- Credit line increases for existing customers (handled by a separate initiative).

## 5. Stakeholders
| Role | Name/Group | Responsibility |
|---|---|---|
| Executive Sponsor | Chief Lending Officer | Budget, strategic oversight |
| Product Owner | Head of Consumer Lending | Requirements prioritization |
| Compliance Officer | Legal & Compliance | Regulatory sign-off (ECOA, FCRA, Fair Lending) |
| Risk Management | Chief Risk Officer's Office | Model risk governance |
| Engineering Lead | Core Banking Engineering | Feasibility & delivery |
| Data Science Lead | Model Risk Team | Model development & validation |
| Underwriting Team | Credit Operations | User acceptance, workflow input |

## 6. Success Metrics / KPIs
- Average decision turnaround time (target: <4 hours for standard applications)
- Cost per application processed (target: -40%)
- Default rate (target: maintain ≤3.2%, ideally improve)
- % of applications auto-decisioned without manual review (target: 70%+)
- Regulatory audit findings (target: zero critical findings)

## 7. Business Requirements
1. The system shall automatically retrieve credit bureau reports for applicants upon consent.
2. The system shall generate a risk score and recommended decision (approve/decline/refer) for each application.
3. The system shall route "borderline" applications (per defined risk thresholds) to a manual underwriter review queue.
4. The system shall generate a human-readable explanation for every decision, including specific adverse action reasons when a loan is declined, in compliance with ECOA/Regulation B.
5. The system shall maintain a complete, immutable audit log of all data inputs, model versions, and decisions for a minimum of 7 years (regulatory retention requirement).
6. The system shall support model governance processes including periodic bias/fairness testing across protected classes.
7. The system shall integrate with the existing loan origination system (LOS) and core banking platform.
8. The system must allow compliance/risk teams to review and approve any model or risk-threshold changes before deployment (model governance workflow).

## 8. Assumptions
- Credit bureau integration contracts and APIs are already in place (existing vendor relationships).
- Historical loan performance data (5+ years, ~500,000 loans) is available for model training and validation.
- Legal/Compliance will define adverse action reason codes taxonomy.

## 9. Constraints
- Must comply with ECOA, Regulation B, FCRA, and Fair Lending regulations; all models must be explainable (no "black box" models permitted for final decisioning without an approved interpretability layer).
- Must integrate with existing on-premises core banking system (mainframe-adjacent, COBOL-based backend with modern API layer).
- Budget cap: $1.4M for Phase 1.
- Timeline: Regulatory pilot approval required before any production rollout; estimated 9-month timeline including regulatory review.
- Data must remain within on-premises or approved private cloud infrastructure per bank's data governance policy (no public cloud for PII/credit data without additional approval).

## 10. Risks
| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Regulatory rejection of model explainability approach | High | Medium | Early and continuous engagement with Compliance/Legal; use inherently interpretable models |
| Model bias against protected classes | High | Medium | Rigorous fairness testing (disparate impact analysis) pre-launch and ongoing monitoring |
| Credit bureau API downtime | Medium | Low | Multi-bureau failover, cached recent reports where compliant |
| Underwriter resistance to automation | Medium | Medium | Change management, phased rollout, underwriter involvement in design |

## 11. Budget Estimate
- Total Phase 1 budget: $1,400,000
  - Engineering & Data Science: $850,000
  - Compliance & Model Validation: $250,000
  - Infrastructure (on-prem/private cloud): $200,000
  - Contingency: $100,000

## 12. Timeline (High-Level)
- Discovery, Requirements & Regulatory Consultation: 6 weeks
- Design & Architecture: 4 weeks
- Model Development & Validation: 12 weeks
- PoC & Regulatory Pilot: 8 weeks
- Full Development & Integration: 10 weeks
- UAT & Regulatory Sign-off: 6 weeks
- Production Rollout (phased): 4 weeks
- **Total: ~9 months**

## 13. Approval
| Name | Role | Signature | Date |
|---|---|---|---|
| | Chief Lending Officer | | |
| | Chief Risk Officer | | |
| | Head of Compliance | | |
