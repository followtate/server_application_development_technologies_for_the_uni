from fastapi import FastAPI, Form
from fastapi.responses import FileResponse
import os
from KR1.models import User
from KR1.models import UserAge
from KR1.models import Feedback

app = FastAPI()


#1.1
@app.get("/")
async def root():
    return {"message": "Welcome to my application FastApi!"}

@app.get("/custom")
def read_custom_message():
    return {"message": "This is a custom message!"}
#1.2
@app.get("/html" , response_class=FileResponse)
async def read_item():
    file_path = "templates/index.html"
    return FileResponse(path=file_path,media_type='text/html')

#1.3
@app.post("/calculate")
async def calculate_sum(num1: int = Form(...), num2: int = Form(...)):
    return{"result":num1+num2}

#1.4
my_user = User(id=1, name="Имя Фамилия")

@app.get("/users")
async def get_user_info():
    return my_user

#1.5
my_user_age = UserAge(name="Ben", age=20)

@app.post("/userAge")
async def get_user_age(user: UserAge):
    is_adult = user.age >= 18
    user_data = user.model_dump()
    user_data["is_adult"] = is_adult
    return user_data

#2.1 и одновременно 2.2
feedbacks_db = []
@app.post("/feedback")
async def create_feedback(user_feedback: Feedback):
    feedbacks_db.append(user_feedback.model_dump())
    return{
        "message": "Feedback received from "+user_feedback.name,
        "text":user_feedback
    }
