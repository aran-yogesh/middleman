"""Seed a demo user + parsed policy + an open claim so demos start fast.

Run: python -m scripts.seed
Idempotent: re-running updates the same demo user by email.
"""

import uuid

from app.database import SessionLocal
from app.models import Claim, Policy, User
from app.models.enums import ClaimState

DEMO_EMAIL = "dana@example.com"


def seed() -> None:
    """Creates (or refreshes) the demo user, policy, and an intake claim."""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == DEMO_EMAIL).first()
        if not user:
            user = User(name="Dana Cruz", email=DEMO_EMAIL, phone="+15551112222")
            db.add(user)
            db.flush()

        policy = db.query(Policy).filter(Policy.user_id == user.id).first()
        if not policy:
            policy = Policy(user_id=user.id)
            db.add(policy)
        policy.policy_number = "ACME-12345"
        policy.provider_name = "Acme Insurance"
        policy.provider_phone = "+18005551234"
        policy.coverage_details = {"collision": 5000, "deductible": 500}
        db.flush()

        claim = Claim(
            user_id=user.id,
            policy_id=policy.id,
            thread_id=f"claim-{uuid.uuid4().hex}",
            state=ClaimState.INTAKE,
            incident_summary="Rear-ended at a stoplight on 2026-07-01; bumper and tow costs.",
        )
        db.add(claim)
        db.commit()

        print(f"Seeded user #{user.id} ({user.email})")
        print(f"  policy #{policy.id}  {policy.policy_number}  {policy.provider_name}")
        print(f"  claim  #{claim.id}  thread={claim.thread_id}  state={claim.state.value}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
