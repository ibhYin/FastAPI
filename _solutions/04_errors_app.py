"""第 4 关参考答案。check.py 全部通过之后再打开，和你的写法逐行对比。"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

app = FastAPI(title="practice 04_errors")

ORDERS = {1: "待支付", 2: "已发货", 3: "已完成"}
BALANCE = 100
COUPONS = {"NEW5": 5}


# 自定义异常：只负责描述"出了什么事"，不关心最后变成什么 HTTP 响应。
class BusinessError(Exception):
    def __init__(self, message: str):
        self.message = message


# 统一处理：所有 BusinessError 都在这里转成响应。路由里不用重复写状态码和格式。
@app.exception_handler(BusinessError)
def handle_business_error(request: Request, exc: BusinessError):
    return JSONResponse(status_code=400, content={"detail": exc.message, "type": "business_error"})


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    if order_id not in ORDERS:
        raise HTTPException(status_code=404, detail="订单不存在")
    return {"order_id": order_id, "status": ORDERS[order_id]}


class WithdrawIn(BaseModel):
    amount: float = Field(gt=0)


@app.post("/withdraw")
def withdraw(data: WithdrawIn):
    if data.amount > BALANCE:
        raise HTTPException(status_code=400, detail="余额不足")
    return {"balance_after": BALANCE - data.amount}


class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=20)


@app.post("/users", status_code=201)
def create_user(user: UserIn):
    if user.username == "admin":
        raise HTTPException(status_code=409, detail="用户名已存在")
    return {"username": user.username}


@app.get("/coupons/{code}")
def get_coupon(code: str):
    # 路由里只管 raise，不写状态码，也不写响应格式。
    if code not in COUPONS:
        raise BusinessError("优惠券不存在")
    return {"code": code, "discount": COUPONS[code]}
