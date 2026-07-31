# Technical Requirements Document (TRD)
## Project: Patient Appointment Scheduling & Automated Reminder System
**Document ID:** TRD-HLTH-2026-007
**Version:** 1.0
**Date:** 2026-02-05
**Source Document:** BRD-HLTH-2026-007
**Prepared by:** Digital Health Engineering Team
**Reviewed by:** Engineering Director, HIPAA Privacy Office, EHR Integration Team

---

## 1. Purpose
This document defines the technical architecture, technology stack, PoC scope, and delivery schedule for the Patient Appointment Scheduling & Automated Reminder System, translating the business needs in BRD-HLTH-2026-007 into an engineering execution plan, with emphasis on HIPAA compliance and EHR interoperability.

## 2. Traceability to BRD
| BRD Requirement | TRD Section |
|---|---|
| Self-service scheduling portal | 4.2 Scheduling Web/Mobile Application |
| Multi-channel automated reminders | 4.3 Notification Service |
| Two-way SMS confirm/cancel | 4.3 Notification Service, 4.4 SMS Gateway Integration |
| Waitlist management | 4.5 Waitlist Service |
| Real-time EHR sync | 4.6 EHR Integration Layer |
| HIPAA compliance | 7. Compliance & Security Architecture |
| Staff dashboard | 4.7 Staff Operations Dashboard |

## 3. High-Level Architecture

```
[Patient Web/Mobile App] --> [API Gateway] --> [Scheduling Service] --> [EHR Integration Layer (FHIR)] --> [Epic EHR]
                                                     |
                                          [Waitlist Service]
                                                     |
                                          [Notification Service] --> [SMS Gateway (Twilio)]
                                                     |                --> [Email Service (SendGrid)]
                                                     |                --> [Voice Gateway (Twilio Voice)]
                                                     |
[Staff Operations Dashboard] --> [Scheduling Service] --> [Audit & Compliance Logging]
```

### Component Overview
- **Scheduling Web/Mobile Application:** React-based responsive web app (mobile-first), WCAG 2.1 AA compliant; allows patients to search providers/locations/appointment types and book slots.
- **API Gateway:** AWS API Gateway (HIPAA-eligible service) with WAF, handling authentication (OAuth2/OIDC via existing patient portal identity provider).
- **Scheduling Service:** Core microservice (Node.js/NestJS) managing appointment CRUD operations, slot availability caching, and conflict detection/locking to prevent double-booking.
- **EHR Integration Layer:** FHIR R4-compliant adapter connecting to Epic's FHIR APIs (SMART on FHIR) for provider schedules, patient demographics, and appointment write-back; includes a local read-cache of provider availability refreshed every 60 seconds plus real-time webhook-based updates where Epic supports them.
- **Waitlist Service:** Manages patient waitlist entries per provider/appointment type; triggered on cancellation events to notify next eligible waitlisted patient (first-come, priority-order matching).
- **Notification Service:** Orchestrates reminder scheduling and dispatch across SMS, email, and voice channels; manages templated, PHI-minimized message content; processes inbound SMS replies (Y/N) via Twilio webhooks.
- **Staff Operations Dashboard:** Internal web application (React) for clinic staff to manage schedule exceptions, provider time-off, appointment types, and view/override the digital scheduling queue.
- **Audit & Compliance Logging:** Centralized, HIPAA-compliant audit logging of all PHI access and appointment actions.

## 4. Technology Stack

| Layer | Technology | Justification |
|---|---|---|
| Frontend (Patient Portal) | React 18, TypeScript, Tailwind CSS | Modern, accessible, mobile-responsive; team familiarity |
| Frontend (Staff Dashboard) | React 18, TypeScript | Consistency with patient portal codebase |
| Backend Services | Node.js 20, NestJS | Fast development, strong TypeScript support, good for I/O-heavy scheduling workloads |
| EHR Integration | FHIR R4, SMART on FHIR, HL7 (fallback for legacy interfaces) | Epic's supported interoperability standard |
| SMS/Voice Gateway | Twilio (Programmable SMS, Programmable Voice) | HIPAA-eligible with signed BAA, robust two-way messaging support |
| Email Service | SendGrid (HIPAA-eligible tier with BAA) | Reliable delivery, template management |
| Database | PostgreSQL (Amazon RDS, HIPAA-eligible, encrypted) | Relational integrity for appointment/scheduling data |
| Caching | Redis (Amazon ElastiCache) | Fast provider-availability cache to reduce EHR API load |
| Authentication | OAuth2/OIDC via existing Okta-based patient identity provider | Reuse of existing patient portal login/identity infrastructure |
| Infrastructure | AWS (HIPAA-eligible services under existing BAA), ECS Fargate | Managed containers, reduces ops overhead, HIPAA-eligible |
| Monitoring/Logging | AWS CloudWatch, centralized audit log (Amazon S3 + Glacier for long-term retention) | HIPAA-compliant audit trail requirements |
| CI/CD | GitHub Actions, AWS CodeDeploy | Existing team tooling |
| Localization | i18next (React), pre-translated content (English/Spanish) | Multi-language requirement from BRD |

## 5. Proof of Concept (PoC) Scope

**Objective:** Validate FHIR-based real-time integration with Epic for a single pilot clinic, and confirm reminder delivery/confirmation workflow functions reliably end-to-end.

**PoC Duration:** 5 weeks

