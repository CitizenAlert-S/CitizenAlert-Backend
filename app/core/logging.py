import logging
import sys

def setup_logging():
    # Simple structured logging to standard out
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    # Suppress verbose logs from third-party packages if needed
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    
logger = logging.getLogger("citizenalert")
