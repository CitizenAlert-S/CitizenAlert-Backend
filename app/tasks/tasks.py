import asyncio
import logging
from celery import shared_task
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select
from app.core.config import settings

logger = logging.getLogger("celery_tasks")

def run_async(coro):
    import threading
    
    result = []
    exception = []
    
    def _target():
        new_loop = asyncio.new_event_loop()
        try:
            res = new_loop.run_until_complete(coro)
            result.append(res)
        except Exception as e:
            exception.append(e)
        finally:
            new_loop.close()
            
    t = threading.Thread(target=_target)
    t.start()
    t.join()
    
    if exception:
        raise exception[0]
    return result[0] if result else None

@shared_task
def send_notification_task(user_id: int, title: str, message: str):
    """
    Background worker task to save in-app notifications and simulate sending push notification.
    """
    logger.info(f"Triggering background notification for User {user_id}: {title}")
    
    async def _save():
        from app.models.notification import Notification
        engine = create_async_engine(settings.DATABASE_URL)
        async_session = async_sessionmaker(bind=engine, expire_on_commit=False)
        
        async with async_session() as session:
            notification = Notification(user_id=user_id, title=title, message=message)
            session.add(notification)
            await session.commit()
        await engine.dispose()

    run_async(_save())
    logger.info(f"Successfully processed background notification for User {user_id}")

@shared_task
def process_report_ai_task(report_id: int):
    """
    Processes the report asynchronously:
    1. Automated classification validation based on text matches.
    2. Proximity-based duplicate checks.
    """
    logger.info(f"AI Process running for Report ID {report_id}")

    async def _process():
        from app.models.report import Report
        from app.models.user import User
        from app.models.notification import Notification
        engine = create_async_engine(settings.DATABASE_URL)
        async_session = async_sessionmaker(bind=engine, expire_on_commit=False)
        
        async with async_session() as session:
            # Fetch report
            result = await session.execute(select(Report).where(Report.id == report_id))
            report = result.scalar_one_or_none()
            if not report:
                logger.warning(f"Report {report_id} not found in background processor")
                return

            # 1. Classification Suggestion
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
            elif any(k in desc_lower for k in ["panne", "courant", "compteur", "électricité", "poteau"]):
                suggested_cat = "Électricité"

            category_changed = False
            if suggested_cat and report.category != suggested_cat:
                logger.info(f"AI suggested changing category of Report {report_id} from '{report.category}' to '{suggested_cat}'")
                report.category = suggested_cat
                category_changed = True

            # 2. Check for potential duplicate reports
            # Look for other reports in the same category within approx ~100m (lat/long difference < ~0.001)
            duplicates_query = await session.execute(
                select(Report)
                .where(
                    Report.id != report_id,
                    Report.category == report.category,
                    Report.latitude.between(report.latitude - 0.001, report.latitude + 0.001),
                    Report.longitude.between(report.longitude - 0.001, report.longitude + 0.001)
                )
            )
            duplicates = duplicates_query.scalars().all()
            
            if duplicates:
                logger.info(f"AI detected {len(duplicates)} similar reports for Report {report_id}")
                # We can append an alert message or update description or flag status.
                # Let's send a notification to the moderator/admin about potential duplicate.
                admins_query = await session.execute(select(User).where(User.role == "admin"))
                admins = admins_query.scalars().all()
                for admin in admins:
                    admin_notif = Notification(
                        user_id=admin.id,
                        title="⚠️ Doublon Potentiel Détecté",
                        message=f"Le signalement #{report_id} ('{report.title}') est très proche d'autres signalements existants."
                    )
                    session.add(admin_notif)

            # Auto-generate summary/note
            if category_changed or duplicates:
                await session.commit()
            
        await engine.dispose()

    run_async(_process())
    logger.info(f"Finished AI processing for Report {report_id}")
