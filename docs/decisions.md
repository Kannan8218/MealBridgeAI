\# MealBridge AI - Architecture Decisions



\## ADR-001: Independent Development



\- Date: 2026-12-21

\- Status: Accepted

\- Decision: Develop MealBridge AI independently for

&#x20; the Twilio Voice AI Hackathon.

\- Participation: Individual.

\- Constraint: No BlockWill or employer-owned code.



\## ADR-002: Backend



\- Status: Accepted

\- Decision: Python 3.13 with FastAPI.



\## ADR-003: Voice AI



\- Status: Proposed

\- Decision: Twilio for voice communication and

&#x20; Google Gemini for conversational AI.



\## ADR-004: Database



\- Status: Proposed

\- Decision: PostgreSQL with SQLAlchemy and Alembic.



\## ADR-005: Security



\- Status: Accepted

\- Decision: Keep credentials, API keys, recovery codes

&#x20; and authentication tokens outside Git.



\## ADR-006: Dependency Management



\- Status: Accepted

\- Decision: Maintain pinned dependencies using

&#x20; requirements.txt and validate using pip check.



\## ADR-007: Testing



\- Status: Accepted

\- Decision: Use Pytest and Pytest Asyncio.

