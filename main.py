from fastapi import FastAPI, Query, Response
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI()

menu = [
    {"id":1,"name":"Margherita Pizza","price":250,"category":"Pizza","is_available":True},
    {"id":2,"name":"Veg Burger","price":120,"category":"Burger","is_available":True},
    {"id":3,"name":"Chicken Burger","price":150,"category":"Burger","is_available":True},
    {"id":4,"name":"Coke","price":40,"category":"Drink","is_available":True},
    {"id":5,"name":"Chocolate Cake","price":180,"category":"Dessert","is_available":True},
    {"id":6,"name":"Pepsi","price":40,"category":"Drink","is_available":False}
]

orders = []
order_counter = 1
cart = []

@app.get("/")
def home():
    return {"message":"Welcome to QuickBite Food Delivery"}

@app.get("/menu")
def get_menu():
    return {"total":len(menu),"items":menu}

@app.get("/menu/summary")
def menu_summary():
    available = [i for i in menu if i["is_available"]]
    unavailable = [i for i in menu if not i["is_available"]]
    categories = list(set([i["category"] for i in menu]))
    return {
        "total":len(menu),
        "available":len(available),
        "unavailable":len(unavailable),
        "categories":categories
    }

@app.get("/menu/{item_id}")
def get_menu_item(item_id:int):
    for item in menu:
        if item["id"] == item_id:
            return item
    return {"error":"Item not found"}

@app.get("/orders")
def get_orders():
    return {"total_orders":len(orders),"orders":orders}

class OrderRequest(BaseModel):
    customer_name:str = Field(...,min_length=2)
    item_id:int = Field(...,gt=0)
    quantity:int = Field(...,gt=0,le=20)
    delivery_address:str = Field(...,min_length=10)
    order_type:str="delivery"

def find_menu_item(item_id):
    for item in menu:
        if item["id"] == item_id:
            return item
    return None

def calculate_bill(price,qty,order_type):
    total = price*qty
    if order_type=="delivery":
        total += 30
    return total

@app.post("/orders")
def create_order(order:OrderRequest):
    global order_counter
    item = find_menu_item(order.item_id)

    if not item:
        return {"error":"Item not found"}

    if not item["is_available"]:
        return {"error":"Item not available"}

    total = calculate_bill(item["price"],order.quantity,order.order_type)

    new_order={
        "order_id":order_counter,
        "customer":order.customer_name,
        "item":item["name"],
        "quantity":order.quantity,
        "total_price":total
    }

    orders.append(new_order)
    order_counter+=1

    return new_order

@app.get("/menu/filter")
def filter_menu(category:Optional[str]=None,max_price:Optional[int]=None,is_available:Optional[bool]=None):
    result=menu

    if category is not None:
        result=[i for i in result if i["category"].lower()==category.lower()]

    if max_price is not None:
        result=[i for i in result if i["price"]<=max_price]

    if is_available is not None:
        result=[i for i in result if i["is_available"]==is_available]

    return {"total":len(result),"items":result}

@app.post("/menu")
def add_menu_item(item:dict,response:Response):
    item["id"]=len(menu)+1
    menu.append(item)
    response.status_code=201
    return item

@app.put("/menu/{item_id}")
def update_menu(item_id:int,price:Optional[int]=None,is_available:Optional[bool]=None):
    item=find_menu_item(item_id)
    if not item:
        return {"error":"Item not found"}

    if price is not None:
        item["price"]=price

    if is_available is not None:
        item["is_available"]=is_available

    return item

@app.delete("/menu/{item_id}")
def delete_menu(item_id:int):
    item=find_menu_item(item_id)
    if not item:
        return {"error":"Item not found"}

    menu.remove(item)
    return {"message":"Item deleted"}

@app.post("/cart/add")
def add_cart(item_id:int,quantity:int=1):
    item=find_menu_item(item_id)

    if not item or not item["is_available"]:
        return {"error":"Item unavailable"}

    for c in cart:
        if c["item_id"]==item_id:
            c["quantity"]+=quantity
            return cart

    cart.append({"item_id":item_id,"name":item["name"],"price":item["price"],"quantity":quantity})
    return cart

@app.get("/cart")
def get_cart():
    total=0
    for c in cart:
        total+=c["price"]*c["quantity"]
    return {"cart":cart,"grand_total":total}

@app.delete("/cart/{item_id}")
def remove_cart(item_id:int):
    for c in cart:
        if c["item_id"]==item_id:
            cart.remove(c)
            return {"message":"removed"}
    return {"error":"Item not in cart"}

@app.get("/menu/search")
def search_menu(keyword:str):
    result=[i for i in menu if keyword.lower() in i["name"].lower() or keyword.lower() in i["category"].lower()]

    if not result:
        return {"message":"No results found"}

    return {"total_found":len(result),"items":result}

@app.get("/menu/sort")
def sort_menu(sort_by:str="price",order:str="asc"):
    if sort_by not in ["price","name","category"]:
        return {"error":"Invalid sort field"}

    reverse = order=="desc"

    sorted_menu=sorted(menu,key=lambda x:x[sort_by],reverse=reverse)

    return {"sorted_by":sort_by,"order":order,"items":sorted_menu}

@app.get("/menu/page")
def paginate_menu(page:int=1,limit:int=3):
    start=(page-1)*limit
    items=menu[start:start+limit]

    total=len(menu)
    total_pages=(total+limit-1)//limit

    return {
        "page":page,
        "limit":limit,
        "total":total,
        "total_pages":total_pages,
        "items":items
    }