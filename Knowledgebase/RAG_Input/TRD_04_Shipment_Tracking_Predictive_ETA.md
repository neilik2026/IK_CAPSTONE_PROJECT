# Technical Requirements Document (TRD)
## Project: Real-Time Shipment Tracking & Predictive ETA Platform
**Document ID:** TRD-LOG-2026-022
**Version:** 1.0
**Date:** 2026-04-28
**Source Document:** BRD-LOG-2026-022
**Prepared by:** Logistics Platform Engineering & Predictive Analytics Team
**Reviewed by:** Engineering Director, VP Fleet Operations

---

## 1. Purpose
This document defines the technical architecture, technology stack, PoC scope, and delivery schedule to implement the Real-Time Shipment Tracking & Predictive ETA Platform described in BRD-LOG-2026-022, with emphasis on high-volume real-time data ingestion and ML-based ETA prediction.

## 2. Traceability to BRD
| BRD Requirement | TRD Section |
|---|---|
| Real-time telematics ingestion | 4.2 Telematics Ingestion Pipeline |
| Third-party carrier feed integration | 4.3 Carrier Data Adapter Layer |
| Predictive ETA generation | 4.4 ETA Prediction Service |
| Customer tracking portal | 4.5 Customer Web Portal |
| Enterprise API/webhooks | 4.6 Public Tracking API |
| Dispatcher exception dashboard | 4.7 Dispatcher Exception Service |
| Graceful handling of data gaps | 6. Non-Functional Requirements |

## 3. High-Level Architecture

```
[Owned Fleet Telematics/ELD] --> [Telematics Ingestion Pipeline (Kafka)] --+
[Carrier Partner Feeds (EDI 214/API)] --> [Carrier Data Adapter Layer] ----+--> [Shipment State Store]
                                                                            |
                                                          [ETA Prediction Service] <--- [Traffic/Weather Data APIs]
                                                                            |
                        +-------------------------------------------------+---------------------------------+
                        |                              |                                                     |
             [Customer Web Portal]      [Public Tracking API + Webhooks]                        [Dispatcher Exception Service]
                        |                              |                                                     |
                        +----------------> [Notification Service (delay alerts)] <---------------------------+
```

### Component Overview
- **Telematics Ingestion Pipeline:** Kafka-based ingestion of GPS pings from owned fleet ELD/telematics hardware (via existing telematics vendor API/MQTT bridge); normalizes into a common location-event schema.
- **Carrier Data Adapter Layer:** Set of adapter services translating third-party carrier formats (EDI 214 status messages, REST APIs from partner carriers) into the same common shipment-event schema; includes retry/backoff logic and feed health monitoring per carrier.
- **Shipment State Store:** Central event-sourced store (Kafka topics + materialized views in a document database) representing the current and historical state of every active shipment.
- **ETA Prediction Service:** ML inference service combining real-time location, remaining route, historical lane performance, live traffic data (third-party API), weather data (third-party API), and HOS (hours-of-service) driver constraints to continuously recompute predicted ETA; recalculates on each new location event or significant external signal change (e.g., traffic incident).
- **Customer Web Portal:** React-based portal with interactive map view (shipment location, route, milestones), timeline view, and ETA display; supports both individual shipment lookup and account-level multi-shipment dashboards.
- **Public Tracking API + Webhooks:** REST API and webhook subscription service for enterprise customers to receive shipment events and ETA updates programmatically, with API key-based auth and rate limiting.
- **Dispatcher Exception Service:** Internal service computing an "at-risk" score per shipment (likelihood of SLA miss) and surfacing ranked exceptions to a dispatcher dashboard with contextual recommendations (e.g., "reassign driver," "notify customer").
- **Notification Service:** Sends proactive delay notifications (email/SMS) to customers and internal stakeholders when ETA changes exceed a configurable threshold.

## 4. Technology Stack

