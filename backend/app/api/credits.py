"""伪余额钱包、流水账本与额度申请审批流。"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_helper import add_audit_log, add_notification
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.entities import CreditRequest, CreditTransaction, User
from app.schemas.studio import (
    MODE_CREDIT_COSTS,
    CreditApplyRequest,
    CreditPricingItem,
    CreditRequestOut,
    CreditRequestReview,
    CreditSummaryResponse,
    CreditTransactionOut,
    RechargeRequest,
)

credits_router = APIRouter(prefix="/api/credits", tags=["credits"])

PRICING_CATALOG: list[CreditPricingItem] = [
    CreditPricingItem(mode="t2i", label="自然语言文生图", cost=MODE_CREDIT_COSTS["t2i"]),
    CreditPricingItem(mode="coloring", label="线稿上色与配色", cost=MODE_CREDIT_COSTS["coloring"]),
    CreditPricingItem(mode="inpaint", label="局部 / 指令精修", cost=MODE_CREDIT_COSTS["inpaint"]),
    CreditPricingItem(mode="style_transfer", label="多画风改造", cost=MODE_CREDIT_COSTS["style_transfer"]),
    CreditPricingItem(mode="turnaround", label="角色直出三视图", cost=MODE_CREDIT_COSTS["turnaround"]),
]


@credits_router.get("/me", response_model=CreditSummaryResponse)
async def get_my_credits(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreditSummaryResponse:
    rows = (
        await db.execute(
            select(CreditTransaction)
            .where(CreditTransaction.user_id == current_user.id)
            .order_by(desc(CreditTransaction.id))
            .limit(40)
        )
    ).scalars().all()
    return CreditSummaryResponse(
        balance=current_user.credits_balance,
        pricing=PRICING_CATALOG,
        transactions=[
            CreditTransactionOut(
                id=r.id,
                delta=r.delta,
                balance_after=r.balance_after,
                tx_type=r.tx_type,
                description=r.description,
                created_at=r.created_at.isoformat(),
            )
            for r in rows
        ],
    )


@credits_router.post("/recharge", response_model=CreditSummaryResponse)
async def mock_recharge_credits(
    req: RechargeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreditSummaryResponse:
    current_user.credits_balance += req.amount
    db.add(
        CreditTransaction(
            user_id=current_user.id,
            delta=req.amount,
            balance_after=current_user.credits_balance,
            tx_type="mock_recharge",
            description=f"{req.note}（+{req.amount}）",
        )
    )
    add_notification(
        db,
        current_user.id,
        "credit",
        f"模拟充值余额 +{req.amount} 成功",
        f"当前可用余额 {current_user.credits_balance}。",
    )
    add_audit_log(db, current_user, "credits.recharge", target=f"user:{current_user.username}", detail=f"+{req.amount}")
    await db.commit()
    await db.refresh(current_user)
    return await get_my_credits(current_user=current_user, db=db)


@credits_router.post("/requests", response_model=CreditRequestOut, status_code=201)
async def submit_credit_request(
    req: CreditApplyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CreditRequestOut:
    item = CreditRequest(
        user_id=current_user.id,
        amount=req.amount,
        reason=req.reason.strip(),
        status="pending",
    )
    db.add(item)
    add_audit_log(
        db,
        current_user,
        "credits.apply",
        target=f"user:{current_user.username}",
        detail=f"申请额度 +{req.amount}：{req.reason}",
    )
    await db.commit()
    await db.refresh(item)
    return CreditRequestOut(
        id=item.id,
        user_id=current_user.id,
        username=current_user.username,
        display_name=current_user.display_name,
        amount=item.amount,
        reason=item.reason,
        status=item.status,
        review_note=item.review_note,
        created_at=item.created_at.isoformat(),
        reviewed_at=None,
    )


@credits_router.get("/requests", response_model=list[CreditRequestOut])
async def list_credit_requests(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CreditRequestOut]:
    stmt = select(CreditRequest, User).join(User, CreditRequest.user_id == User.id).order_by(desc(CreditRequest.id))
    if current_user.role == "user":
        stmt = stmt.where(CreditRequest.user_id == current_user.id)
    rows = (await db.execute(stmt.limit(50))).all()
    return [
        CreditRequestOut(
            id=req.id,
            user_id=u.id,
            username=u.username,
            display_name=u.display_name or u.username,
            amount=req.amount,
            reason=req.reason,
            status=req.status,
            review_note=req.review_note,
            created_at=req.created_at.isoformat(),
            reviewed_at=req.reviewed_at.isoformat() if req.reviewed_at else None,
        )
        for req, u in rows
    ]


@credits_router.post("/requests/{request_id}/review", response_model=CreditRequestOut)
async def review_credit_request(
    request_id: int,
    body: CreditRequestReview,
    reviewer: User = Depends(require_roles("reviewer", "admin")),
    db: AsyncSession = Depends(get_db),
) -> CreditRequestOut:
    item = (await db.execute(select(CreditRequest).where(CreditRequest.id == request_id))).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="额度申请单不存在")
    if item.status != "pending":
        raise HTTPException(status_code=400, detail="该申请单已处理，请勿重复审批")

    applicant = (await db.execute(select(User).where(User.id == item.user_id))).scalar_one()
    item.status = body.decision
    item.reviewer_id = reviewer.id
    item.review_note = body.review_note or ("审批通过，已自动入账" if body.decision == "approved" else "暂未通过审核")
    item.reviewed_at = datetime.now(timezone.utc)

    if body.decision == "approved":
        applicant.credits_balance += item.amount
        db.add(
            CreditTransaction(
                user_id=applicant.id,
                delta=item.amount,
                balance_after=applicant.credits_balance,
                tx_type="admin_adjust",
                description=f"额度申请 #{item.id} 审批通过（由 {reviewer.display_name} 签发）",
            )
        )
        add_notification(
            db,
            applicant.id,
            "credit",
            f"额度申请已通过（余额 +{item.amount}）",
            f"审批人：{reviewer.display_name}；批注：{item.review_note}",
        )
    else:
        add_notification(
            db,
            applicant.id,
            "credit",
            f"额度申请 #{item.id} 未通过",
            f"审批人：{reviewer.display_name}；说明：{item.review_note}",
        )

    add_audit_log(
        db,
        reviewer,
        f"credits.request.{body.decision}",
        target=f"credit_request:{item.id}",
        detail=f"用户 {applicant.username}，额度 {item.amount}，备注：{item.review_note}",
    )
    await db.commit()
    await db.refresh(item)
    return CreditRequestOut(
        id=item.id,
        user_id=applicant.id,
        username=applicant.username,
        display_name=applicant.display_name or applicant.username,
        amount=item.amount,
        reason=item.reason,
        status=item.status,
        review_note=item.review_note,
        created_at=item.created_at.isoformat(),
        reviewed_at=item.reviewed_at.isoformat() if item.reviewed_at else None,
    )
