"""ISO/IEC/IEEE 15288 reference processes used for lifecycle tagging.

15288 organizes systems-engineering work into four process groups:
Agreement, Organizational Project-Enabling, Technical Management, and
Technical. EKG records (PLM requirements, ERP purchase orders, MES work
orders, CRM opportunities) are linked to these processes via
``implements`` and ``evidences`` so that compliance and lifecycle
traceability queries can be answered from a single graph.
"""

from __future__ import annotations

from ekg.ontology.core import ISO15288Process


class ISO15288:
    """Curated ISO/IEC/IEEE 15288:2023 processes with group classification."""

    PROCESSES: list[ISO15288Process] = [
        # ----- 6.1 Agreement Processes -----
        ISO15288Process("6.1.1", "Acquisition", "Agreement",
                        "Obtain a product/service from a supplier (PO in ERP)."),
        ISO15288Process("6.1.2", "Supply", "Agreement",
                        "Provide a product/service to an acquirer (Sales Order in ERP, Opportunity in CRM)."),

        # ----- 6.2 Organizational Project-Enabling Processes -----
        ISO15288Process("6.2.1", "Life Cycle Model Management", "Organizational"),
        ISO15288Process("6.2.2", "Infrastructure Management", "Organizational"),
        ISO15288Process("6.2.3", "Portfolio Management", "Organizational"),
        ISO15288Process("6.2.4", "Human Resource Management", "Organizational"),
        ISO15288Process("6.2.5", "Quality Management", "Organizational",
                        "Bridges to ISO 9001 clause 9."),
        ISO15288Process("6.2.6", "Knowledge Management", "Organizational"),

        # ----- 6.3 Technical Management Processes -----
        ISO15288Process("6.3.1", "Project Planning", "Technical Management"),
        ISO15288Process("6.3.2", "Project Assessment and Control", "Technical Management"),
        ISO15288Process("6.3.3", "Decision Management", "Technical Management"),
        ISO15288Process("6.3.4", "Risk Management", "Technical Management"),
        ISO15288Process("6.3.5", "Configuration Management", "Technical Management",
                        "PLM baselines and change control."),
        ISO15288Process("6.3.6", "Information Management", "Technical Management"),
        ISO15288Process("6.3.7", "Measurement", "Technical Management"),
        ISO15288Process("6.3.8", "Quality Assurance", "Technical Management"),

        # ----- 6.4 Technical Processes -----
        ISO15288Process("6.4.1", "Business or Mission Analysis", "Technical",
                        "Captured in CRM opportunities and strategy artifacts."),
        ISO15288Process("6.4.2", "Stakeholder Needs and Requirements Definition", "Technical",
                        "Customer requirements in CRM/PLM."),
        ISO15288Process("6.4.3", "System Requirements Definition", "Technical",
                        "Engineering requirements in PLM."),
        ISO15288Process("6.4.4", "Architecture Definition", "Technical"),
        ISO15288Process("6.4.5", "Design Definition", "Technical",
                        "Detailed design output in PLM."),
        ISO15288Process("6.4.6", "System Analysis", "Technical"),
        ISO15288Process("6.4.7", "Implementation", "Technical",
                        "Production work orders in MES, procurement in ERP."),
        ISO15288Process("6.4.8", "Integration", "Technical"),
        ISO15288Process("6.4.9", "Verification", "Technical",
                        "MES inspection records and quality data."),
        ISO15288Process("6.4.10", "Transition", "Technical"),
        ISO15288Process("6.4.11", "Validation", "Technical",
                        "Customer acceptance and field validation."),
        ISO15288Process("6.4.12", "Operation", "Technical"),
        ISO15288Process("6.4.13", "Maintenance", "Technical"),
        ISO15288Process("6.4.14", "Disposal", "Technical"),
    ]

    _BY_CODE: dict[str, ISO15288Process] = {p.code: p for p in PROCESSES}

    @classmethod
    def get(cls, code: str) -> ISO15288Process:
        return cls._BY_CODE[code]

    @classmethod
    def all(cls) -> list[ISO15288Process]:
        return list(cls.PROCESSES)

    @classmethod
    def by_group(cls, group: str) -> list[ISO15288Process]:
        return [p for p in cls.PROCESSES if p.group == group]
