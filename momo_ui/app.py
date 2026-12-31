from pathlib import Path
import json
import os
import re
import subprocess
import sys

from flask import Flask, jsonify, render_template, request


BASE_DIR = Path(__file__).resolve().parent
MOMO_SCRIPT = BASE_DIR.parent / "payment-master" / "python" / "collection_link.py"
MIN_AMOUNT = 1_000
MAX_AMOUNT = 50_000_000

app = Flask(__name__)


@app.after_request
def set_security_headers(response):
    response.headers["Content-Security-Policy"] = "frame-ancestors 'none'"
    response.headers["X-Frame-Options"] = "DENY"
    return response


def parse_momo_response(output):
    for line in reversed(output.splitlines()):
        try:
            response = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(response, dict):
            return response
    return None


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/pay")
def create_payment():
    payload = request.get_json(silent=True)
    amount = payload.get("amount") if isinstance(payload, dict) else None
    if type(amount) is not int or not MIN_AMOUNT <= amount <= MAX_AMOUNT:
        return jsonify({
            "success": False,
            "error": f"Số tiền phải là số nguyên từ {MIN_AMOUNT:,} đến {MAX_AMOUNT:,} VNĐ.",
        }), 400

    try:
        result = subprocess.run(
            [sys.executable, str(MOMO_SCRIPT), str(amount)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return jsonify({"success": False, "error": "MoMo API không phản hồi trong 30 giây."}), 504

    momo_response = parse_momo_response(result.stdout)
    pay_url = momo_response.get("payUrl") if momo_response else None

    return jsonify({
        "success": result.returncode == 0 and pay_url is not None,
        "payUrl": pay_url,
        "qrCodeUrl": momo_response.get("qrCodeUrl") if momo_response else None,
        "shortLink": momo_response.get("shortLink") if momo_response else None,
        "orderId": momo_response.get("orderId") if momo_response else None,
        "error": None if result.returncode == 0 and pay_url else (
            momo_response.get("message") if momo_response else "Không tạo được link thanh toán."
        ),
    })


@app.post("/api/pay/status")
def payment_status():
    payload = request.get_json(silent=True)
    order_id = payload.get("orderId") if isinstance(payload, dict) else None
    if not isinstance(order_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", order_id):
        return jsonify({"success": False, "error": "Mã đơn hàng không hợp lệ."}), 400

    try:
        result = subprocess.run(
            [sys.executable, str(MOMO_SCRIPT), "--query-order-id", order_id],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return jsonify({"success": False, "error": "MoMo chưa phản hồi khi kiểm tra trạng thái."}), 504

    momo_response = parse_momo_response(result.stdout)
    if result.returncode != 0 or not momo_response:
        return jsonify({
            "success": False,
            "error": "Không thể kiểm tra trạng thái giao dịch với MoMo.",
        }), 502

    result_code = momo_response.get("resultCode", momo_response.get("errorCode"))
    try:
        result_code = int(result_code)
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "error": "MoMo trả về trạng thái giao dịch không hợp lệ.",
        }), 502

    if result_code == 0:
        status = "paid"
        message = "Thanh toán thành công. Cảm ơn bạn!"
    elif result_code in (1000, 9000):
        status = "pending"
        message = "MoMo đang xử lý giao dịch. Hệ thống sẽ tiếp tục kiểm tra."
    else:
        status = "failed"
        message = "Giao dịch chưa thành công. Vui lòng thử thanh toán lại."

    return jsonify({
        "success": True,
        "status": status,
        "message": message,
        "orderId": order_id,
        "resultCode": result_code,
    })


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
    )