| Layer | Technology | Justification |
|---|---|---|
| Streaming/Ingestion | Apache Kafka, Kafka Connect | High-throughput ingestion of GPS pings and carrier events at scale (45K+ active shipments) |
| Adapter Services | Python 3.12, FastAPI | Fast to develop diverse carrier-format adapters; strong EDI parsing library support |
| Shipment State Store | MongoDB (materialized shipment views) + Kafka (event log/source of truth) | Flexible schema for varied shipment/carrier data, fast reads for portal/API |
| ETA Prediction Model | Gradient-boosted regression (XGBoost) ensembled with a route-segment historical-performance lookup model | Handles heterogeneous tabular features (traffic, weather, HOS, historical lane data) with strong accuracy and reasonable interpretability for ops teams |
| Model Serving | Python, FastAPI, hosted on Kubernetes (GPU not required, CPU-based inference sufficient) | Lightweight, low-latency serving for tabular models |
| Traffic/Weather Data | HERE Traffic API, NOAA/Weather.gov API (or commercial equivalent) | Established third-party data providers with reliable SLAs |
| Customer Web Portal | React 18, Mapbox GL JS | Rich interactive mapping capability, good performance for real-time position updates |
| Public API | Node.js, Express, Kong API Gateway (rate limiting, API key management) | Enterprise-grade API management features needed for external customer access |
| Webhooks | AWS SNS/SQS-backed webhook dispatcher with retry/backoff | Reliable at-least-once delivery for customer webhook subscriptions |
| Dispatcher Dashboard | React 18, internal design system components | Consistency with other internal ops tooling |
| Notification Service | Twilio (SMS), SendGrid (email) | Existing vendor relationships from other TransGlobal customer-facing systems |
| Infrastructure | AWS (EKS for services, MSK for Kafka), multi-AZ deployment | Scalable managed infrastructure suited to high-volume streaming workloads |
| Monitoring | Datadog, Kafka-specific lag/throughput monitoring | Critical for detecting ingestion pipeline health issues (carrier feed delays) |
| CI/CD | GitHub Actions, ArgoCD | Existing engineering org standard |

## 5. Proof of Concept (PoC) Scope

**Objective:** Validate ETA prediction accuracy against the BRD's 85%-within-2-hours target using a subset of lanes, and confirm the ingestion pipeline can handle representative real-time load.

**PoC Duration:** 5 weeks

**In-Scope for PoC:**
- Ingest real-time telematics data for a representative sample of owned-fleet trucks (200 trucks) across 5 major freight lanes.
- Integrate one third-party carrier partner's tracking feed (highest-volume rail partner) as a proof of adapter feasibility.
- Train and backtest the XGBoost ETA model on 3 years of historical shipment data for the 5 selected lanes.
- Load test the Kafka ingestion pipeline at a simulated rate consistent with peak-season full-fleet volume (extrapolated from 200-truck sample).
- Measure ETA prediction accuracy against actual delivery times for a holdout historical test set.

**PoC Success Criteria:**
- ETA prediction within a 2-hour window for at least 85% of test-set shipments across the 5 selected lanes (matching BRD target).
- Kafka ingestion pipeline sustains simulated peak load (extrapolated ~45,000 concurrent shipment event streams) with <30 second end-to-end processing latency and no message loss.
- Successful adapter integration and data normalization for the pilot carrier partner feed, validated against known ground-truth milestones.

**Out of Scope for PoC:**
- Customer-facing portal UI.
- Public API/webhook implementation.
- Dispatcher exception scoring and dashboard.
- Full carrier partner integration (only one partner integrated for PoC).

## 6. Non-Functional Requirements
- **Scalability:** Must support ~45,000 concurrent active shipments at peak season with real-time (≤5 minute freshness) location and ETA updates.
- **Latency:** ETA recalculation must complete within 30 seconds of a new triggering event (location update, traffic incident, carrier milestone).
- **Data Quality / Graceful Degradation:** When GPS signal or carrier feed data is unavailable for a shipment beyond a configurable staleness threshold (e.g., 30 minutes), the system shall fall back to a historical-lane-performance-based ETA estimate and flag the shipment as "estimated (limited data)" rather than presenting a false real-time ETA to customers.
- **Availability:** 99.9% uptime for customer portal and public API; ingestion pipeline designed for zero data loss (Kafka replication factor 3, consumer offset management).
- **Security:** API key-based authentication with per-customer rate limiting for the public API; TLS 1.3 for all external communications; data access scoped so enterprise customers can only view their own shipments.

