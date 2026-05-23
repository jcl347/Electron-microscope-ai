# Enterprise Knowledge Graph (EKG)

**A semantic graph database that unifies four enterprise systems — SAP S/4HANA (ERP), PTC Arena (PLM), ToolTrack (MES), and Salesforce (CRM) — and aligns every record with ISO 9001:2015 (Quality Management) and ISO/IEC/IEEE 15288:2023 (Systems Engineering Life Cycle).**

EKG turns four disconnected silos into a single queryable graph so that
engineering, manufacturing, sales, and quality teams can answer
cross-system questions that none of those systems can answer on their
own — and so that auditors can verify ISO compliance from one consistent
source of truth.

```
   ┌────────┐  ┌────────┐  ┌──────────┐  ┌────────────┐
   │ S/4HANA│  │ Arena  │  │ ToolTrack│  │ Salesforce │
   │ (ERP)  │  │ (PLM)  │  │  (MES)   │  │   (CRM)    │
   └───┬────┘  └───┬────┘  └────┬─────┘  └─────┬──────┘
       └───────────┴────────────┴──────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  EKG Federation Engine              │
        │  • Connectors map each schema       │
        │  • Identity resolver merges records │
        │  • ISO 9001 + ISO 15288 nodes seeded│
        └─────────────────────────────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  Typed multi-graph (networkx)       │
        │  + optional RDF / SPARQL view       │
        └─────────────────────────────────────┘
                          │
                          ▼
                Cross-system queries & audits
```

---

## What EKG can do — at a glance

| Capability | Example question it answers |
| --- | --- |
| **Cross-system semantic search** | "Find every record (CRM/ERP/PLM/MES) related to Account `MIT Materials Lab`." |
| **Order-to-cash traceability** | "For Opportunity `0061O001`, show me the sales order, work order, lot produced, inspections performed, and any open NCRs." |
| **Requirement → evidence trace** | "For Requirement `REQ-STK-001` (sub-nm resolution), list every Function, Logical Element, Part, Verification Event, Validation Event, and Certification that fulfils it." |
| **ISO 9001 compliance audit** | "Show all production records that evidence clause 8.5.1 (Control of production), or all change orders that implement 8.3.6 (Design and development changes)." |
| **ISO 15288 lifecycle coverage** | "Which records implement 6.4.9 Verification, 6.4.11 Validation, or 6.3.5 Configuration Management for product `EM-SCOPE-001`?" |
| **Cross-system identity resolution** | "Stitch the Salesforce account, the SAP customer master, and the PLM customer requirement together, even when they use different IDs." |
| **Change-impact analysis** | "ECO-2026-014 affects part `EM-DET-020` — which open sales orders, in-flight work orders, and lots are at risk?" |
| **Process governance** | "Show the Stage-Gate steps for the electron-microscope development program and which ISO 15288 processes each step implements." |
| **Supplier risk view** | "For purchase order `PO-90001`, which downstream sales orders / customers / lots depend on this supplier?" |
| **Non-conformance roll-up** | "List every Non-Conformance (MES NCR + Salesforce Case) and the ISO 10.2 clauses they evidence." |

---

## Core capabilities

### 1. Canonical ontology

EKG defines one vendor-neutral vocabulary. Every connector maps its
native schema into this small set of types, so business logic and
queries never depend on whether the data came from SAP, Arena,
ToolTrack, or Salesforce.

**Entity types** (`ekg.ontology.core.EntityType`):

| Family | Types |
| --- | --- |
| **Systems engineering / product** | `Requirement`, `Function`, `LogicalElement`, `Interface`, `Part`, `Product`, `BillOfMaterials`, `Document`, `ChangeOrder` |
| **Product-development process**   | `ProductDevelopmentProcess`, `ProcessStep`, `GateReview` |
| **Manufacturing & quality**       | `WorkOrder`, `Operation`, `ManufacturingStep`, `Machine`, `Lot`, `Inspection`, `VerificationEvent`, `ValidationEvent`, `CertificationEvent`, `NonConformance` |
| **Commercial / supply**           | `Customer`, `Opportunity`, `SalesOrder`, `PurchaseOrder`, `Supplier`, `Invoice` |
| **Organization**                  | `Person`, `Role`, `Site` |
| **Standards**                     | `ISO9001Clause`, `ISO15288Process` |

**Relation types** (`ekg.ontology.core.RelationType`):

- Structural — `contains`, `partOf`, `revisionOf`, `describedBy`
- MBSE traceability — `realizes`, `allocatedTo`, `satisfies`, `verifies`, `validates`, `certifies`
- Lifecycle — `affects`, `produces`, `consumes`, `scheduledAt`, `performedAt`, `approvedBy`, `ownedBy`, `precedes`
- Commercial — `placedBy`, `fulfills`, `supplies`, `quotes`
- Compliance — `governedBy`, `implements`, `evidences`, `derivedFrom`
- Identity — `sameAs`

