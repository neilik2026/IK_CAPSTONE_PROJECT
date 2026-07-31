# Business Requirements Document (BRD)
## Project: Real-Time Inventory & Materials Management System
**Document ID:** BRD-MFG-2026-031
**Version:** 1.0
**Date:** 2026-05-18
**Prepared by:** Business Analysis Team, Manufacturing Operations
**Sponsor:** VP of Manufacturing Operations

---

## 1. Executive Summary
Apex Industrial Manufacturing operates 6 production plants manufacturing precision metal components for the automotive and aerospace sectors. Inventory across raw materials, work-in-progress (WIP), and finished goods is currently tracked using a combination of spreadsheets, manual cycle counts, and a legacy 15-year-old inventory module within the ERP system that lacks real-time visibility. This project will implement a real-time inventory and materials management system integrated with shop-floor equipment (barcode/RFID scanning, IoT sensors) to provide accurate, real-time inventory visibility across all plants, reduce stockouts and excess inventory, and support just-in-time (JIT) production planning.

## 2. Business Objectives
- Reduce raw material stockout incidents (which halt production lines) by 80% within 12 months.
- Reduce excess/obsolete inventory carrying costs by 25% through improved demand-driven replenishment.
- Improve inventory record accuracy from current ~82% (per quarterly cycle counts) to 98%+.
- Reduce time spent on manual cycle counting by 60% through automated RFID/barcode-based tracking.
- Enable real-time cross-plant inventory visibility to support inventory transfers instead of redundant purchasing.

## 3. Business Problem / Opportunity
Production line stoppages due to raw material stockouts occurred 47 times in the past 12 months across all plants, at an average cost of $18,000 per incident in lost production time and expedited shipping fees, totaling approximately $846,000 annually. Simultaneously, excess/obsolete inventory across the 6 plants is currently valued at $3.2M, tying up working capital. Plant managers report that the current ERP inventory module only reflects transactions batch-processed overnight, meaning shop-floor staff frequently operate on inventory data that is 12-24 hours stale. There is also no cross-plant visibility — Plant 3 recently placed an emergency order for a raw material that Plant 5, located 40 miles away, had 3,000 units of in excess stock.

## 4. Scope

### In Scope
- Real-time inventory tracking of raw materials, WIP, and finished goods across all 6 manufacturing plants.
- Barcode and RFID-based scanning at key transaction points: receiving, raw material issue to production, WIP transfer between work centers, finished goods completion, and shipping.
- Integration with existing ERP system (SAP S/4HANA) for master data (materials, bills of materials, purchase orders) and financial inventory valuation.
- Automated low-stock alerts and reorder point calculations based on consumption rate and lead time.
- Cross-plant inventory visibility dashboard to support inventory transfer decisions before new procurement.
- Mobile handheld scanner application for shop-floor staff (receiving, put-away, picking, cycle counting).
- Integration with IoT-enabled storage (smart shelving/bin sensors) for select high-value or high-turnover raw materials, in 2 pilot plants.
- Reporting and analytics dashboard for inventory KPIs (turnover, accuracy, aging, carrying cost).

### Out of Scope
- Full ERP replacement (SAP S/4HANA remains the system of record for financials and procurement).
- Supplier-facing portal for direct supplier inventory visibility (potential future phase).
- Production scheduling / MRP logic changes (handled by existing SAP MRP module).
- Quality management/inspection tracking (handled by existing separate QMS).

## 5. Stakeholders
| Role | Name/Group | Responsibility |
|---|---|---|
| Executive Sponsor | VP of Manufacturing Operations | Budget, strategic alignment |
| Product Owner | Director of Supply Chain | Requirements prioritization |
| Plant Managers (6 plants) | Plant Operations Leadership | Workflow input, UAT, rollout coordination |
| IT/ERP Team | SAP Basis & Integration Team | ERP integration feasibility |
| Engineering Lead | Manufacturing Systems Engineering | Feasibility & delivery |
| Shop Floor Staff Representatives | Production & Warehouse Staff | UAT, usability feedback on handheld scanning workflows |
| Finance | Cost Accounting Team | Inventory valuation accuracy requirements |
| Procurement | Strategic Sourcing Team | Reorder point and supplier lead-time input |

## 6. Success Metrics / KPIs
- Raw material stockout incidents (target: -80% within 12 months)
- Excess/obsolete inventory value (target: -25%, approx. $800K reduction)
- Inventory record accuracy (target: 98%+, up from ~82%)
- Cycle counting labor hours (target: -60%)
- Cross-plant transfer transactions initiated via the new system (tracked as adoption indicator)
- Inventory carrying cost as % of total inventory value (target: measurable reduction quarter-over-quarter)

