from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core import security
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.schemas import user as user_schema
from app.api import deps

router = APIRouter()

@router.post("/login", response_model=user_schema.Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(select(User).filter(User.username == form_data.username))
    user = result.scalars().first()
    
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/register", response_model=user_schema.User)
async def register(
    user_in: user_schema.UserCreate,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    注册新用户。检查用户名和邮箱是否已存在。
    """
    # 检查用户名
    result = await db.execute(select(User).filter(User.username == user_in.username))
    if result.scalars().first():
        raise HTTPException(
            status_code=400,
            detail="用户名已被注册",
        )
    
    # 检查邮箱 (如果提供了)
    if user_in.email:
        result = await db.execute(select(User).filter(User.email == user_in.email))
        if result.scalars().first():
            raise HTTPException(
                status_code=400,
                detail="该邮箱已被注册",
            )
    
    try:
        hashed_password = security.get_password_hash(user_in.password)
        user = User(
            username=user_in.username,
            email=user_in.email,
            hashed_password=hashed_password,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user
    except Exception as e:
        await db.rollback()
        print(f"Registration error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"注册失败: {str(e)}"
        )

@router.get("/me", response_model=user_schema.User)
async def read_users_me(
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    return current_user

# --- User Management (Admin) ---

@router.get("/users", response_model=user_schema.UserList)
async def read_users(
    skip: int = 0,
    limit: int = 10,
    keyword: str = None,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    # 构建查询
    query = select(User)
    if keyword:
        query = query.filter(User.username.contains(keyword) | User.email.contains(keyword))
    
    # 获取总数
    total_res = await db.execute(select(func.count()).select_from(query.subquery()))
    total = total_res.scalar()
    
    # 分页查询
    result = await db.execute(query.offset(skip).limit(limit))
    items = result.scalars().all()
    
    return {"items": items, "total": total}

@router.put("/users/{user_id}", response_model=user_schema.User)
async def update_user(
    user_id: int,
    user_in: user_schema.UserUpdate,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user_in.username is not None:
        # 检查用户名是否冲突
        if user_in.username != user.username:
            conflict_res = await db.execute(select(User).filter(User.username == user_in.username))
            if conflict_res.scalars().first():
                raise HTTPException(status_code=400, detail="Username already exists")
        user.username = user_in.username
        
    if user_in.email is not None:
        user.email = user_in.email
        
    if user_in.is_active is not None:
        user.is_active = user_in.is_active
    
    if user_in.password:
        try:
            user.hashed_password = security.get_password_hash(user_in.password)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
            
    await db.commit()
    await db.refresh(user)
    return user

@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
        
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    await db.delete(user)
    await db.commit()
    return {"status": "success"}