### 2. Pluggable connectors

Each source system is a small adapter (`ekg.connectors.*`) that yields
canonical `Node`/`Edge` records. The shipped connectors read JSON
fixtures so the system runs end-to-end out of the box. To go live,
override `extract()` to call the vendor's SDK or REST/OData endpoint:

| Connector | Production endpoint |
| --- | --- |
| `SAPS4HANAConnector` | OData services `API_PRODUCT_SRV`, `API_SALES_ORDER_SRV`, `API_PURCHASEORDER_PROCESS_SRV`, `API_BUSINESS_PARTNER`; CDS view extracts. |
| `PTCArenaConnector`  | Arena REST API (`/items`, `/boms`, `/changes`, `/requirements`). |
| `ToolTrackConnector` | Vendor REST + SQL views over MES tables. |
| `SalesforceConnector`| REST/Bulk API / Salesforce Connect. |

Adding a fifth system (e.g. ServiceNow, Jira, Veeva) is a 100-line task:
subclass `Connector` and emit canonical nodes/edges.

### 3. Cross-system identity resolution

`ekg.mapping.IdentityResolver` runs a configurable set of rules after
all connectors have loaded and writes typed `sameAs` edges between
equivalent records across systems. Default rules:

1. **Explicit external ID** — `Salesforce.Account.ERP_Customer_Id__c` ↔ `SAP.KNA1.KUNNR`.
2. **Shared part-number scheme** — `Arena.item.number` ↔ `SAP.MARA.MATNR`.
3. **Name fallback** — equal part names where no external ID is present.

Custom rules plug in with `IdentityResolver(rules=[...])`.

### 4. ISO 9001 + ISO 15288 alignment

Both standards are first-class nodes in the graph. Records carry
`implements` / `evidences` edges directly to clauses and processes, so
compliance state is queryable instead of being a spreadsheet.

**ISO 9001:2015 clauses covered** (a curated, operationally-meaningful subset):
4.4 QMS processes, 5.1.2 Customer focus, 6.1 Risk, 7.1.5 Monitoring &
measuring resources, 7.5 Documented information, 8.2/8.2.3
Requirements, 8.3.x Design & development controls, 8.3.6 Design
changes, 8.4 Externally provided processes, 8.5.1 Control of
production, 8.5.2 Identification & traceability, 8.6 Release of
products, 8.7 Control of nonconforming outputs, 9.1.2 Customer
satisfaction, 10.2 Nonconformity & corrective action.

**ISO/IEC/IEEE 15288:2023 processes covered:**
- *Agreement* — 6.1.1 Acquisition, 6.1.2 Supply.
- *Organizational Project-Enabling* — 6.2.1–6.2.6 (lifecycle model, infrastructure, portfolio, HR, quality, knowledge).
- *Technical Management* — 6.3.1–6.3.8 (planning, assessment, decision, risk, configuration, info, measurement, QA).
- *Technical* — 6.4.1 Business/Mission Analysis through 6.4.14 Disposal (covering Requirements, Architecture, Design, Implementation, Integration, Verification, Validation, Transition, Operation, Maintenance, Disposal).

### 5. Query interface

`ekg.graph.GraphQuery` (and the federation engine that wraps it)
provides traversal helpers tuned to enterprise questions:

- `find_by_native_id(system, type, id)` — lookup by source key.
- `traverse(uid, max_depth, allow)` — typed BFS for blast-radius / impact analysis.
- `path(src, dst, max_depth)` — shortest typed path between any two nodes.
- `compliance_evidence(clause_or_process_uid)` — every record evidencing a standard.
- `trace_requirement_to_evidence(req_uid)` — bucketed view: functions → logical elements → parts → verification → validation → certifications.

For users that prefer SPARQL, `GraphStore.to_rdf()` materializes the
graph as an `rdflib.Graph` under the `https://ekg.enterprise/ontology#`
namespace.

### 6. Compliance reporting

`FederationEngine.compliance_report()` produces an evidence map: for
every ISO clause or process, which EKG records back it up. This is the
artifact auditors actually want.

### 7. CLI

```bash
python -m ekg.cli stats                                    # node/edge counts
python -m ekg.cli compliance                               # ISO evidence map
python -m ekg.cli trace arena:Requirement:REQ-STK-001      # requirement traceability
python -m ekg.cli neighbors sap:SalesOrder:SO-50001        # one-hop neighbours
python -m ekg.cli export graph.json                        # full graph dump
```

### 8. Storage portability

The graph is backed by `networkx.MultiDiGraph` in-process for instant
startup. The same `GraphStore` API can be reimplemented over Neo4j,
Memgraph, Amazon Neptune, or any other property-graph backend — only
~10 methods to override. Optional dependency `neo4j` is declared in
`pyproject.toml` under `[project.optional-dependencies] neo4j`.

---

## Quick start

