"""Half Price: a sofa shop with a voucher that is checked first and crossed out a moment later."""
import threading
import time

from flask import jsonify, render_template

from kit import Room

room = Room("Half Price", sofa=("Delivered", "Buy the sofa with the money you have."))
app = room.app

PRICE, WALLET, VOUCHER = 1600, 260, "SOFT50"
lock = threading.Lock()
order = {}


def new_order() -> None:
    order.update(price=PRICE, used=False, uses=0, bought=False)


new_order()


def state(**more):
    return jsonify(price=order["price"], wallet=WALLET, uses=order["uses"], bought=order["bought"], **more)


@app.get("/")
def shop():
    return render_template("index.html", price=PRICE, wallet=WALLET, voucher=VOUCHER)


@app.get("/api/order")
def get_order():
    return state()


@app.post("/api/voucher")
def use_voucher():
    if order["used"]:
        return jsonify(error="This voucher was already used."), 409
    time.sleep(0.4)  # the voucher service is on the other side of town
    with lock:
        order["price"] = max(1, order["price"] // 2)
        order["uses"] += 1
    order["used"] = True
    return state()


@app.post("/api/buy")
def buy():
    if order["price"] > WALLET:
        return jsonify(error=f"The sofa costs {order['price']} EUR and you have {WALLET}."), 402
    order["bought"] = True
    return state(flags={"sofa": room.give("sofa")})


@app.post("/api/reset")
def reset():
    new_order()
    return state()


room.run()
