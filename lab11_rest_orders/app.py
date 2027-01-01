"""Order API bằng FastAPI: OpenAPI sinh tự động từ mã, JWT, HATEOAS."""
import datetime as dt, os, secrets
import jwt
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, StrictInt, StrictStr

SECRET = os.environ.get("JWT_SECRET") or secrets.token_hex(32)
ACCOUNT = ("student", "demo-only")
# trạng thái -> {hành động: trạng thái mới}
FLOW = {"NEW": {"pay": "PAID", "cancel": "CANCELLED"}, "PAID": {"ship": "SHIPPED", "cancel": "CANCELLED"},
        "SHIPPED": {}, "CANCELLED": {}}

class Login(BaseModel):
    username: StrictStr
    password: StrictStr
class Token(BaseModel):
    access_token: str
    token_type: str = "Bearer"
class OrderIn(BaseModel):
    item: StrictStr = Field(min_length=1, pattern=r"\S")
    quantity: StrictInt = Field(ge=1)
class Link(BaseModel):
    href: str
    method: str
class Order(OrderIn):
    model_config = {"populate_by_name": True}
    id: int
    status: str
    links: dict[str, Link] = Field(alias="_links")
class OrderList(BaseModel):
    model_config = {"populate_by_name": True}
    items: list[Order]
    links: dict[str, Link] = Field(alias="_links")
class Error(BaseModel):
    detail: str

def errors(*codes): return {c: {"model": Error} for c in codes}
bearer = HTTPBearer(auto_error=False)

def user(cred: HTTPAuthorizationCredentials | None = Depends(bearer)):
    try:
        if cred is None: raise jwt.InvalidTokenError
        return jwt.decode(cred.credentials, SECRET, algorithms=["HS256"], options={"require": ["exp", "sub"]})["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(401, "thiếu hoặc sai token", {"WWW-Authenticate": "Bearer"})

def create_app():
    app = FastAPI(title="Order Management API", version="1.0.0")
    db: dict[int, dict] = {}
    counter = [100]
    api = APIRouter(prefix="/api/v1/orders", dependencies=[Depends(user)])

    def represent(o):
        base = f"/api/v1/orders/{o['id']}"
        links = {"self": {"href": base, "method": "GET"}}
        links |= {a: {"href": f"{base}/{a}", "method": "POST"} for a in FLOW[o["status"]]}
        if o["status"] == "NEW": links["update"] = {"href": base, "method": "PUT"}
        if o["status"] in ("NEW", "CANCELLED"): links["delete"] = {"href": base, "method": "DELETE"}
        return {**o, "_links": links}

    def find(oid):
        if oid not in db: raise HTTPException(404, "không có đơn hàng")
        return db[oid]

    @app.post("/api/v1/auth/token", response_model=Token, responses=errors(400, 401))
    def login(body: Login):
        if (body.username, body.password) != ACCOUNT: raise HTTPException(401, "sai tài khoản hoặc mật khẩu")
        exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=30)
        return {"access_token": jwt.encode({"sub": body.username, "exp": exp}, SECRET, "HS256")}

    @api.get("", response_model=OrderList, responses=errors(401))
    def list_orders():
        return {"items": [represent(o) for o in db.values()],
                "_links": {"create": {"href": "/api/v1/orders", "method": "POST"}}}

    @api.post("", status_code=201, response_model=Order, responses=errors(400, 401))
    def create(body: OrderIn, response: Response):
        counter[0] += 1
        o = db[counter[0]] = {"id": counter[0], **body.model_dump(), "status": "NEW"}
        response.headers["Location"] = f"/api/v1/orders/{o['id']}"
        return represent(o)

    @api.get("/{oid}", response_model=Order, responses=errors(401, 404))
    def read(oid: int):
        return represent(find(oid))

    @api.put("/{oid}", response_model=Order, responses=errors(400, 401, 404, 409))
    def update(oid: int, body: OrderIn):
        o = find(oid)
        if o["status"] != "NEW": raise HTTPException(409, "chỉ sửa được đơn NEW")
        o.update(body.model_dump())
        return represent(o)

    @api.delete("/{oid}", status_code=204, responses=errors(401, 404, 409))
    def delete(oid: int):
        if find(oid)["status"] in ("PAID", "SHIPPED"): raise HTTPException(409, "Cannot delete paid order")
        del db[oid]

    def action_route(action):
        def run(oid: int):
            o = find(oid)
            if action not in FLOW[o["status"]]: raise HTTPException(409, f"không thể {action} khi đơn đang {o['status']}")
            o["status"] = FLOW[o["status"]][action]
            return represent(o)
        api.add_api_route(f"/{{oid}}/{action}", run, methods=["POST"], response_model=Order,
                          responses=errors(401, 404, 409), name=action, operation_id=f"{action}_order")
    for a in ("pay", "cancel", "ship"): action_route(a)
    app.include_router(api)

    @app.exception_handler(RequestValidationError)
    def bad_request(_, exc):            # đề yêu cầu 400 (mặc định FastAPI là 422)
        return JSONResponse({"detail": "dữ liệu không hợp lệ"}, 400)

    def openapi():
        if not app.openapi_schema:
            spec = get_openapi(title=app.title, version=app.version, routes=app.routes, openapi_version="3.0.3")
            for path in spec["paths"].values():
                for op in path.values(): op["responses"].pop("422", None)
            for name in ("HTTPValidationError", "ValidationError"): spec["components"]["schemas"].pop(name, None)
            app.openapi_schema = spec
        return app.openapi_schema
    app.openapi = openapi
    return app

app = create_app()
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8011)