```bash
pip install -e ".[dev]"

python examples/demo.py                # rich tables of cross-system queries
python -m ekg.cli stats
python -m ekg.cli compliance
pytest -q                              # 39 tests, all green
```

### Python usage

```python
from ekg.connectors import (
    SAPS4HANAConnector, PTCArenaConnector,
    ToolTrackConnector, SalesforceConnector,
)
from ekg.federation.engine import FederationEngine
from ekg.ontology.core import EKG, EntityType

engine = FederationEngine([
    SAPS4HANAConnector(),
    PTCArenaConnector(),
    ToolTrackConnector(),
    SalesforceConnector(),
])
engine.build()                         # 147 nodes / 171 edges on the shipped data

# 1. CRM opportunity → MES work order
opp = EKG.uid(EKG.SALESFORCE, EntityType.OPPORTUNITY, "0061O001")
wo  = EKG.uid(EKG.TOOLTRACK, EntityType.WORK_ORDER, "WO-30001")
print(engine.query.path(opp, wo))

# 2. Compliance evidence
for n in engine.query.compliance_evidence("iso9001:Clause:8.5.1"):
    print(n.source_system, n.uid, n.name)

# 3. Requirement traceability
buckets = engine.query.trace_requirement_to_evidence(
    EKG.uid(EKG.ARENA, EntityType.REQUIREMENT, "REQ-STK-001")
)
for bucket, nodes in buckets.items():
    print(bucket, [n.name for n in nodes])
```

---

## Shipped synthetic dataset

`data/samples/` is a coordinated, plausible dataset built around a
single product family — a benchtop electron microscope — that flows
end-to-end across all four systems:

- **CRM** — 3 accounts, 2 contacts, 3 opportunities (incl. `0061O001`
  "MIT — Tier-3 Electron Microscope"), 2 customer support cases.
- **ERP** — 6 materials (incl. `EM-SCOPE-001`), 2 customers, 2
  suppliers, 2 sales orders, 2 purchase orders, 2 plants.
- **PLM** — 5 items (1 Product + 4 Parts), full BOM, 2 ECOs, 5
  requirements (stakeholder + system), 4 functions, 3 logical elements,
  a 7-step Stage-Gate development process, 3 gate reviews, 3
  verification events, 1 validation event, 2 certification events (CE
  marking + ISO 9001 product registration).
- **MES** — 4 machines, 2 work orders, 8 manufacturing steps, 2 lots,
  4 inspections (incl. a Fail), 1 non-conformance.
- **ISO standards** — 21 ISO 9001 clauses + 28 ISO 15288 processes
  seeded as nodes, with realistic `implements` / `evidences` edges.

Total: ~147 nodes, ~171 edges. Every node type listed in the design
brief is populated; every ISO clause that has matching records carries
evidence.

---

## Tests

```bash
pytest -q     # 39 tests, runs in <1 s
```

| File | What it covers |
| --- | --- |
| `tests/test_ontology.py`            | Every required entity & relation type exists; ISO 9001 & 15288 reference data is sane. |
| `tests/test_graph_store.py`         | Upsert/merge semantics, edge integrity, filtered queries, JSON round-trip, RDF view. |
| `tests/test_connectors.py`          | Each connector emits the right node types, edge types, and ISO tags. |
| `tests/test_identity_resolution.py` | Resolver writes `sameAs` edges and is idempotent. |
| `tests/test_federation.py`          | End-to-end: standards seeded, four systems loaded, cross-system paths reachable, ISO evidence populated, requirement traceability works. |
| `tests/test_synthetic_dataset.py`   | Every node type the design brief named is populated by the shipped fixtures. |

---

## Project layout

```
src/ekg/
├── ontology/        canonical entity/relation types + ISO 9001 & 15288
├── graph/           in-memory store (networkx) + traversal helpers + RDF export
├── connectors/      SAP, Arena, ToolTrack, Salesforce adapters
├── mapping/         cross-system identity resolution rules
├── federation/      end-to-end engine (seed + ingest + resolve + query)
└── cli.py           Typer/Rich CLI: stats, compliance, trace, neighbors, export

data/samples/        coordinated synthetic dataset (the electron-microscope program)
examples/demo.py     end-to-end demo with rich tables
tests/               39 unit & integration tests
```

---

## Roadmap / extension points

- **Live ingestion** — replace JSON fixtures with vendor SDK calls; the
  rest of the stack does not change.
- **Streaming updates** — wrap each connector with a CDC listener
  (e.g. SAP Event Mesh, Salesforce CDC, Arena Webhooks) and call
  `store.upsert_node` / `add_edge` on each event.
- **Neo4j / Memgraph backend** — implement `GraphStore`'s surface against
  the target driver; the optional `neo4j` extra is already declared.
- **LLM / RAG layer** — the typed graph is a natural retrieval substrate
  for grounded answers over enterprise data.
- **Custom resolution rules** — add domain-specific match rules (e.g.
  GS1-128, IEC 61360 part classification) to `IdentityResolver`.
