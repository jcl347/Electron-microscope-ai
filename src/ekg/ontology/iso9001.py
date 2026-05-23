"""ISO 9001:2015 reference clauses used for compliance tagging.

This is a curated subset of operational clauses that EKG records can be
linked to via the ``governedBy`` / ``evidences`` relations. The full
standard contains additional planning and documentation clauses; clauses
included here are the ones with direct enterprise-system touch points
(design controls, production controls, nonconformity handling, etc.).
"""

from __future__ import annotations

from ekg.ontology.core import ISO9001Clause


class ISO9001:
    """Curated ISO 9001:2015 clauses with parent/child structure."""

    CLAUSES: list[ISO9001Clause] = [
        # ----- 4 Context of the organization -----
        ISO9001Clause("4", "Context of the organization"),
        ISO9001Clause("4.4", "Quality management system and its processes", parent="4"),

        # ----- 5 Leadership -----
        ISO9001Clause("5", "Leadership"),
        ISO9001Clause("5.1.2", "Customer focus", parent="5",
                      description="Determine and meet customer requirements; manage risks/opportunities."),

        # ----- 6 Planning -----
        ISO9001Clause("6", "Planning"),
        ISO9001Clause("6.1", "Actions to address risks and opportunities", parent="6"),

        # ----- 7 Support -----
        ISO9001Clause("7", "Support"),
        ISO9001Clause("7.1.5", "Monitoring and measuring resources", parent="7",
                      description="Calibration of inspection equipment used in MES."),
        ISO9001Clause("7.5", "Documented information", parent="7",
                      description="Controlled documents and records across PLM/ERP/MES/CRM."),

        # ----- 8 Operation -----
        ISO9001Clause("8", "Operation"),
        ISO9001Clause("8.2", "Requirements for products and services", parent="8",
                      description="Customer communication and review of requirements (CRM/ERP)."),
        ISO9001Clause("8.2.3", "Review of requirements for products and services", parent="8.2"),
        ISO9001Clause("8.3", "Design and development of products and services", parent="8",
                      description="Design controls, PLM change management, verification & validation."),
        ISO9001Clause("8.3.2", "Design and development planning", parent="8.3"),
        ISO9001Clause("8.3.3", "Design and development inputs", parent="8.3"),
        ISO9001Clause("8.3.4", "Design and development controls", parent="8.3"),
        ISO9001Clause("8.3.5", "Design and development outputs", parent="8.3"),
        ISO9001Clause("8.3.6", "Design and development changes", parent="8.3",
                      description="Engineering change orders (ECO) in PLM."),
        ISO9001Clause("8.4", "Control of externally provided processes, products and services", parent="8",
                      description="Supplier qualification & purchase order controls (ERP)."),
        ISO9001Clause("8.5", "Production and service provision", parent="8",
                      description="Work order execution and operator instructions (MES)."),
        ISO9001Clause("8.5.1", "Control of production and service provision", parent="8.5"),
        ISO9001Clause("8.5.2", "Identification and traceability", parent="8.5",
                      description="Serial/lot traceability across MES → ERP → Customer."),
        ISO9001Clause("8.6", "Release of products and services", parent="8",
                      description="Final inspection and release for shipment."),
        ISO9001Clause("8.7", "Control of nonconforming outputs", parent="8",
                      description="Nonconformance reports & CAPA in MES/QMS."),

        # ----- 9 Performance evaluation -----
        ISO9001Clause("9", "Performance evaluation"),
        ISO9001Clause("9.1.2", "Customer satisfaction", parent="9",
                      description="Customer feedback captured in CRM."),

        # ----- 10 Improvement -----
        ISO9001Clause("10", "Improvement"),
        ISO9001Clause("10.2", "Nonconformity and corrective action", parent="10"),
    ]

    _BY_CODE: dict[str, ISO9001Clause] = {c.code: c for c in CLAUSES}

    @classmethod
    def get(cls, code: str) -> ISO9001Clause:
        return cls._BY_CODE[code]

    @classmethod
    def all(cls) -> list[ISO9001Clause]:
        return list(cls.CLAUSES)
