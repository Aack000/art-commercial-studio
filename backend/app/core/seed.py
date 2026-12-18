"""首次启动初始化三层角色账号、初始流水、官方预设模板、通知与运维配置。"""

from __future__ import annotations

import json

from sqlalchemy import func, select

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.entities import (
    AuditLog,
    CreditRequest,
    CreditTransaction,
    Notification,
    PresetTemplate,
    SystemConfig,
    User,
)


async def seed_default_users() -> None:
    async with AsyncSessionLocal() as db:
        # 1. 初始化默认系统运维配置
        cfg_count = (await db.execute(select(func.count()).select_from(SystemConfig))).scalar_one()
        if cfg_count == 0:
            configs = [
                ("engine_route_mode", "auto_failover", "端云路由策略：local_primary | auto_failover | cloud_emergency"),
                ("cloud_api_fallback_enabled", "true", "本地模型失效时是否自动启用云端 API 应急补救"),
                ("auto_failover_threshold", "2", "本地连续失败达到此次数后触发熔断切云端"),
                ("max_queue_length", "20", "单卡异步任务队列最大排队长度"),
            ]
            for k, v, d in configs:
                db.add(SystemConfig(key=k, value=v, description=d))

        # 2. 初始化三层角色演示账号（user / reviewer / admin）
        user_count = (await db.execute(select(func.count()).select_from(User))).scalar_one()
        if user_count == 0:
            defaults = [
                ("user", "普通用户", "user@studio.local", "123456", "user", 1280, "新用户初始账户余额"),
                ("reviewer", "业务审核员", "reviewer@studio.local", "123456", "reviewer", 500, "审核角色初始余额"),
                ("admin", "系统管理员", "admin@studio.local", "123456", "admin", 9999, "管理员初始余额"),
            ]
            created_users: dict[str, User] = {}
            for username, display_name, email, pwd, role, credits, note in defaults:
                u = User(
                    username=username,
                    display_name=display_name,
                    email=email,
                    password_hash=hash_password(pwd),
                    role=role,
                    credits_balance=credits,
                    is_active=True,
                )
                db.add(u)
                await db.flush()
                created_users[username] = u
                db.add(
                    CreditTransaction(
                        user_id=u.id,
                        delta=credits,
                        balance_after=credits,
                        tx_type="signup_bonus",
                        description=note,
                    )
                )
                db.add(
                    Notification(
                        user_id=u.id,
                        category="system",
                        title="欢迎使用插画作品精修系统",
                        content=f"您当前身份为 [{role}]，初始账户余额 {credits} 已到账，可前往侧边栏体验一条龙精修流程。",
                    )
                )

            # 示例额度申请单，便于审核员/管理员立刻体验审批流
            db.add(
                CreditRequest(
                    user_id=created_users["user"].id,
                    amount=500,
                    reason="本周需完成 3 组角色三视图与上色精修测试，申请补充账户余额",
                    status="pending",
                )
            )
            db.add(
                AuditLog(
                    actor_id=created_users["admin"].id,
                    actor_username="admin",
                    actor_role="admin",
                    action="system.init",
                    target="database",
                    detail="初始化三层角色体系（user/reviewer/admin）、运维降级策略与官方模板库",
                )
            )
        else:
            # 幂等迁移：将旧版数据库中的内置账号署名与历史提示文案平滑规范化
            role_labels = {
                "user": ("普通用户", "user@studio.local"),
                "reviewer": ("业务审核员", "reviewer@studio.local"),
                "admin": ("系统管理员", "admin@studio.local"),
            }
            existing_users = (await db.execute(select(User))).scalars().all()
            for u in existing_users:
                if u.username in role_labels and "·" in (u.display_name or ""):
                    u.display_name, u.email = role_labels[u.username]

            notifs = (await db.execute(select(Notification))).scalars().all()
            for n in notifs:
                if "墨点" in n.content or "雪岭" in n.title:
                    n.title = "欢迎使用插画作品精修系统"
                    n.content = n.content.replace("墨点", "余额").replace("体验余额", "初始账户余额")

            reqs = (await db.execute(select(CreditRequest))).scalars().all()
            for r in reqs:
                if "墨点" in r.reason:
                    r.reason = r.reason.replace("体验墨点", "账户余额").replace("墨点", "余额")

        # 3. 初始化预设模板库
        tpl_count = (await db.execute(select(func.count()).select_from(PresetTemplate))).scalar_one()
        if tpl_count == 0:
            templates = [
                (
                    "冰川清透赛璐璐上色",
                    "coloring",
                    "线稿上色",
                    "严格保留原线稿轮廓，采用清透日系赛璐璐二分上色，冷暖高光层次分明，画面干净通透",
                    ["#E0F2FE", "#38BDF8", "#1E3A8A", "#FDE68A", "#F8FAFC"],
                    "cel_anime",
                    "适合轻小说封面与清爽二次元立绘线稿上色",
                ),
                (
                    "标准角色三视图设定表",
                    "turnaround",
                    "角色设定",
                    "输出角色正面、侧面、背面三视图标准设定表，纯浅灰无杂物背景，服装配饰与发色比例严格一致",
                    [],
                    "cel_anime",
                    "用于游戏/动漫角色设计稿快速定型与交付",
                ),
                (
                    "夜景霓虹氛围背景替换",
                    "inpaint",
                    "精修替换",
                    "保留前景人物、面部表情与构图完全不变，将背景无缝替换为细雨夜晚的霓虹城市街景，边缘补充柔和环境反光",
                    [],
                    "cyber_neon",
                    "已通过 EXP-06B 新 Seed 防过曝实测验证的精修配方",
                ),
                (
                    "精致半厚涂海报风格化",
                    "style_transfer",
                    "多画风改造",
                    "保持角色姿势与五官特征不变，转化为精致半厚涂插画质感，细腻体积光与柔和笔触",
                    [],
                    "impasto",
                    "将平面线稿或赛璐璐草图升级为海报级成品图",
                ),
                (
                    "新国风工笔矿物设色",
                    "style_transfer",
                    "多画风改造",
                    "保留原画构图，转绘为现代新国风工笔插画，细腻墨线勾勒与典雅青绿矿物色调",
                    ["#1E3A34", "#3D7A6E", "#8CBFA3", "#E8D8B0", "#B84A39"],
                    "guofeng",
                    "适合国风文创、古风书封与国潮角色精修",
                ),
            ]
            for name, mode, cat, prompt, palette, style, desc in templates:
                db.add(
                    PresetTemplate(
                        name=name,
                        mode=mode,
                        category=cat,
                        prompt_template=prompt,
                        palette_json=json.dumps(palette, ensure_ascii=False),
                        style_preset=style,
                        description=desc,
                        created_by="admin",
                    )
                )

        await db.commit()