## 7. Business Requirements
1. The system shall provide real-time (not batch/overnight) visibility into raw material, WIP, and finished goods inventory levels across all 6 plants.
2. The system shall support barcode and RFID scanning at receiving, production issue, WIP transfer, completion, and shipping transaction points.
3. The system shall integrate with the existing SAP S/4HANA ERP system for material master data, bills of materials, purchase order data, and to post inventory movements back for financial valuation.
4. The system shall automatically calculate reorder points and generate low-stock alerts based on historical consumption rate, current on-hand quantity, and supplier lead time.
5. The system shall provide a cross-plant inventory visibility dashboard allowing procurement and plant managers to identify and initiate inter-plant transfers before placing new purchase orders.
6. The system shall provide a mobile handheld scanning application usable by shop-floor and warehouse staff for receiving, put-away, picking, and cycle counting, functioning in a warehouse environment (including areas with limited Wi-Fi connectivity, requiring offline scan queuing with sync-on-reconnect).
7. The system shall integrate with IoT smart-shelf/bin-level sensors for automated quantity tracking of select high-value raw materials at 2 pilot plants.
8. The system shall provide inventory KPI reporting (turnover ratio, aging analysis, carrying cost, accuracy trend) accessible to plant managers, supply chain, and finance stakeholders.
9. The system shall maintain a complete audit trail of all inventory transactions (who, what, when, from/to location) for internal audit and traceability purposes (relevant to aerospace/automotive quality certifications such as AS9100/IATF 16949).

## 8. Assumptions
- Existing SAP S/4HANA system has available APIs (OData/BAPI) for material master and inventory movement integration.
- All 6 plants have existing Wi-Fi infrastructure in at least primary warehouse/production areas sufficient to support handheld scanner connectivity (with offline fallback where coverage is incomplete).
- Barcode labeling standards can be applied to existing raw material packaging and WIP containers without significant process disruption.
- Budget for RFID hardware (smart shelving/bin sensors) is limited to 2 pilot plants in Phase 1, with potential expansion in a future phase based on ROI validation.

## 9. Constraints
- Must integrate with existing SAP S/4HANA ERP without requiring core ERP configuration changes or a parallel system of record for inventory valuation (SAP remains financial source of truth).
- Must comply with aerospace/automotive traceability requirements (AS9100, IATF 16949) requiring full lot/batch traceability of raw materials through to finished goods.
- Budget cap: $980,000 for Phase 1 (all 6 plants for barcode/scanning rollout; 2 plants for IoT sensor pilot).
- Timeline: Full rollout across all 6 plants must be complete within 8 months to align with the fiscal year-end inventory audit cycle.
- Handheld devices and scanning workflows must function reliably in industrial environments (dust, temperature extremes, drop resistance) typical of manufacturing floors.

## 10. Risks
| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| SAP integration complexity/API limitations | High | Medium | Early technical spike with SAP Basis team, dedicated integration engineer, use of standard SAP OData services where possible |
| Shop-floor staff resistance to new scanning workflows | Medium | Medium | Early involvement of staff representatives in UAT, on-site training, phased plant rollout with lessons-learned incorporated |
| Wi-Fi connectivity gaps in warehouse/production areas | Medium | High | Offline scan queuing with automatic sync, targeted Wi-Fi infrastructure upgrades at known dead zones |
| Data migration/reconciliation errors during cutover from legacy inventory tracking | High | Medium | Parallel-run period per plant, reconciliation checklists, phased plant-by-plant cutover rather than big-bang |
| IoT sensor hardware reliability in industrial environment | Medium | Medium | Pilot-first approach at 2 plants before wider investment, vendor SLA for hardware support |

## 11. Budget Estimate
- Total Phase 1 budget: $980,000
  - Software Development & Integration: $520,000
  - Barcode/RFID Hardware (scanners, handhelds, printers — all 6 plants): $210,000
  - IoT Smart-Shelf Sensors (2 pilot plants): $120,000
  - Training & Change Management: $60,000
  - Contingency: $70,000

## 12. Timeline (High-Level)
- Discovery & Requirements (incl. SAP integration assessment): 5 weeks
- Design & Architecture: 3 weeks
- Development (Core inventory tracking + SAP integration): 12 weeks
- Pilot Plant Rollout (1 plant, incl. IoT sensor pilot): 5 weeks
- Pilot Validation & Refinement: 3 weeks
- Phased Rollout (remaining 5 plants, ~2 plants per wave): 8 weeks
- **Total: ~8 months**

## 13. Approval
| Name | Role | Signature | Date |
|---|---|---|---|
| | VP Manufacturing Operations | | |
| | Director of Supply Chain | | |
| | Director of IT / SAP Systems | | |
