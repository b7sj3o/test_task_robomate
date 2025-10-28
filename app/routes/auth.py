from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from app.core.deps import get_current_user
from app.core.security import create_access_token, verify_password, get_password_hash

router = APIRouter()

FAKE_USER = {"username": "admin", "password_hash": get_password_hash("admin123")}

@router.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    if form_data.username != FAKE_USER["username"] or not verify_password(form_data.password, FAKE_USER["password_hash"]):
        # TODO: Use custom exception
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    
    access_token = create_access_token({"sub": form_data.username})
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me")
async def read_current_user(user: dict = Depends(get_current_user)):
    return {"user": user}


