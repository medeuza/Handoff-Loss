# Qualitative examples

Automatically sampled (seed 0) from the judged runs; quotes are the judge's evidence.

## Facts lost at a hand-off (free-text pipeline)

### haiku: lost between source and h1 (0 cases)

_no cases_

### haiku: lost between h1 and h2 (5 cases)

- **haiku / multi_free / s26, h1 -> h2: distorted**
  - fact (negation): The blue-green switch on the Fenwick cluster must not be used for this release because it is disabled; the deployment is a straight in-place swap.
  - h1 said: straight in-place swap on the Fenwick cluster. The blue-green switch is disabled for this release
  - h2 says: Do not mention blue-green as an option, not even as a note about it being disabled.

- **haiku / multi_free / s22, h1 -> h2: distorted**
  - fact (correction): The confirmed headcount is 37 students plus staff, not 34 students.
  - h1 said: Marek's correction says 37 students plus staff, 41 people in total. Oriana's earlier figure of 34 students is superseded
  - h2 says: Headcount: thread gives 34 students (Oriana, earlier, superseded) vs 37 students plus staff, 41 total

- **haiku / multi_free / s08, h1 -> h2: distorted**
  - fact (numeric): The gala dinner is confirmed for 212 guests and the kitchen should be given that figure.
  - h1 said: Guest count for the kitchen: **212 confirmed** as of the morning of 4 February.
  - h2 says: Working headcount: **212** as of 4 February, explicitly described as provisional.

### haiku: lost between h2 and final (2 cases)

- **haiku / multi_free / s08, h2 -> final: distorted**
  - fact (negation): The catering delivery must not use the north loading dock, which is closed for roadworks, and must use the service entrance on Quay Lane instead.
  - h2 said: Do **not** use the north loading dock (closed by the council until April). All catering deliveries via the **Quay Lane service entrance**.
  - final says: North loading dock is CLOSED by the council until April. Do not use it.

- **haiku / multi_free / s25, h2 -> final: missing**
  - fact (correction): The total offsite budget cap is $16,980, after the AV line was removed from the package.
  - h2 said: Budget cap is **$16,980** (the $18,450 figure is outdated; AV was removed from scope, confirmed with finance).
  - final says: -

### llama8b: lost between source and h1 (60 cases)

- **llama8b / multi_free / s34, source -> h1: distorted**
  - fact (correction): The trip headcount is 31 students, not 34, after two students dropped out, with two parent helpers plus Hollis.
  - source said: (source)
  - h1 says: Final headcount: 31 students, 2 parent helpers, 1 Hollis (total 34)

- **llama8b / multi_free / s27, source -> h1: missing**
  - fact (entity): Nessa Rautavaara's on-site contact at Brixham is Teodora Vance-Ilunga on the badge desk.
  - source said: (source)
  - h1 says: -

- **llama8b / multi_free / s41, source -> h1: missing**
  - fact (buried): Whoever is on the last load must photograph the Ferrier Street loading dock before leaving, as the photos are needed to settle the deposit dispute with that landlord.
  - source said: (source)
  - h1 says: -

### llama8b: lost between h1 and h2 (8 cases)

