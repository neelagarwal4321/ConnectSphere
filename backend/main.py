from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select

from .database import create_db_and_tables, get_session, User, Contact, Campaign, OutreachDraft
from . import schemas
from .deps import (
    get_opportunity_agent,
    get_context_agent,
    get_outreach_agent,
    get_compliance_agent,
    get_event_recommender,
    get_contact_store,
)

from agents.opportunity_detection import OpportunityDetectionAgent
from agents.context_retrieval import ContextRetrievalAgent
from agents.outreach_generation import OutreachGenerationAgent
from agents.event_recommender import EventRecommenderAgent
from agents.privacy_compliance import PrivacyComplianceAgent

app = FastAPI(title="ConnectSphere API", version="0.1.0")


@app.on_event("startup")
def on_startup():
    create_db_and_tables()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/users", response_model=int)
def create_user(name: str, email: str, session: Session = Depends(get_session)):
    user = User(name=name, email=email)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user.id


@app.post("/api/contacts/import", response_model=int)
def import_contacts(
    payload: schemas.ContactImportRequest,
    session: Session = Depends(get_session),
):
    for c in payload.contacts:
        contact = Contact(
            user_id=payload.user_id,
            name=c.name,
            email=c.email,
            headline=c.headline,
            company=c.company,
            location=c.location,
            notes=c.notes,
        )
        session.add(contact)
    session.commit()
    return len(payload.contacts)


@app.post("/api/campaigns", response_model=schemas.CampaignOut)
def create_campaign(
    payload: schemas.CampaignCreate,
    session: Session = Depends(get_session),
):
    campaign = Campaign(
        user_id=payload.user_id,
        name=payload.name,
        goal_text=payload.goal_text,
    )
    session.add(campaign)
    session.commit()
    session.refresh(campaign)
    return campaign


@app.get("/api/campaigns/{campaign_id}/opportunities", response_model=list[schemas.OpportunityOut])
def get_opportunities(
    campaign_id: int,
    session: Session = Depends(get_session),
    contact_store=Depends(get_contact_store),
    agent: OpportunityDetectionAgent = Depends(get_opportunity_agent),
):
    campaign = session.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    contacts = contact_store.list_contacts_for_user(campaign.user_id)
    # Assuming your agent exposes rank_contacts(user_goal, contacts)
    ranked = agent.rank_contacts(goal_text=campaign.goal_text, contacts=contacts)

    return [
        schemas.OpportunityOut(
            contact_id=int(r.contact_id),
            contact_name=r.contact_name,
            score=r.total_score,
            reasons=[r.explanation] if isinstance(r.explanation, str) else r.evidence,
        )
        for r in ranked
    ]


@app.post("/api/outreach/generate", response_model=schemas.OutreachPlanOut)
def generate_outreach(
    payload: schemas.OutreachGenerateRequest,
    session: Session = Depends(get_session),
    context_agent: ContextRetrievalAgent = Depends(get_context_agent),
    outreach_agent: OutreachGenerationAgent = Depends(get_outreach_agent),
    compliance_agent: PrivacyComplianceAgent = Depends(get_compliance_agent),
):
    campaign = session.get(Campaign, payload.campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    ctx = context_agent.retrieve(
        user_id=str(payload.user_id),
        contact_id=str(payload.contact_id),
        goal_text=campaign.goal_text,
    )
    plan = outreach_agent.generate_outreach(ctx=ctx, tone=payload.tone)

    # Run compliance check on primary variant body
    compliance = compliance_agent.check(plan.primary_variant.body)
    if not compliance.is_compliant:
        raise HTTPException(
            status_code=400,
            detail=f"Compliance issues: {[i.message for i in compliance.issues]}",
        )

    # Persist drafts
    for variant_name, variant in [
        ("short", plan.primary_variant),
        ("long", plan.alternate_variant),
    ]:
        d = OutreachDraft(
            user_id=payload.user_id,
            contact_id=payload.contact_id,
            campaign_id=payload.campaign_id,
            variant=variant_name,
            subject=variant.subject,
            body=variant.body,
        )
        session.add(d)
    session.commit()

    return schemas.OutreachPlanOut(
        primary_variant=schemas.OutreachVariantOut(
            subject=plan.primary_variant.subject,
            body=plan.primary_variant.body,
            style=plan.primary_variant.style,
        ),
        alternate_variant=schemas.OutreachVariantOut(
            subject=plan.alternate_variant.subject,
            body=plan.alternate_variant.body,
            style=plan.alternate_variant.style,
        ),
        confidence=plan.confidence,
    )


@app.post("/api/events/recommend", response_model=list[schemas.EventOut])
def recommend_events(
    payload: schemas.EventRecommendRequest,
    contact_store=Depends(get_contact_store),
    agent: EventRecommenderAgent = Depends(get_event_recommender),
):
    user_profile = contact_store.get_user_profile(payload.user_id)
    date_range = {"start": payload.start, "end": payload.end}
    recs = agent.recommend(user_profile=user_profile, date_range=date_range, top_k=payload.top_k)

    return [
        schemas.EventOut(
            id=r.event.id,
            title=r.event.title,
            description=r.event.description,
            location=r.event.location,
            expected_value=r.expected_value,
        )
        for r in recs
    ]
