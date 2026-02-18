from fastapi import APIRouter

router = APIRouter()

@router.get("/trends")
def get_trends():
    """Get transaction volume trends"""
    return {
        "labels": ["Jan", "Feb", "Mar"],
        "data": [100, 150, 200]
    }

@router.get("/errors")
def get_errors():
    """Get error analytics"""
    return {
        "validation_errors": 28,
        "connection_errors": 12,
        "timeout_errors": 9
    }