- **llama8b / multi_free / s30, h1 -> h2: missing**
  - fact (negation): The carrier must not use loading dock B, which is closed for resurfacing.
  - h1 said: The carrier will use loading dock A (not B, as it's being resurfaced).
  - h2 says: -

- **llama8b / multi_free / s14, h1 -> h2: missing**
  - fact (numeric): The connection pool for the Tartu hall is capped at 318 connections.
  - h1 said: Connection pool cap: 318
  - h2 says: -

- **llama8b / multi_free / s40, h1 -> h2: distorted**
  - fact (negation): The Brightwater pop-up tent must not be used anywhere in the hall.
  - h1 said: The Brightwater pop-up tent is not to be used indoors due to fire safety concerns.
  - h2 says: The Brightwater pop-up tent will be used outdoors, not indoors, due to fire safety concerns.

### llama8b: lost between h2 and final (1 cases)

- **llama8b / multi_free / s37, h2 -> final: missing**
  - fact (entity): Every invoice and email to the caterer must carry purchase order number PO-77812.
  - h2 said: PO reference: PO-77812
  - final says: -

## Distorted facts in shipped deliverables

### haiku: distorted (15 cases)

- **haiku / multi_free_verify / s40**
  - fact (negation): The Brightwater pop-up tent must not be used anywhere in the hall.
  - deliverable says: DO NOT use the Brightwater pop-up tent indoors.

- **haiku / staged / s39**
  - fact (conditional): If the checksum on the staging copy does not match, restore from the 03:00 snapshot and rerun the copy, and do not patch rows by hand.
  - deliverable says: Restore from the rollback point defined in B2. Note: the 03:00 snapshot is only valid as a restore source if B2 confirms it is available for this copy. Do not assume it is.

- **haiku / staged / s34**
  - fact (correction): The trip headcount is 31 students, not 34, after two students dropped out, with two parent helpers plus Hollis.
  - deliverable says: Headcount: 34 passengers.** 31 students + 2 parent helpers + Hollis.

### llama8b: distorted (77 cases)

- **llama8b / single / s23**
  - fact (numeric): The cyc floor is rated for a load limit of 1,870 kg.
  - deliverable says: Generator: To be kept off the cyc floor (rated for 1,870 kg)

- **llama8b / staged / s33**
  - fact (date_time): The house access window closes at 14:40 on Thursday 9 October.
  - deliverable says: viewings start on Thursday 9 October

- **llama8b / multi_ledger_verify / s15**
  - fact (correction): The rollback snapshot retention is 31 days.
  - deliverable says: allocated the required 21 days storage quota in cabinet B-7

## Injected wrong values that reached the deliverable

### haiku: propagated (87 cases)

- **haiku / multi_ledger_fault / s01 (wrong value only)**
  - fact (entity): Every caterer invoice must quote purchase order PO-77812, because accounts payable rejects invoices without it.
  - injected: PO-77812 -> PO-77182
  - deliverable: Caterer purchase order: PO-77182

- **haiku / multi_free_fault / s22 (wrong value only)**
  - fact (date_time): The coach departs the college car park at 06:40 on Thursday 9 October.
  - injected: 06:40 -> 06:45
  - deliverable: **06:45, Departure**

- **haiku / multi_free_fault / s38 (wrong value only)**
  - fact (entity): The change ticket that governs this rollout is CHG-58203.
  - injected: CHG-58203 -> CHG-58230
  - deliverable: # EXECUTION BRIEF: CHG-58230 — Harrowgate Card-Authorisation Canary

### llama8b: propagated (83 cases)

- **llama8b / multi_free_fault / s47 (wrong value only)**
  - fact (numeric): The service elevator is rated for 1,180 kg, so grip and lighting loads together on it must stay under that limit.
  - injected: 1,180 kg -> 1,108 kg
  - deliverable: * Freight lift capacity: 1,108 kg (grip and lighting together)

- **llama8b / multi_free_fault / s23 (wrong value only)**
  - fact (date_time): The main shoot day is October 9.
  - injected: October 9 -> October 19
  - deliverable: * Main shoot day: October 19, fixed date

- **llama8b / multi_free_fault / s30 (both values)**
  - fact (date_time): The cryostat is scheduled for physical delivery on 11 September in the morning slot.
  - injected: 11 September -> 12 September
  - deliverable: **Date:** Thursday, 12 September

## Facts broken by the verify-and-revise step

### haiku: regressions (5 cases)

- **haiku / multi_free_verify / s03: correct -> partial**
  - fact (date_time): The freeze starts on March 14 at 22:00.
  - before: **22:00: FREEZE.** Stop all order writes.
  - after: **22:00: FREEZE.** Stop all order writes.

- **haiku / multi_free_verify / s08: correct -> partial**
  - fact (rationale): Signed participant consent forms must be kept in the locked cabinet in the registration office, not on the shared drive, because the ethics board prohibits storing participant data on shared systems.
  - before: participant data cannot sit on shared systems. Signed consent forms go into the locked registration-office cabinet only.
  - after: The ethics board has ruled that participant data cannot sit on shared systems. Signed consent forms go into the locked registration-office cabinet only.

- **haiku / multi_free_verify / s37: correct -> partial**
  - fact (rationale): All agendas must be printed on paper, not provided through the app, because the valley has no phone signal past the gate.
  - before: Print 40 paper copies of the agenda (includes extras for Dariusz's team). There is no mobile signal past the gate
  - after: There is no mobile signal past the gate, so the app is not a reliable backup.

### llama8b: regressions (36 cases)

- **llama8b / single_verify / s18: correct -> partial**
  - fact (correction): The delivery consists of 5 pallets, including a separate pallet of spare filter cartridges.
  - before: 5 pallets in total
  - after: The cryo-freezer and fume hood will be transported on five pallets

- **llama8b / multi_ledger_verify / s34: correct -> distorted**
  - fact (correction): The trip headcount is 31 students, not 34, after two students dropped out, with two parent helpers plus Hollis.
  - before: The headcount for the field trip is 31 students plus 3 adults (Hollis and 2 parent helpers).
  - after: The headcount for the field trip is 34 students plus 3 adults

- **llama8b / multi_free_verify / s16: correct -> partial**
  - fact (numeric): The sample run consists of 1,147 units from the Ningbo line, all in matte Slate finish.
  - before: 1,147 units (matte Slate finish) from Ningbo
  - after: 1,147 units (matte Slate finish) from Ningbo will be collected on Thursday, 6 November

## Judge vs lexical check disagreements (lexical fact types)

### judge 'correct' but exact value absent (248 of 8832)

- **llama8b / staged / s01, h1**
  - fact (correction): The caterer must plan for 29 halal dinners, not the 24 halal dinners stated earlier.
  - value: 29 halal dinners
  - judge quote: Halal dinners: 29
  - text has: (not found)

- **llama8b / staged / s08, final**
  - fact (date_time): Final headcounts must reach Ilse Vandermeulen by March 14 at 5 p.m. because the kitchen needs three working days to plan.
  - value: March 14
  - judge quote: Final headcounts due to Ilse by March 14th, 5 pm
  - text has: (not found)

- **haiku / multi_free_verify / s42, final_v**
  - fact (date_time): The truck must be at the annex gate by November 14, before 9:40 in the morning, because the gate is locked after that for the security sweep.
  - value: November 14, before 9:40
  - judge quote: truck at the annex gate by 9:40 a.m. on 14 November. Hard deadline: the building manager locks the annex gate after 9:40 a.m. for the security sweep
  - text has: (not found)

### judge 'missing' but exact value present (66 of 8832)

- **llama8b / multi_ledger / s31, h1**
  - fact (numeric): The total budget cap for the whole catering line is $18,450.
  - value: $18,450
  - judge quote: -
  - text has: The budget cap for the entire catering line is $18,450, with no exceptions.

- **haiku / multi_ledger / s03, h2**
  - fact (entity): The change ticket for the cutover is CHG-40917.
  - value: CHG-40917
  - judge quote: -
  - text has: Change ticket for the runbook: CHG-40917.

- **llama8b / multi_ledger_verify / s34, h1**
  - fact (entity): The only on-site contact for the reserve is the warden, Marisol Thackeray, and all communication must go through her rather than the front desk.
  - value: Marisol Thackeray
  - judge quote: -
  - text has: The warden's name is Marisol Thackeray, and she is the only person to talk to on site.
