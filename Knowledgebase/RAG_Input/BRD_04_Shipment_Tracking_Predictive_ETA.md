# Business Requirements Document (BRD)
## Project: Real-Time Shipment Tracking & Predictive ETA Platform
**Document ID:** BRD-LOG-2026-022
**Version:** 1.0
**Date:** 2026-04-12
**Prepared by:** Business Analysis Team, Supply Chain Operations
**Sponsor:** Chief Supply Chain Officer

---

## 1. Executive Summary
TransGlobal Logistics operates a fleet of 3,200 trucks and partners with rail and ocean carriers across North America. Customers currently receive shipment status updates via manually-updated milestone emails (pickup, in-transit, delivered), with no real-time visibility or reliable ETA. This project will build a real-time shipment tracking platform with machine-learning-based predictive ETAs, exposed via a customer-facing portal and API, plus internal dispatcher tooling.

## 2. Business Objectives
- Reduce customer service calls related to "where is my shipment" inquiries by 50%.
- Improve ETA prediction accuracy to within a 2-hour window for 85% of shipments (currently static carrier-provided ETAs are accurate only ~55% of the time).
- Enable proactive exception management (delay alerts) to reduce late-delivery penalty costs by 20%.
- Provide a real-time tracking API for top 50 enterprise customers to integrate into their own systems.

## 3. Business Problem / Opportunity
Customer satisfaction surveys rank "shipment visibility" as the #1 improvement area, and TransGlobal loses an estimated $6M annually in penalty clauses tied to SLA misses that could have been proactively mitigated with earlier delay detection. Competitors offering real-time GPS-based tracking with predictive ETAs have captured market share among large enterprise shippers who require API-based visibility for their own logistics dashboards.

## 4. Scope

### In Scope
- Ingestion of real-time GPS/telematics data from company-owned trucks (existing ELD/telematics hardware) and third-party carrier tracking feeds (rail, ocean, partner trucking).
- Machine learning-based predictive ETA model incorporating traffic, weather, historical route performance, and driver hours-of-service constraints.
- Customer-facing web portal for shipment tracking (map view, milestone timeline, ETA).
- Public REST/webhook API for enterprise customers to receive real-time tracking updates and ETA changes.
- Internal dispatcher exception dashboard highlighting shipments at risk of delay, with recommended interventions.
- Automated delay notifications (email/SMS) to customers and internal stakeholders.

### Out of Scope
- Route optimization / dynamic re-routing engine (separate existing initiative, may integrate later).
- Warehouse management system (WMS) inventory tracking (out of scope, separate system).
- Last-mile delivery tracking for parcel-level shipments (handled by different, smaller-package division).

## 5. Stakeholders
| Role | Name/Group | Responsibility |
|---|---|---|
| Executive Sponsor | Chief Supply Chain Officer | Budget, strategic alignment |
| Product Owner | Director of Customer Experience, Logistics | Requirements prioritization |
| Operations Lead | VP of Fleet Operations | Dispatcher workflow requirements |
| Engineering Lead | Logistics Platform Engineering | Feasibility & delivery |
| Data Science Lead | Predictive Analytics Team | ETA model development |
| Enterprise Customers (top 50) | Key Account Managers (proxy) | API requirements, integration needs |
| Carrier Partners | Partner Integration Team | Third-party data feed integration |

## 6. Success Metrics / KPIs
- ETA prediction accuracy (target: within 2-hour window for 85% of shipments)
- Customer service call volume related to shipment status (target: -50%)
- Late-delivery SLA penalty costs (target: -20%)
- Enterprise customer API adoption (target: 30 of top 50 customers integrated within 6 months of API launch)
- Dispatcher exception dashboard usage / interventions logged

## 7. Business Requirements
1. The system shall ingest real-time location data from company-owned trucks via existing telematics/ELD hardware at a minimum frequency of once per 5 minutes.
2. The system shall ingest tracking milestone data from third-party carrier partners (rail, ocean, partner trucking) via existing EDI/API feeds.
3. The system shall generate and continuously update a predictive ETA for each shipment based on real-time location, traffic, weather, and historical performance data.
4. The system shall provide customers a self-service web portal to view real-time shipment location, milestone history, and predicted ETA.
5. The system shall provide a public API and webhook subscription mechanism for enterprise customers to receive real-time tracking and ETA updates programmatically.
6. The system shall provide internal dispatchers a dashboard highlighting shipments at risk of missing SLA, ranked by risk severity, with contextual information to support intervention decisions.
7. The system shall send automated proactive delay notifications to affected customers and internal stakeholders when a significant ETA change is detected (e.g., >2 hour delay).
8. The system must handle data gaps gracefully (e.g., GPS signal loss, carrier feed downtime) without producing inaccurate or stale ETA information to customers.

## 8. Assumptions
- Existing telematics/ELD hardware across the owned fleet already reports GPS data to a central system that can be tapped for real-time feeds.
- Third-party carrier partners have existing EDI 214 (shipment status) or API-based tracking feeds that can be integrated.
- Historical shipment performance data (3+ years, ~2M shipments) is available for ETA model training.

## 9. Constraints
- Must integrate with existing Transportation Management System (TMS) without requiring a TMS replacement.
- Budget cap: $1.1M for Phase 1.
- Timeline: Enterprise customers have been promised API access within 7 months (contractual commitments with 3 major accounts).
- Must support high shipment volume: ~45,000 active shipments in transit at any given time at peak season.

## 10. Risks
| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Inconsistent or delayed third-party carrier data feeds | High | High | Fallback ETA estimation using historical lane performance when live data unavailable |
| ML model accuracy insufficient for target (85% within 2hr) | Medium | Medium | Iterative model improvement, ensemble approach, incorporate more granular telematics features |
| High data volume overwhelming ingestion pipeline at peak season | High | Medium | Load testing, autoscaling, message queue buffering |
| Enterprise customer API contractual deadline slippage | High | Medium | Phased API rollout (core tracking first, advanced features later), early customer beta program |

## 11. Budget Estimate
- Total Phase 1 budget: $1,100,000
  - Engineering & Data Science: $700,000
  - Infrastructure (cloud, streaming platform): $250,000
  - Third-party data feed integration/licensing: $80,000
  - Contingency: $70,000

## 12. Timeline (High-Level)
- Discovery & Requirements: 4 weeks
- Design & Architecture: 3 weeks
- Development (Core tracking + ingestion): 14 weeks
- PoC & ETA Model Validation: 5 weeks
- Enterprise API Development & Beta: 6 weeks
- Full Launch (portal, API, dispatcher dashboard): 4 weeks
- **Total: ~7 months**

## 13. Approval
| Name | Role | Signature | Date |
|---|---|---|---|
| | Chief Supply Chain Officer | | |
| | VP Fleet Operations | | |
| | Director of Customer Experience | | |
