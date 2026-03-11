"""查票路由 /api/query/*"""

from fastapi import APIRouter, Depends

from ticket12306.core.query import TicketQuery
from ticket12306.core.station import station_manager
from ticket12306.web.deps import get_ticket_query
from ticket12306.web.schemas import ApiResponse, QueryTicketRequest

router = APIRouter(prefix="/api/query", tags=["查票"])


@router.post("/tickets", response_model=ApiResponse)
async def query_tickets(
    req: QueryTicketRequest,
    query: TicketQuery = Depends(get_ticket_query),
):
    """查询余票"""
    try:
        trains = await query.query(
            train_date=req.train_date,
            from_station=req.from_station,
            to_station=req.to_station,
        )
        return ApiResponse(data=[t.to_dict() for t in trains])
    except Exception as e:
        return ApiResponse(success=False, message=str(e))


@router.get("/stations", response_model=ApiResponse)
async def search_stations(keyword: str = ""):
    """搜索车站"""
    if not keyword:
        return ApiResponse(data=[])
    results = station_manager.search(keyword)
    return ApiResponse(data=results)