**In-Scope for PoC:**
- Connect to Epic FHIR sandbox/test environment for one clinic's provider schedules (3 providers).
- Implement basic slot search, booking, and cancellation via FHIR Appointment resource.
- Implement SMS reminder dispatch (single interval: 1 day before) with two-way Y/N confirmation via Twilio.
- Measure EHR API response latency and reliability under simulated booking load (500 concurrent requests).
- Validate that reminder message templates contain no unauthorized PHI (reviewed by Privacy Office).

**PoC Success Criteria:**
- Successful FHIR read/write round-trip for appointment booking with <2 second average response time.
- SMS confirmation reply correctly updates appointment status within 10 seconds of reply.
- Zero PHI compliance issues identified by Privacy Office review of message templates.
- No double-booking incidents observed during 500-concurrent-request load test.

**Out of Scope for PoC:**
- Voice call reminders (Phase 2 of PoC/MVP).
- Waitlist automation.
- Multi-clinic / multi-provider-type scheduling rules.
- Staff dashboard UI (basic API-level testing only).

## 6. Non-Functional Requirements
- **HIPAA Compliance:** All PHI encrypted at rest (AES-256) and in transit (TLS 1.2+); BAAs required and executed with Twilio, SendGrid, and AWS before any PHI processing.
- **Availability:** 99.9% uptime for patient-facing scheduling portal during clinic operating hours (7 AM - 8 PM across time zones served).
- **Performance:** Slot search and booking operations must complete within 2 seconds p95; reminder dispatch must occur within a 15-minute window of the scheduled send time.
- **Accessibility:** WCAG 2.1 AA compliance for all patient-facing interfaces, validated via automated (axe-core) and manual audits.
- **Scalability:** Must support all 22 clinics (~180 providers, ~15,000 appointments/month at full rollout) with headroom for 3x growth.
- **Data Minimization:** SMS/email reminder content limited to appointment date, time, location, and provider name only — no diagnosis, visit reason, or other clinical PHI, per BRD requirement and HIPAA minimum necessary standard.

## 7. Compliance & Security Architecture
- Business Associate Agreements (BAAs) executed with all third-party vendors handling PHI (Twilio, SendGrid, AWS).
- Role-based access control (RBAC) for staff dashboard, aligned with existing clinic staff role definitions in Active Directory.
- All PHI access events logged in an immutable audit trail (who accessed what patient data, when, from where), retained per Meridian's HIPAA retention policy (6 years minimum).
- Annual third-party HIPAA security risk assessment of the new system components.
- Patient consent for SMS/email/voice communication captured and versioned; opt-out mechanism available at any time (reply STOP).

## 8. APIs & Data Contracts

**POST /v1/appointments**
```json
Request: {
  "patientId": "string (FHIR Patient reference)",
  "providerId": "string (FHIR Practitioner reference)",
  "locationId": "string",
  "appointmentTypeId": "string",
  "slotStart": "ISO8601 datetime",
  "slotEnd": "ISO8601 datetime"
}
Response: {
  "appointmentId": "string",
  "status": "booked | pending_confirmation",
  "confirmationChannelsScheduled": ["sms", "email", "voice"]
}
```

**Webhook: POST /v1/notifications/sms-reply** (Twilio inbound webhook)
```json
Request: {
  "from": "string (phone number)",
  "body": "string (Y/N reply)",
  "messageSid": "string"
}
```

## 9. Architecture Decision Records (Key Decisions)
- **ADR-01:** Chose FHIR R4/SMART on FHIR over legacy HL7v2 interfaces for EHR integration, as Epic's actively-supported modern standard with better real-time capability.
- **ADR-02:** Chose Twilio over building a custom SMS/voice gateway due to HIPAA-eligible BAA availability and built-in two-way messaging support.
- **ADR-03:** Chose a local Redis cache of provider availability (refreshed every 60s + event-driven updates) rather than querying Epic FHIR API on every search, to reduce load on EHR and improve patient-facing latency.

## 10. Schedule & Milestones

| Phase | Duration | Deliverable |
|---|---|---|
| Discovery & Requirements | 4 weeks | Finalized requirements, EHR API access confirmed |
| Architecture & Design | 3 weeks | Approved architecture, FHIR integration design |
| PoC (Single Clinic, Epic Sandbox) | 5 weeks | Validated FHIR integration, SMS reminder flow |
| Pilot Clinic Development | 7 weeks | Full pilot clinic feature build (scheduling, reminders, waitlist) |
| Pilot Launch & Validation | 4 weeks | Live pilot at flagship clinic, metrics validated |
| Full Rollout (21 remaining clinics, phased in batches) | 12 weeks | All 22 clinics live |
| **Total** | **~35 weeks (~9 months)** | Aligned with BRD timeline |

## 11. Risks & Technical Mitigations
| Risk | Mitigation |
|---|---|
| Epic FHIR API rate limits or latency issues | Local caching layer, negotiated API rate limits with EHR vendor, async write-back with retry queue |
| Twilio/SendGrid delivery failures | Multi-channel fallback (if SMS fails, escalate to voice call), delivery status monitoring and retry logic |
| PHI leakage in reminder content | Strict message template review process, automated content linting against PHI keyword list before deployment |
| Double-booking during high-concurrency booking windows | Optimistic locking on FHIR Slot resource, conflict-detection with retry/re-search flow for patient |

## 12. Team & Resource Allocation
- 2 Backend Engineers (Node.js/NestJS, FHIR integration)
- 2 Frontend Engineers (React, patient portal + staff dashboard)
- 1 Integration Engineer (Epic FHIR specialist)
- 1 DevOps Engineer (AWS, HIPAA-compliant infrastructure)
- 1 QA Engineer (incl. accessibility testing)
- 1 Compliance Liaison (embedded part-time, Privacy Office)
- 1 Tech Lead / Architect