## 7. APIs & Data Contracts

**GET /v1/shipments/{shipmentId}/tracking**
```json
Response: {
  "shipmentId": "string",
  "status": "in_transit | delivered | delayed | exception",
  "currentLocation": { "lat": "float", "lng": "float", "timestamp": "ISO8601" },
  "predictedEta": "ISO8601 datetime",
  "etaConfidenceWindow": "string (e.g. '2 hours')",
  "dataQuality": "real_time | estimated_limited_data",
  "milestones": [
    { "event": "string", "location": "string", "timestamp": "ISO8601" }
  ]
}
```

**Webhook Subscription: POST /v1/webhooks/subscriptions**
```json
Request: {
  "customerId": "string",
  "callbackUrl": "string (HTTPS)",
  "eventTypes": ["eta_change", "milestone_update", "delay_alert"]
}
```

## 8. Architecture Decision Records (Key Decisions)
- **ADR-01:** Chose XGBoost ensembled with historical lane-performance lookups over a pure deep-learning time-series model, prioritizing faster iteration, easier debugging for ops stakeholders, and sufficient accuracy for tabular feature-rich data.
- **ADR-02:** Chose Kafka as the backbone for both ingestion and inter-service event distribution to support the scale and durability requirements (45K concurrent shipments) and to decouple ingestion from downstream consumers (ETA service, dashboards, notifications).
- **ADR-03:** Chose MongoDB for materialized shipment state views due to schema flexibility needed to accommodate heterogeneous carrier data formats, while keeping Kafka as the durable source of truth.

## 9. Schedule & Milestones

| Phase | Duration | Deliverable |
|---|---|---|
| Discovery & Requirements | 4 weeks | Finalized requirements, carrier feed inventory |
| Architecture & Design | 3 weeks | Approved architecture, data schema, API contracts |
| PoC (5 Lanes, 1 Carrier Partner) | 5 weeks | Validated ETA accuracy, ingestion load test results |
| Core Platform Development (Ingestion, State Store, ETA Service) | 9 weeks | Full ingestion pipeline, ETA service live internally |
| Customer Portal & Public API Development | 6 weeks | Portal beta, API/webhooks in beta with 3-5 pilot enterprise customers |
| Dispatcher Dashboard Development | 4 weeks | Exception scoring and dashboard live for dispatch teams |
| Full Launch & Remaining Carrier Integrations | 4 weeks | All carrier partners integrated, full customer rollout |
| **Total** | **~35 weeks (~7 months)** | Aligned with BRD's 7-month enterprise API commitment |

## 10. Risks & Technical Mitigations
| Risk | Mitigation |
|---|---|
| Carrier feed inconsistency/downtime | Per-carrier feed health monitoring, historical-performance fallback ETA, dispatcher alerting on feed outages |
| ETA model accuracy below target for certain lanes | Lane-specific model tuning, ensemble with simpler baseline for low-data lanes, continuous retraining pipeline |
| Kafka pipeline overwhelmed at peak season | Horizontal partition scaling, load testing well ahead of peak season, autoscaling consumer groups |
| Enterprise API contractual deadline risk | Phased beta program with the 3 contractually-committed accounts prioritized first |

## 11. Team & Resource Allocation
- 2 Backend/Data Engineers (Kafka, ingestion pipeline)
- 2 ML Engineers (ETA prediction model)
- 2 Backend Engineers (API, adapters, Node.js/Python services)
- 2 Frontend Engineers (customer portal, dispatcher dashboard)
- 1 DevOps Engineer (AWS, Kubernetes, Kafka/MSK)
- 1 QA Engineer
- 1 Tech Lead / Architect
