import json


class BaseRestaurantOrder:
    """Класс заказа ресторана с клиентом, типом и статусом"""

    def __init__(self, customer_name, order_type, status):
        self.customer_name = customer_name
        self.order_type = order_type
        self.status = status

    def is_completed(self):
        """Проверка, завершен ли заказ"""
        return self.status == "Completed"

    def is_completed_dine_in(self):
        """Проверка, что завершенный заказ типа Dine-in"""
        return self.is_completed() and self.order_type == "Dine-in"


class RestaurantOrder(BaseRestaurantOrder):
    """Заказ ресторана с приватным order_id, скидкой, чаевыми и позициями"""

    def __init__(
        self,
        order_id,
        customer_name,
        order_type,
        table_number,
        waiter_name,
        order_date,
        order_time,
        status,
        payment_method,
        discount_percent,
        tip_amount,
        items,
    ):
        super().__init__(customer_name, order_type, status)
        self.__order_id = order_id
        self.table_number = table_number
        self.waiter_name = waiter_name
        self.order_date = order_date
        self.order_time = order_time
        self.payment_method = payment_method
        self.discount_percent = discount_percent
        self.tip_amount = tip_amount
        self.items = items

    @property
    def order_id(self):
        """Геттер для приватного атрибута order_id"""
        return self.__order_id

    def get_discount_revenue(self):
        """Считает выручку: сумма (quantity * price) * (1 - discount / 100)"""
        raw_sum = sum(
            item.get("quantity", 0) * item.get("price", 0.0)
            for item in self.items
        )
        return raw_sum * (1 - self.discount_percent / 100)

    def __str__(self):
        return (
            f"Заказ {self.__order_id}: {self.customer_name} "
            f"({self.order_type}, {self.status})"
        )

    def __eq__(self, other):
        if not isinstance(other, RestaurantOrder):
            return False
        return self.__order_id == other.__order_id


def read_orders(file_path):
    """Читает заказы ресторана из json-файла в кодировке utf-8"""
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            raw_items = json.load(file)
    except FileNotFoundError:
        print(f"Ошибка: файл {file_path} не найден")
        return []
    except json.JSONDecodeError:
        print(f"Ошибка: файл {file_path} содержит некорректный json")
        return []

    orders = []
    for item in raw_items:
        try:
            order = RestaurantOrder(
                order_id=item["order_id"],
                customer_name=item["customer_name"],
                order_type=item["order_type"],
                table_number=item.get("table_number"),
                waiter_name=item.get("waiter_name"),
                order_date=item.get("order_date", ""),
                order_time=item.get("order_time", ""),
                status=item["status"],
                payment_method=item.get("payment_method", ""),
                discount_percent=item.get("discount_percent", 0),
                tip_amount=item.get("tip_amount", 0.0),
                items=item["items"],
            )
            orders.append(order)
        except (KeyError, ValueError, TypeError) as error:
            print(f"Запись пропущена из-за ошибки данных: {error}")

    return orders


def build_report(orders):
    """Выполняет все расчеты и формирует словарь ответа"""
    total_completed_revenue = 0.0
    dine_in_dishes = {}
    waiter_tips = {}
    category_price_sums = {}
    category_price_counts = {}

    for order in orders:
        # 1. Общая выручка по завершенным заказам с учетом скидки
        if order.is_completed():
            total_completed_revenue += order.get_discount_revenue()

        # 2–3. Статистика по завершенным заказам типа Dine-in
        if order.is_completed_dine_in():
            for position in order.items:
                dish_name = position.get("dish")
                if not dish_name:
                    continue
                dish_info = dine_in_dishes.setdefault(
                    dish_name,
                    {
                        "dish": dish_name,
                        "category": position.get("category", ""),
                        "quantity": 0,
                    },
                )
                dish_info["quantity"] += position.get("quantity", 0)

            if order.waiter_name is not None:
                waiter_tips[order.waiter_name] = round(
                    waiter_tips.get(order.waiter_name, 0.0) + order.tip_amount,
                    2,
                )

        # 4. Цены позиций по категориям для всех заказов, кроме Canceled
        if order.status != "Canceled":
            for position in order.items:
                category = position.get("category")
                price = position.get("price")
                if category is None or price is None:
                    continue
                category_price_sums[category] = (
                    category_price_sums.get(category, 0.0) + price
                )
                category_price_counts[category] = (
                    category_price_counts.get(category, 0) + 1
                )

    # Самое популярное блюдо среди завершенных заказов Dine-in
    most_popular_dish = None
    if dine_in_dishes:
        most_popular_dish = max(
            dine_in_dishes.values(),
            key=lambda item: item["quantity"],
        )

    # Официант с наибольшей суммой чаевых по завершенным заказам Dine-in
    top_waiter = None
    if waiter_tips:
        best_waiter = max(waiter_tips, key=waiter_tips.get)
        top_waiter = {
            "waiter_name": best_waiter,
            "total_tips": waiter_tips[best_waiter],
        }

    # Средняя цена позиции по каждой категории
    average_price_by_category = {
        category: round(
            category_price_sums[category] / category_price_counts[category],
            2,
        )
        for category in category_price_sums
    }

    return {
        "total_completed_revenue": round(total_completed_revenue, 2),
        "most_popular_dine_in_dish": most_popular_dish,
        "top_waiter_by_tips": top_waiter,
        "average_price_by_category": average_price_by_category,
    }


def write_result(file_path, report):
    """Записывает итоговый словарь в json в кодировке utf-8"""
    try:
        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(report, file, ensure_ascii=False, indent=4)
    except OSError as error:
        print(f"Ошибка записи файла: {error}")


def main():
    orders = read_orders("V_11_data.json")
    report = build_report(orders)
    write_result("result.json", report)


if __name__ == "__main__":
    main()
