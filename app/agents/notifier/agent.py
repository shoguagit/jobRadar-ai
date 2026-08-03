import json
import resend
from anthropic import AsyncAnthropic
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.db.models import JobScore, User
from app.core.config import settings
import structlog

logger = structlog.get_logger()

client = AsyncAnthropic(api_key=settings.anthropic_api_key)


async def generate_email_digest(matches: list[dict], user_name: str) -> str:
    """
    Usa Claude para generar un resumen ejecutivo del digest en HTML.
    """
    matches_text = "\n".join([
        f"- {m['title']} en {m['company']} (score: {m['score']:.0%}): {m['highlights']}"
        for m in matches[:5]
    ])

    response = await client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1500,
        messages=[{
            "role": "user",
            "content": f"""Genera un email HTML profesional y conciso de resumen de ofertas de trabajo para {user_name}.

Ofertas encontradas:
{matches_text}

El email debe:
- Tener un header con "JobRadar AI — Tu digest diario"
- Listar cada oferta con título, empresa y por qué es un buen match
- Usar colores sobrios (azul oscuro #1a365d, blanco, gris claro)
- Ser mobile-friendly
- Terminar con un footer con "Powered by JobRadar AI"
- Responder SOLO con el HTML, sin explicaciones adicionales"""
        }]
    )

    return response.content[0].text


async def run_notifier_agent(
    db: AsyncSession,
    user: User,
    min_score: float = 0.6,
) -> dict:
    """
    Busca matches no notificados, genera digest y envía email.
    """
    # buscar scores altos no notificados
    result = await db.execute(
        select(JobScore)
        .options(selectinload(JobScore.job_offer))
        .where(JobScore.user_id == user.id)
        .where(JobScore.score >= min_score)
        .where(JobScore.notified == False)
        .order_by(JobScore.score.desc())
        .limit(10)
    )
    scores = result.scalars().all()

    if not scores:
        logger.info("notifier_no_matches", user_id=user.id)
        return {"sent": False, "reason": "No hay matches nuevos para notificar"}

    # preparar datos para el email
    matches = []
    for s in scores:
        reasons = json.loads(s.match_reasons) if s.match_reasons else {}
        matches.append({
            "title": s.job_offer.title,
            "company": s.job_offer.company or "N/A",
            "location": s.job_offer.location or "N/A",
            "score": s.score,
            "url": s.job_offer.url or "#",
            "highlights": reasons.get("highlights", ""),
            "reasons": reasons.get("reasons", []),
        })

    logger.info("notifier_generating_digest", user_id=user.id, matches=len(matches))

    # generar HTML con Claude
    user_name = user.full_name or user.email
    html_content = await generate_email_digest(matches, user_name)

    # enviar email con Resend
    if settings.resend_api_key:
        try:
            resend.api_key = settings.resend_api_key
            email_response = resend.Emails.send({
                "from": f"{settings.email_from_name} <{settings.email_from}>",
                "to": [user.email],
                "subject": f"JobRadar AI — {len(matches)} nuevas ofertas para ti",
                "html": html_content,
            })
            logger.info("email_sent", user_id=user.id, email_id=email_response.get("id"))
            email_sent = True
        except Exception as e:
            logger.error("email_error", error=str(e))
            email_sent = False
    else:
        logger.warning("resend_not_configured")
        email_sent = False

    # marcar como notificados
    for s in scores:
        s.notified = True
    await db.flush()

    return {
        "sent": email_sent,
        "matches_count": len(matches),
        "top_match": matches[0]["title"] if matches else None,
        "html_preview": html_content[:500],
    }