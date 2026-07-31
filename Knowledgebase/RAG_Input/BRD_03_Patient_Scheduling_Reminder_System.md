# Business Requirements Document (BRD)
## Project: Patient Appointment Scheduling & Automated Reminder System
**Document ID:** BRD-HLTH-2026-007
**Version:** 1.1
**Date:** 2026-01-20
**Prepared by:** Business Analysis Team, Patient Experience Division
**Sponsor:** VP of Patient Experience

---

## 1. Executive Summary
Meridian Health Network operates 22 outpatient clinics with a combined no-show rate of 17%, resulting in an estimated $4.2M in annual lost revenue and reduced access to care for other patients. This project will implement a self-service online appointment scheduling system with automated multi-channel reminders (SMS, email, voice call) to reduce no-shows and streamline scheduling for both patients and staff.

## 2. Business Objectives
- Reduce clinic no-show rate from 17% to under 10% within 12 months.
- Reduce front-desk staff time spent on phone-based scheduling by 30%.
- Increase online self-scheduling adoption to 40% of all appointments within 6 months of launch.
- Improve patient satisfaction scores (CAHPS-related metrics) related to scheduling convenience.

## 3. Business Problem / Opportunity
Currently, appointments are scheduled almost entirely via phone calls to front-desk staff, and reminder calls are made manually by staff for only the next day's appointments, missing an opportunity for earlier reminders that research shows more effectively reduce no-shows. Patient satisfaction surveys consistently cite "difficulty scheduling appointments" as a top-3 complaint across all 22 clinics.

## 4. Scope

### In Scope
- Patient-facing self-service scheduling portal (web and mobile-responsive) integrated with provider calendars across all 22 clinics.
- Automated reminders via SMS, email, and automated voice call at configurable intervals (e.g., 7 days, 2 days, 1 day before appointment).
- Two-way SMS confirmation/cancellation ("Reply Y to confirm, N to cancel").
- Waitlist management to automatically offer cancelled slots to waitlisted patients.
- Integration with existing Electronic Health Record (EHR) system for provider availability and patient demographic data.
- Staff-facing dashboard for managing schedule exceptions, provider time-off, and appointment types.

### Out of Scope
- Telehealth/video visit scheduling (handled by separate existing system).
- Billing and insurance eligibility verification (handled by existing revenue cycle system).
- Prescription refill requests or clinical messaging (handled by existing patient portal).

## 5. Stakeholders
| Role | Name/Group | Responsibility |
|---|---|---|
| Executive Sponsor | VP of Patient Experience | Budget, strategic alignment |
| Product Owner | Director of Ambulatory Operations | Requirements prioritization |
| Compliance/Privacy Officer | HIPAA Privacy Office | Regulatory compliance (HIPAA) |
| Clinical Operations | Clinic Managers (22 sites) | Workflow input, UAT |
| IT/EHR Team | EHR Integration Team | EHR interoperability (Epic/Cerner) |
| Engineering Lead | Digital Health Engineering | Feasibility & delivery |
| Front Desk Staff Representatives | Clinic Staff | UAT, workflow feedback |

## 6. Success Metrics / KPIs
- No-show rate (target: <10% within 12 months)
- Online self-scheduling adoption rate (target: 40% within 6 months)
- Front-desk phone scheduling volume reduction (target: -30%)
- Patient satisfaction score related to scheduling (target: improvement of 15 points)
- Average reminder-related cancellation lead time (enabling better slot re-fill)

## 7. Business Requirements
1. The system shall allow patients to search for and book available appointment slots by provider, location, and appointment type, without staff intervention.
2. The system shall send automated reminders via SMS, email, and voice call at configurable intervals before the appointment.
3. The system shall allow patients to confirm or cancel appointments via a simple SMS reply or a link in the email/SMS reminder.
4. The system shall automatically offer newly cancelled appointment slots to patients on a waitlist, in priority order.
5. The system shall synchronize in real-time (or near real-time) with the existing EHR system's provider schedules to prevent double-booking.
6. The system shall comply with HIPAA requirements regarding transmission and storage of Protected Health Information (PHI), including in SMS/email reminders (which must not contain detailed PHI beyond appointment time/location/provider name).
7. The system shall provide clinic staff a dashboard to view, modify, and manage the digital scheduling queue and exceptions (e.g., provider illness, emergency closures).
8. The system shall support multiple languages (English and Spanish at launch, given patient population demographics).

## 8. Assumptions
- Existing EHR system (Epic) has available APIs (FHIR-based) for provider scheduling and patient demographic data.
- Patients have consented to receive SMS/email communications per existing patient intake consent forms (to be updated as needed).
- Twilio (or equivalent) SMS/voice gateway contracts can be established within budget.

## 9. Constraints
- Must be fully HIPAA-compliant; any vendor (e.g., SMS gateway) must sign a Business Associate Agreement (BAA).
- Must integrate with existing Epic EHR system without requiring changes to core EHR configuration.
- Budget cap: $650,000 for Phase 1 (development + first year operation).
- Timeline: Must launch at flagship clinic (pilot) within 5 months, full 22-clinic rollout within 9 months.
- Must support accessibility standards (WCAG 2.1 AA) for the patient-facing portal.

## 10. Risks
| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| EHR integration complexity/API limitations | High | Medium | Early technical spike with EHR vendor, dedicated integration engineer |
| Patient adoption lower than target | Medium | Medium | In-clinic promotion, staff-assisted onboarding during transition period |
| SMS/PHI compliance violation | High | Low | Strict content templates reviewed by Privacy Office, BAA with SMS vendor |
| Provider schedule sync conflicts (double-booking) | Medium | Medium | Real-time sync with conflict-detection and locking mechanism |

## 11. Budget Estimate
- Total Phase 1 budget: $650,000
  - Engineering & Integration: $400,000
  - SMS/Voice/Email Gateway (annual): $80,000
  - Infrastructure (cloud hosting, HIPAA-compliant): $100,000
  - Contingency: $70,000

## 12. Timeline (High-Level)
- Discovery & Requirements: 4 weeks
- Design & Architecture: 3 weeks
- Development (Pilot clinic): 12 weeks
- Pilot Launch & Validation: 4 weeks
- Full Rollout (remaining 21 clinics, phased): 12 weeks
- **Total: ~9 months**

## 13. Approval
| Name | Role | Signature | Date |
|---|---|---|---|
| | VP Patient Experience | | |
| | Director of Ambulatory Operations | | |
| | HIPAA Privacy Officer | | |
