import json
import argparse
import uuid
import requests
import hmac
import hashlib

parser = argparse.ArgumentParser()
parser.add_argument("amount", nargs="?", type=int, default=50000)
parser.add_argument("--query-order-id")
args = parser.parse_args()
amount = str(args.amount)

# parameters send to MoMo get get payUrl
endpoint = "https://test-payment.momo.vn/v2/gateway/api/create"
accessKey = "F8BBA842ECF85"
secretKey = "K951B6PE1waDMi640xX08PD3vg6EkVlz"
orderInfo = "pay with MoMo"
partnerCode = "MOMO"
redirectUrl = "https://webhook.site/b3088a6a-2d17-4f8d-a383-71389a6c600b"
ipnUrl = "https://webhook.site/b3088a6a-2d17-4f8d-a383-71389a6c600b"
orderId = str(uuid.uuid4())
requestId = str(uuid.uuid4())
extraData = ""  # pass empty value or Encode base64 JsonString
partnerName = "MoMo Payment"
requestType = "payWithMethod"
storeId = "Test Store"
orderGroupId = ""
autoCapture = True
lang = "vi"
orderGroupId = ""

if args.query_order_id:
    query_endpoint = "https://test-payment.momo.vn/v2/gateway/api/query"
    query_request_id = str(uuid.uuid4())
    query_signature_data = (
        "accessKey=" + accessKey
        + "&orderId=" + args.query_order_id
        + "&partnerCode=" + partnerCode
        + "&requestId=" + query_request_id
    )
    query_signature = hmac.new(
        bytes(secretKey, "ascii"),
        bytes(query_signature_data, "ascii"),
        hashlib.sha256,
    ).hexdigest()
    query_data = {
        "partnerCode": partnerCode,
        "requestId": query_request_id,
        "orderId": args.query_order_id,
        "lang": lang,
        "signature": query_signature,
    }
    query_response = requests.post(query_endpoint, json=query_data, timeout=20)
    query_response.raise_for_status()
    print(json.dumps(query_response.json(), ensure_ascii=False))
    raise SystemExit(0)

# before sign HMAC SHA256 with format: accessKey=$accessKey&amount=$amount&extraData=$extraData&ipnUrl=$ipnUrl
# &orderId=$orderId&orderInfo=$orderInfo&partnerCode=$partnerCode&redirectUrl=$redirectUrl&requestId=$requestId
# &requestType=$requestType
rawSignature = "accessKey=" + accessKey + "&amount=" + amount + "&extraData=" + extraData + "&ipnUrl=" + ipnUrl + "&orderId=" + orderId \
               + "&orderInfo=" + orderInfo + "&partnerCode=" + partnerCode + "&redirectUrl=" + redirectUrl\
               + "&requestId=" + requestId + "&requestType=" + requestType

# puts raw signature
print("--------------------RAW SIGNATURE----------------")
print(rawSignature)
# signature
h = hmac.new(bytes(secretKey, 'ascii'), bytes(rawSignature, 'ascii'), hashlib.sha256)
signature = h.hexdigest()
print("--------------------SIGNATURE----------------")
print(signature)

# json object send to MoMo endpoint

data = {
    'partnerCode': partnerCode,
    'orderId': orderId,
    'partnerName': partnerName,
    'storeId': storeId,
    'ipnUrl': ipnUrl,
    'amount': amount,
    'lang': lang,
    'requestType': requestType,
    'redirectUrl': redirectUrl,
    'autoCapture': autoCapture,
    'orderInfo': orderInfo,
    'requestId': requestId,
    'extraData': extraData,
    'signature': signature,
    'orderGroupId': orderGroupId
}

print("--------------------JSON REQUEST----------------\n")
data = json.dumps(data)
print(data)

clen = len(data)
response = requests.post(
    endpoint,
    data=data,
    headers={'Content-Type': 'application/json', 'Content-Length': str(clen)},
    timeout=20,
)

# f.close()
print("--------------------JSON response----------------\n")
print(json.dumps(response.json(), ensure_ascii=False))

