"""
Background tasks executed via FastAPI's BackgroundTasks (no Celery / worker required).

Each function is a self-contained async coroutine that opens its own database
session so it can safely run *after* the HTTP response has been returned. They are
scheduled from the service layer through `BackgroundTasks.add_task(...)`.
"""
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings

logger = logging.getLogger("background_tasks")


def _session_factory():
    """Create a short-lived engine + session factory dedicated to a background job."""
    engine = create_async_engine(settings.DATABASE_URL)
    session_maker = async_sessionmaker(bind=engine, expire_on_commit=False)
    return engine, session_maker


async def send_notification_task(user_id: int, title: str, message: str) -> None:
    """
    Persist an in-app notification (and act as the hook for future web-push delivery).

    Runs in the background so the request that triggered it is never blocked.
    """
    logger.info(f"Triggering background notification for User {user_id}: {title}")

    from app.models.notification import Notification

    engine, session_maker = _session_factory()
    try:
        async with session_maker() as session:
            session.add(Notification(user_id=user_id, title=title, message=message))
            await session.commit()
        logger.info(f"Successfully processed background notification for User {user_id}")
    except Exception:  # pragma: no cover - defensive, background jobs must not crash the app
        logger.exception(f"Failed to process background notification for User {user_id}")
    finally:
        await engine.dispose()


async def process_report_ai_task(report_id: int) -> None:
    """
    Lightweight, dependency-free "AI" post-processing for a freshly created report:
      1. Automated category suggestion from keyword matches in the description.
      2. Proximity-based duplicate detection (notifies admins).
    """
    logger.info(f"AI Process running for Report ID {report_id}")

    from app.models.notification import Notification
    from app.models.report import Report
    from app.models.user import User

    engine, session_maker = _session_factory()
    try:
        async with session_maker() as session:
            result = await session.execute(select(Report).where(Report.id == report_id))
            report = result.scalar_one_or_none()
            if not report:
                logger.warning(f"Report {report_id} not found in background processor")
                return

            # 1. Classification suggestion from keywords
            desc_lower = report.description.lower()
            suggested_cat = None
            if any(k in desc_lower for k in ["poule", "nid", "route", "trou", "chaussée"]):
                suggested_cat = "Route dégradée"
            elif any(k in desc_lower for k in ["lumière", "poteau", "obscur", "lampe", "ampoule", "éclairage"]):
                suggested_cat = "Éclairage public"
            elif any(k in desc_lower for k in ["eau", "tuyau", "fuite", "robinet", "inondation"]):
                suggested_cat = "Eau"
            elif any(k in desc_lower for k in ["déchet", "ordure", "poubelle", "dépôt", "propreté"]):
                suggested_cat = "Déchets"
            elif any(k in desc_lower for k in ["panne", "courant", "compteur", "électricité"]):
                suggested_cat = "Électricité"

            category_changed = False
            if suggested_cat and report.category != suggested_cat:
                logger.info(
                    f"AI suggested changing category of Report {report_id} "
                    f"from '{report.category}' to '{suggested_cat}'"
                )
                report.category = suggested_cat
                category_changed = True

            # 2. Proximity-based duplicate detection (~100m => lat/long delta < ~0.001)
            duplicates_query = await session.execute(
                select(Report).where(
                    Report.id != report_id,
                    Report.category == report.category,
                    Report.latitude.between(report.latitude - 0.001, report.latitude + 0.001),
                    Report.longitude.between(report.longitude - 0.001, report.longitude + 0.001),
                )
            )
            duplicates = duplicates_query.scalars().all()

            if duplicates:
                logger.info(f"AI detected {len(duplicates)} similar reports for Report {report_id}")
                admins_query = await session.execute(select(User).where(User.role == "admin"))
                for admin in admins_query.scalars().all():
                    session.add(
                        Notification(
                            user_id=admin.id,
                            title="⚠️ Doublon Potentiel Détecté",
                            message=(
                                f"Le signalement #{report_id} ('{report.title}') est très proche "
                                "d'autres signalements existants."
                            ),
                        )
                    )

            if category_changed or duplicates:
                await session.commit()

        logger.info(f"Finished AI processing for Report {report_id}")
    except Exception:  # pragma: no cover
        logger.exception(f"Failed AI processing for Report {report_id}")
    finally:
        await engine.dispose()
