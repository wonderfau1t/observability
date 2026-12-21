import argparse
import json
import time
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description="Создать серию заказов для проверки очереди")
    parser.add_argument("--count", type=int, default=20, help="Количество заказов")
    parser.add_argument("--interval", type=float, default=1, help="Интервал в секундах")
    args = parser.parse_args()

    for index in range(args.count):
        if index:
            time.sleep(args.interval)
        request = Request(
            "http://127.0.0.1:8080/orders",
            data=json.dumps({"amount": 1500, "items_count": 3}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=10) as response:
            order = json.load(response)
            print(f"order_id={order['id']} request_id={response.headers['X-Request-ID']}", flush=True)


if __name__ == "__main__":
    main()
